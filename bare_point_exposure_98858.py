"""Can the point preceding an activation recover an unrecorded initial target?"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from activation_comparison_98858 import is_close, paired, target
from closed_point_controls_98858 import physical, table
from command_descriptor_history_98858 import cases, descriptor
from historical_point_delta_98858 import FILTER
from literal_inputs_98785 import SOURCE, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from order_exposure_98858 import target as packed, verify
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from single_prefix_98858 import REPORT
from symbolic_command_starts import members

RADIUS = 256
LEDGER = (428674,"623b7e70461283ba25080d3de8c600cac1f00493d7546863de67ae1f6b948b23")


def d2(a,b):
    return (a[0]-b[0])**2+(a[1]-b[1])**2


def historical(rows,build,stats,examples,base):
    ordinary = (0x100108 if build in (41810,42178) else 0x80108,None,None,None,None)
    all_keys = Counter(r["m_sequence"] for r in rows if r["_eventid"] in (27,103,104,105))
    orders = Counter(r["m_sequence"] for r in rows if r["_eventid"]==27)
    prior = last = None
    high = 0
    for j,r in enumerate(rows):
        k,q = r["_eventid"],r.get("m_sequence")
        if k not in (27,103,104,105):
            last = prior = None
            continue
        fresh = q==high+1
        high = max(high,q or 0)
        if k==27:
            prior = r if descriptor(r)==ordinary and target(r) is not None else None
        if k!=103:
            last = r if target(r) is not None else None
            continue
        if is_close(r) or (j and paired(rows[j-1],r)):
            continue
        snapshot,last = last,None
        if r["m_state"]!=2:
            continue
        stats["population"]["bare"] += 1
        end = j+1
        while end<len(rows) and rows[end]["_eventid"]==104 and rows[end]["m_sequence"] is None:
            end += 1
        if end==j+1 or end==len(rows) or not is_close(rows[end]):
            continue
        counts = stats["population"]
        counts["windows"] += 1
        counts["points"] += end-j-1
        counts["keyless_activation"] += q is None
        counts["physical_order_on_key"] += bool(q and orders[q])
        counts["reused_activation_key"] += bool(q and all_keys[q]!=1)
        if q and orders[q]:
            examples.setdefault("same_key_order",[r["i"],rows[end]["i"]])
        if base:
            counts["represented"] += sum(row["i"] in base for row in rows[j:end+1])
        if not (prior and snapshot and j and is_close(rows[j-1])):
            continue
        old = target(snapshot)
        if "m_tag" in old:
            counts["previous_unit"] += 1
            continue
        points = [tuple(row["m_target"][f] for f in "xyz") for row in rows[j+1:end]]
        first = d2(tuple(old[f] for f in "xyz"),points[0])
        initial = target(prior)
        if "m_tag" not in initial:
            shortcut = d2(tuple(initial[f] for f in "xyz"),points[0])
            if shortcut<=RADIUS**2:
                counts["issuer_shortcut_short"] += 1
                examples.setdefault("issuer_shortcut",[prior["i"],snapshot["i"],r["i"],
                                                        rows[j+1]["i"],rows[end]["i"],shortcut,first])
        following = rows[end+1] if end+1<len(rows) else {}
        after = following.get("m_sequence")
        if following.get("_eventid") in (104,105):
            if end+2>=len(rows) or not paired(following,rows[end+2]):
                after = None
        elif following.get("_eventid")!=27 and following.get("m_state")!=2:
            after = None
        labels = ["prior_point"]
        if fresh and all_keys[q]==1 and after==q+1:
            labels.append("consecutive")
            if (r["_gameloop"]>rows[j-1]["_gameloop"] and
                    following["_gameloop"]>rows[end]["_gameloop"]):
                labels.append("separated")
                if r["_gameloop"]-rows[j-1]["_gameloop"]>=3:
                    labels.append("three")
        for label in labels:
            c = stats[label]
            c["windows"] += 1
            c["points"] += len(points)
            c["covered_issuer_and_point"] += bool(base and prior["i"] in base and snapshot["i"] in base)
            c["first_within_radius"] += first<=RADIUS**2
            c["first_over_two_radii"] += first>(2*RADIUS)**2
            c["edge"] += any(not RADIUS<=old[f]<(1<<20)-RADIUS for f in "xy")
            c["initial_equals_previous"] += initial==old
            if label!="prior_point":
                c["next_"+str(following["_eventid"])] += 1
            c["later_within_radius"] += sum(d2(a,b)<=RADIUS**2 for a,b in zip(points,points[1:]))
            c["direct_same_tick"] += rows[j+1]["_gameloop"]==r["_gameloop"]
        examples.setdefault(labels[-1],[snapshot["i"],r["i"],rows[j+1]["i"],rows[end]["i"],first])


def old_game(job):
    (path,group,build,key,game,schema),ledger = job
    if schema is None:
        p,raw,_ = members(path,key,build)
    else:
        check(digest(path.read_bytes())==key,"Wrong historical replay")
        p = load_protocol(build)
        check(digest(Path(p.__file__).read_bytes().replace(b"\r\n",b"\n"))==schema,"Wrong protocol")
        with closing(MPQArchive(path)) as arc:
            raw = arc.read_file("replay.game.events")
    check(digest(raw)==game,"Wrong historical game")
    users = defaultdict(list)
    bits = 0
    for i,r in enumerate(p.decode_replay_game_events(raw)):
        bits += r["_bits"]
        if r["_eventid"] in FILTER:
            r["i"] = i
            users[r["_userid"]["m_userId"]].append(r)
    check(bits==len(raw)*8,"Partial historical decode")
    base = {i for i,t,k in json.loads(pinned(ledger,*LEDGER))} if key==SOURCE else None
    stats,examples = defaultdict(Counter),{}
    for rows in users.values():
        historical(rows,build,stats,examples,base)
    return key,dict(group=group,build=build,game=game,stats=stats,examples=examples)


def assess(rows,uid,raw,p,stats,examples):
    issues = Counter(r[3] for r in rows if r[2]==27)
    prior = None
    high = 0
    for i,r in enumerate(rows):
        k,q = r[2:4]
        if k in (25,28,29,101,102):
            prior = None
        if k!=27:
            continue
        before,prior = prior,i
        fresh = q==high+1
        high = max(high,q)
        if (before is None or i<2 or r[4]!=0x80108 or rows[i-1][2]!=103 or rows[i-1][5]!=0
                or rows[i-2][2] not in (27,104) or i+1>=len(rows) or rows[i+1][2]!=104):
            continue
        end = i+1
        while end<len(rows) and rows[end][2]==104:
            end += 1
        if end>=len(rows) or rows[end][2]!=103 or rows[end][5]!=0:
            continue
        if any(s[2] not in (104,105) for s in rows[before+1:i-1]):
            continue
        earlier = packed(raw,rows[before],uid)
        if not earlier or (before==i-2 and earlier[0]!="P"):
            continue
        anchor = packed(raw,rows[i-2],uid)
        actual = packed(raw,r,uid)
        check(anchor[0]==actual[0]=="P","Expected two point targets")
        stats["population"]["windows"] += 1
        distance = d2(anchor[1],actual[1])
        if distance>RADIUS**2:
            continue
        physical(raw,rows[i-1],uid,False)
        physical(raw,rows[end],uid,False)
        points = [packed(raw,update,uid) for update in rows[i+1:end]]
        from_old,from_new = (d2(a[1],points[0][1]) for a in (anchor,actual))
        following = rows[end+1] if end+1<len(rows) else None
        labels = ["hidden"]
        if (fresh and issues[q]==1 and following and following[2]==27 and following[3]==q+1
                and issues[q+1]==1 and packed(raw,following,uid)):
            labels.append("consecutive")
            if r[1]>rows[i-1][1] and following[1]>rows[end][1]:
                labels.append("separated")
                if r[1]-rows[i-1][1]>=3:
                    labels.append("three")
        linked = (all(s[3]==rows[before][3] for s in rows[before+1:i])
                  and all(s[3]==q for s in rows[i+1:end+1]))
        for label in labels:
            c = stats[label]
            c["windows"] += 1
            c["points"] += len(points)
            c["exact"] += actual==anchor
            c["xy_changed"] += bool(distance)
            c["changed_z_only"] += (actual!=anchor and not distance)
            c["first_equals_issue"] += points[0]==actual
            c["first_within_old"] += from_old<=RADIUS**2
            c["first_within_new"] += from_new<=RADIUS**2
            c["linked"] += linked
            c["linked_changed_xy"] += bool(linked and distance)
            c["linked_changed_xy_over_two_radii"] += bool(linked and distance and from_old>(2*RADIUS)**2)
            c["linked_old_counterexample"] += bool(linked and from_old<=RADIUS**2<from_new)
        if linked:
            relation = "exact" if actual==anchor else "short" if from_old<=RADIUS**2 else "changed"
            example = labels[-1]+"_"+relation
            if example not in examples:
                for j,v in ((i-2,anchor),(i,actual),(i+1,points[0])):
                    verify(p,raw,rows[j],uid,v)
                examples[example] = [rows[i-2][0],r[0],rows[i+1][0],rows[end][0],distance,from_old,from_new]


def current(job):
    key,path,index,proof = job
    meta,users,h = table(index)
    build = 98785 if proof["group"]=="98785" else 98858
    check(meta["replay"]==key==digest(path.read_bytes()) and meta["size"]==path.stat().st_size
          and meta["build"]==build and meta["game"]==proof["game"] and h==proof["index"],"Different control")
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc,"replay.game.events")
    check(digest(raw)==meta["game"],"Different physical member")
    stats,examples = defaultdict(Counter),{}
    p = target_protocol()
    for uid,rows in users.items():
        assess(rows,int(uid),raw,p,stats,examples)
    return key,dict(group=proof["group"],build=build,game=meta["game"],stats=stats,examples=examples)


def summarize(results):
    records = dict(results)
    summary = defaultdict(Counter)
    for case in records.values():
        for label,c in case["stats"].items():
            summary[label].update(c)
    return dict(summary=summary,recordings=records)


def measure(ten,controls,public,ledger,paths,original,additional,fresh,holdout,previous,workers):
    historical = [(job,ledger) for job in cases(ten,controls,public) if job[2]<=65006]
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
    check(len(jobs)==71 and len(historical)==33,"Different cohorts")
    with ProcessPoolExecutor(max_workers=workers) as pool:
        old = summarize(pool.map(old_game,historical))
        modern = summarize(pool.map(current,jobs))
    check(len({c["game"] for p in (old,modern) for c in p["recordings"].values()})==104,"Duplicate member")
    return dict(old=old,current=modern)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("ten","controls","public","ledger","paths","original","additional","fresh","holdout","previous","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--workers",type=int,choices=(1,2,3),default=2)
    args = vars(cli.parse_args())
    output = args.pop("output")
    result = measure(**args)
    with output.open("xb") as f:
        f.write((json.dumps(result,sort_keys=True,separators=(",",":"))+"\n").encode())
