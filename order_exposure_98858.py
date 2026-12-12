"""Hide a recorded ordinary issue target and score what its first update would expose."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from closed_point_controls_98858 import physical, table
from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from single_prefix_98858 import REPORT

RESET = (25,101,102)
UPDATES = (104,105)


def target(raw,row,uid):
    """Split the wire target before comparing it with the key's later updates."""
    _,tick,kind,key,point_flags,_,offset,size,prior = row
    pos = offset*8
    def take(n):
        nonlocal pos
        out = 0
        while n:
            i,shift = divmod(pos,8)
            w = min(8-shift,n)
            out = out<<w | (raw[i]>>shift)&((1<<w)-1)
            pos += w
            n -= w
        return out
    check(take((6,14,22,32)[take(2)])==tick-prior and take(5)==uid and take(7)==kind,"Frame header mismatch")
    if kind==27:
        if take(26)!=0x80108 or take(1):
            return None
        choice = take(2)
        if choice not in (1,2):
            return None
    else:
        check(kind in UPDATES and (take(32)+1 if take(1) else None)==key,"Update key mismatch")
        choice = kind-103
    if choice==2:
        unit = (take(16),take(8),take(32),take(16),take(4) if take(1) else None,take(4) if take(1) else None)
    xyz = take(20),take(20),take(32)-(1<<31)
    if kind==27:
        if take(1):
            return None
        check(take(32)+1==key,"Issue key mismatch")
        if take(2):
            return None
        check(point_flags==(0x80108 if choice==1 else None),"Different ordinary issue shape")
    check(take((-pos)%8)==0 and pos==8*(offset+size),"Size or padding mismatch")
    return ("P",xyz) if choice==1 else ("U",xyz,unit)


def verify(p,raw,row,uid,value):
    wire = raw[row[6]:row[6]+row[7]]
    e, = p.decode_replay_game_events(wire)
    check((e["_gameloop"],e["_userid"]["m_userId"],e["_eventid"],e["m_sequence"])==
          (row[1]-row[8],uid,row[2],row[3]) and encode_game_events([e],p)==wire,"Example mismatch")
    if row[2]==27:
        check(e["m_cmdFlags"]==0x80108 and all(e[f] is None for f in
              ("m_abil","m_otherUnit","m_unitGroup","m_vector")),"Wrong descriptor")
        dest, = e["m_data"].values()
    else:
        dest = e["m_target"]
    point = dest.get("m_snapshotPoint",dest)
    xyz = tuple(point[f] for f in "xyz")
    actual = ("P",xyz) if "m_tag" not in dest else ("U",xyz,tuple(dest[f] for f in
              ("m_targetUnitFlags","m_timer","m_tag","m_snapshotUnitLink",
               "m_snapshotControlPlayerId","m_snapshotUpkeepPlayerId")))
    check(actual==value,"Independent target decode disagrees")


def relation(original,later):
    if original==later:
        return "exact"
    if original[0]!=later[0]:
        return "cross"
    if original[0]=="P":
        return "same_xy" if original[1][:2]==later[1][:2] else "moved"
    a,b = original[2][2],later[2][2]
    return "new_tag" if a!=b else "same_tag" if a else "zero_tag"


def histories(rows):
    """Bind the first same-key update, stopping at a manager on that key or a reset."""
    references = defaultdict(list)
    counts = Counter(r[3] for r in rows if r[2]==27)
    previous = None
    high = 0
    active = {}
    candidates = []
    for j,row in enumerate(rows):
        _,tick,kind,key = row[:4]
        if kind in RESET:
            active.clear()
            previous = None
        elif kind==27:
            if previous is not None and key and counts[key]==1:
                left = rows[j-1]
                gap = tick-left[1] if left[2]==103 and left[5]==0 else 0
                candidates.append((previous,j,gap,key==high+1))
                active[key] = j
            previous = j
        elif kind==103:
            active.pop(key,None)
        elif kind in UPDATES and key in active:
            owner = active[key]
            if not references[owner] or tick==rows[owner][1]:
                references[owner].append(j)
        if kind in (27,103,104,105) and key:
            high = max(high,key)
    for before,j,gap,fresh in candidates:
        yield before,j,gap,fresh,references.get(j,())


def bounded(rows,j):
    """Forward-bound a run using only event kinds, timing, issue and next issue key."""
    k = j+1
    while k<len(rows) and rows[k][2] in UPDATES:
        k += 1
    if k+1>=len(rows):
        return False
    close,nxt = rows[k:k+2]
    return (close[2]==103 and close[5]==0 and close[1]<nxt[1] and
            nxt[2]==27 and nxt[3]==rows[j][3]+1)


def observe(rows,j,old,issue,updates):
    r = rows[j]
    labels = ["orders","prior_"+relation(old,issue)]
    if not updates:
        return labels+["absent"]
    first,value = updates[0]
    t = rows[first]
    same = r[1]==t[1]
    phase = "now" if same else "later"
    labels.extend([phase,phase+"_"+relation(issue,value),phase+"_to_"+value[0]])
    if first==j+1:
        labels.append(phase+"_next_filtered")
    if t[0]==r[0]+1:
        labels.append(phase+"_next_physical")
    if first+1<len(rows):
        after = rows[first+1]
        if after[2]==103 and after[1]==t[1] and after[3]==r[3]:
            labels.append(f"{phase}_manager{after[5]}")
            if after[0]==t[0]+1:
                labels.append(f"{phase}_physical_manager{after[5]}")
    if same:
        if len(updates)>1:
            labels.append("multiple_now")
        if any(other==issue for _,other in updates):
            labels.append("any_exact_now")
        if value==old:
            labels.append("now_matches_predecessor")
    return labels


