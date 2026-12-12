"""Count physical state-zero records between ordinary starts in historical replays."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from command_descriptor_history_98858 import cases, descriptor, digest
from historical_point_delta_98858 import FILTER
from literal_inputs_98785 import check, pinned
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from symbolic_command_starts import members

BASE = (260272,"2154c07d31a0b1d0821808a99a702518dd42f054ab9ef8c5e34dd5857de64b5e")
INDEX = (418049,"5c21bd3b5c78162862f290abb223cf001d6636854df052e9c0175e0662daf0d3")
FAMILY = (27,103,104,105)
RESET = (25,101,102)


def baseline(path):
    p = target_protocol()
    wire = pinned(path/"game-inputs.private.bin",*BASE)
    ledger = json.loads(pinned(path/"ordinals.private.json",*INDEX))
    rows = {i:r for (i,t,k),r in zip(ledger,p.decode_replay_game_events(wire),strict=True)
            if t==r["_gameloop"] and k==r["_eventid"]}
    check(len(rows)==25293,"Different baseline")
    return rows


def boundaries(rows,build,include_keyless=False):
    ordinary = (0x100108 if build in (41810,42178) else 0x80108,None,None,None,None)
    active = False
    seen = set()
    high = 0
    for i,r in enumerate(rows):
        k,q = r["_eventid"],r.get("m_sequence")
        if k in RESET:
            active = False
        if k==27:
            active = descriptor(r)==ordinary and set(r["m_data"]) in ({"TargetPoint"},{"TargetUnit"})
        if active and (q or include_keyless) and (k==27 or (k==103 and r["m_state"]==2)):
            yield i,q in seen,high
            seen.add(q)
        if k in FAMILY and q:
            high = max(high,q)


def shape(rows,i,j,key):
    """Find a possible keyed prefix to the next manager without consulting any close."""
    tail = rows[j-1]
    if rows[j]["_eventid"]==103 and tail["_eventid"] in (104,105) and tail["m_sequence"]==key:
        if tail["_gameloop"]!=rows[j]["_gameloop"] or tail["i"]+1!=rows[j]["i"]:
            return None
        j -= 1
    return rows[i+1:j]


def score(rows,build,stats,examples,parent=None,candidates=None):
    counts = Counter(r["m_sequence"] for r in rows if r["_eventid"] in FAMILY and r["m_sequence"])
    all_starts = list(boundaries(rows,build,True))
    starts = [row for row in all_starts if rows[row[0]]["m_sequence"] is not None]
    stats["events"]["keyless_activations"] += len(all_starts)-len(starts)
    stats["events"]["keyed_closes"] += sum(r["_eventid"]==103 and r["m_state"]==0 and
                                           r["m_sequence"] is not None for r in rows)
    for (i,_,_),(j,_,_) in zip(all_starts,all_starts[1:]):
        mid = rows[i+1:j]
        n = sum(r["_eventid"]==103 and r["m_state"]==0 for r in mid)
        bucket = ("zero","one","many")[min(2,n)]
        stats["including_keyless"][bucket] += 1
        if any(r["_eventid"] not in (103,104,105) or r.get("m_state") for r in mid):
            continue
        if rows[i]["m_sequence"] is None or rows[j]["m_sequence"] is None:
            stats["keyless_endpoint"][bucket] += 1
        stats["including_keyless_clear"][bucket] += 1
    stats["events"]["issues"] += sum(rows[j]["_eventid"]==27 for j,_,_ in starts)
    stats["events"]["activations"] += sum(rows[j]["_eventid"]==103 for j,_,_ in starts)
    represented = defaultdict(list)
    if parent is not None:
        for r in rows:
            if r["i"] in parent and r["_eventid"] in FAMILY:
                represented[parent[r["i"]]["m_sequence"]].append(r["i"])
    for (i,reissued,high),(j,returning,_) in zip(starts,starts[1:]):
        a,b = rows[i],rows[j]
        left,right = a["m_sequence"],b["m_sequence"]
        mid = rows[i+1:j]
        kinds = {r["_eventid"] for r in mid}
        markers = ("R" if kinds.intersection(RESET) else "")+("N" if 27 in kinds else "")
        markers += "S" if kinds.intersection((28,29)) else ""
        markers += "A" if any(r["_eventid"]==103 and r["m_state"]!=0 for r in mid) else ""
        key_class = "same" if left==right else "return" if returning else "new"
        closes = [r for r in mid if r["_eventid"]==103 and r["m_state"]==0]
        n = len(closes)
        bucket = ("zero","one","many")[min(2,n)]
        stats["all"][bucket] += 1
        stats["markers"][(markers or "-")+"/"+key_class+"/"+bucket] += 1
        if "R" not in markers:
            stats["no_reset"][bucket] += 1
        if not n or n>1:
            examples.setdefault((markers or "-")+"/"+key_class+"/"+bucket,[a["i"],b["i"],n])
        if markers or key_class!="new":
            continue
        stats["clear"][bucket] += 1
        stats["clear_left_return" if reissued else "clear_left_new"][bucket] += 1
        if a["_eventid"]!=27 or b["_eventid"]!=103:
            continue
        stats["issue_activation"][bucket] += 1
        body = shape(rows,i,j,right)
        if body is None:
            continue
        # Across this interval the only admissible explicit key after the issue is the next key.
        n_right = 1+len(mid)-len(body)
        unique = counts[left]==1 and counts[right]==n_right and right>left
        if unique:
            stats["unique"][bucket] += 1
            if right==left+1 and left>high:
                stats["consecutive_high"][bucket] += 1
        # Ignore how many zero-state records there are, or where they occur.
        # Reject explicit foreign updates after separating the next key's own pair.
        foreign = [r for r in body if r["_eventid"] in (104,105) and r["m_sequence"] is not None]
        if not n and foreign:
            stats["zero_foreign"]["first_previous_key" if foreign[0]["m_sequence"]==left-1 else "other"] += 1
        if not foreign:
            stats["unkeyed_body"][bucket] += 1
            if unique and right==left+1 and left>high:
                prefix = "bare" if n_right==1 else str(mid[-1]["_eventid"])
                stats["unkeyed_"+prefix][bucket] += 1
        if not n==1 or not body or body[-1]!=closes[0] or closes[0]["m_sequence"] is not None:
            continue
        updates = body[:-1]
        if not all(r["_eventid"] in (104,105) and r["m_sequence"] is None for r in updates):
            continue
        if parent is None or a["i"] not in parent:
            continue
        count = stats["projected"]
        count["issuer"] += 1
        close = closes[0]["i"]
        if close in parent:
            count["present_match" if parent[close]["m_sequence"]==left else "present_other"] += 1
            continue
        count["missing"] += 1
        complete = all(r["i"] in parent for r in updates)
        count["partial" if not complete else "complete" if updates else "empty"] += 1
        if complete:
            if counts[left]!=1:
                count["prior_repeated"] += 1
            if counts[right]!=n_right:
                count["next_repeated"] += 1
            if unique:
                count["unique"] += 1
                count["consecutive" if right==left+1 else "jump"] += 1
                count["target_"+next(iter(a["m_data"]))] += 1
                count["updates" if updates else "empty_unique"] += 1
                count["update_conflict"] += any(parent[r["i"]]["m_sequence"]!=left for r in updates)
                if right==left+1 and left>high:
                    track = [a["i"]]+[u["i"] for u in updates]
                    if b["_gameloop"]<=closes[0]["_gameloop"]:
                        count["zero_gap"] += 1
                    elif represented[left]!=track or represented[right]:
                        count["track_mismatch"] += 1
                    else:
                        count["strict"] += 1
        candidates.append([a["i"],close,b["i"],left,right,[r["i"] for r in updates],complete])


def analyze(job):
    (path,group,build,replay,game,schema),parent_dir = job
    if schema is None:
        p,raw,_ = members(path,replay,build)
    else:
        check(digest(path.read_bytes())==replay,"Different recording")
        p = load_protocol(build)
        check(digest(Path(p.__file__).read_bytes().replace(b"\r\n",b"\n"))==schema,"Different protocol")
        with closing(MPQArchive(path)) as arc:
            raw = arc.read_file("replay.game.events")
    check(digest(raw)==game,"Wrong game member")
    users,bits = defaultdict(list),0
    for i,e in enumerate(p.decode_replay_game_events(raw)):
        bits += e["_bits"]
        if e["_eventid"] in FILTER:
            e["i"] = i
            users[e["_userid"]["m_userId"]].append(e)
    check(bits==8*len(raw),"Partial game member")
    parent = baseline(parent_dir) if group=="TEN" else None
    stats,examples,candidates = defaultdict(Counter),{},[]
    for rows in users.values():
        score(rows,build,stats,examples,parent,candidates)
    if parent is not None:
        data = json.dumps(sorted(candidates),separators=(",",":")).encode()
        stats["projected"]["candidate_sha256"] = digest(data)
    return replay,dict(group=group,game=game,stats=stats,examples=examples)


def measure(ten,controls,public,parent,workers):
    jobs = [(job,parent) for job in cases(ten,controls,public) if job[2]<=65006]
    check(len(jobs)==33,"Different historical cohort")
    with ProcessPoolExecutor(max_workers=workers) as pool:
        records = dict(pool.map(analyze,jobs))
    summary = defaultdict(Counter)
    for item in records.values():
        for label,c in item["stats"].items():
            if label!="projected":
                summary[label].update(c)
    return dict(summary=summary,recordings=records)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("ten","controls","public","parent","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--workers",type=int,default=3)
    args = vars(cli.parse_args())
    output = args.pop("output")
    result = measure(**args)
    with output.open("xb") as f:
        f.write((json.dumps(result,sort_keys=True,separators=(",",":"))+"\n").encode())