def adjacent(rows,j,indices):
    """After removing the issue, an immediate keyed update must adjoin its manager globally."""
    if not indices or indices[0]!=j+1 or j+2>=len(rows):
        return False
    r,t,m = rows[j:j+3]
    return (t[2] in UPDATES and m[2]==103 and t[0]+1==m[0] and
            r[1]==t[1]==m[1] and r[3]==t[3]==m[3])


def score(job):
    key,path,index,proof = job
    meta,users,h = table(index)
    build = 98785 if proof["group"]=="98785" else 98858
    check(meta["replay"]==key==digest(path.read_bytes()) and meta["size"]==path.stat().st_size
          and meta["build"]==build and meta["game"]==proof["game"] and h==proof["index"],"Different control")
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc,"replay.game.events")
    check(digest(raw)==meta["game"],"Different physical member")
    p = target_protocol()
    stats,examples = defaultdict(Counter),{}
    managers = Counter()
    for user,rows in users.items():
        uid = int(user)
        managers.update(r[5] for r in rows if r[2]==103)
        issues = {i:target(raw,r,uid) for i,r in enumerate(rows) if r[2]==27}
        for before,j,gap,fresh,indices in histories(rows):
            old,issue = issues[before],issues[j]
            if not old or not issue:
                continue
            groups = ["all"]
            if gap>=1 and fresh:
                physical(raw,rows[j-1],uid,False)
                groups.append("start")
                if bounded(rows,j):
                    groups.append("forward")
                    if gap>=2:
                        groups.append("two")
                    if gap>=3:
                        groups.append("three")
            changes = [(k,target(raw,rows[k],uid)) for k in indices]
            labels = observe(rows,j,old,issue,changes)
            paired = gap>=1 and fresh and adjacent(rows,j,indices)
            if paired:
                state = rows[j+2][5]
                if state==0:
                    physical(raw,rows[j+2],uid,False)
                labels.append(f"adjacent{state}")
                labels.append(f"adjacent{state}_"+relation(issue,changes[0][1]))
                if old[0]==changes[0][1][0]:
                    labels.append(f"adjacent{state}_prior_shape")
            for group in groups:
                stats[group+"_"+issue[0]].update(labels)
            if changes and rows[indices[0]][1]==rows[j][1]:
                first = changes[0][1]
                suffix = first[0]+"_"+relation(issue,first)
            else:
                suffix = "later" if changes else "absent"
            example = groups[-1]+"_"+issue[0]+"_"+suffix+(f"_adjacent{state}" if paired else "")
            if example not in examples:
                for k,v in [(before,old),(j,issue)]+changes:
                    verify(p,raw,rows[k],uid,v)
                example_rows = [before,j,*indices]+([j+2] if paired else [])
                examples[example] = [rows[k][0] for k in example_rows]
    return key,dict(build=build,game=meta["game"],validation=proof["group"]=="holdout",
                    counts=stats,examples=examples,managers=managers)


def measure(paths,original,additional,fresh,holdout,previous,workers):
    files = json.loads(paths.read_bytes())
    report = previous.read_bytes()
    check(digest(report)==REPORT,"Different reference inventory")
    records = json.loads(report)["controls"]
    check(records.keys()|{SOURCE}==files.keys() and SOURCE not in records,"Unexpected inventory")
    jobs = []
    for key,proof in sorted(records.items()):
        group = proof["group"]
        if group=="41810":
            continue
        folder = {"holdout":holdout,"final6":fresh,"additional10":additional}.get(group,original)
        jobs.append((key,Path(files[key]),folder/(key+".private.z"),proof))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        cases = dict(pool.map(score,jobs))
    groups = Counter((c["build"],c["validation"]) for c in cases.values())
    check(groups=={(98785,False):14,(98858,False):45,(98858,True):12} and
          len({c["game"] for c in cases.values()})==71,"Different modern controls")
    summary,managers = defaultdict(Counter),Counter()
    for case in cases.values():
        managers.update(case["managers"])
        for name,counts in case["counts"].items():
            summary[name].update(counts)
    for counts in summary.values():
        check(counts["orders"]==counts["absent"]+counts["now"]+counts["later"],"Timing partition")
    return dict(inventory=REPORT,summary=summary,controls=cases,managers=managers)


def adjacent_examples(result):
    for case in result["controls"].values():
        case["examples"] = {k:v for k,v in case["examples"].items() if "_adjacent" in k}
    return result


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("paths","original","additional","fresh","holdout","previous","output"):
        cli.add_argument(n,type=Path)
    cli.add_argument("--workers",type=int,default=3)
    args = vars(cli.parse_args())
    dest = args.pop("output")
    result = adjacent_examples(measure(**args))
    with dest.open("xb") as f:
        f.write((json.dumps(result,sort_keys=True,separators=(",",":"))+"\n").encode())
