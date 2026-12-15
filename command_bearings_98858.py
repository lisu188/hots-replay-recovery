"""Compare old and new point directions against other users' unit observations."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from activation_comparison_98858 import is_close, paired, target
from command_descriptor_history_98858 import cases, descriptor, digest
from historical_point_delta_98858 import FILTER
from literal_inputs_98785 import check
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from symbolic_command_starts import members

OFFSETS = tuple(range(-4,7))
ORDINARY = (0x100108,None,None,None,None)


def xy(point):
    return point["x"],point["y"]


def user(row):
    return row["_userid"]["m_userId"]


def bind(events,width=18):
    """Match the first named spawn to a unique same-loop birth and human setup."""
    setup,heroes,slots = {},{},defaultdict(list)
    for e in events:
        k = e["_eventid"]
        if k==9 and e["m_type"]==1 and e["m_userId"] is not None:
            check(e["m_userId"] not in setup,"Repeated setup")
            setup[e["m_userId"]] = e["m_playerId"]
        if e.get("m_eventName")==b"PlayerSpawned":
            name, = [v["m_value"].decode("ascii") for v in e["m_stringData"] if v["m_key"]==b"Hero"]
            pid, = [v["m_value"] for v in e["m_intData"] if v["m_key"]==b"PlayerID"]
            heroes.setdefault(pid,(e["_gameloop"],name))
        if k==1:
            actor = e["m_unitTypeName"].decode("ascii")
            word = (e["m_unitTagIndex"]<<width)|e["m_unitTagRecycle"]
            slots[e["m_controlPlayerId"],e["_gameloop"],actor].append(word)
    check(len(setup)==len(set(setup.values())),"Reused player")
    bound = {}
    for u,pid in setup.items():
        if pid in heroes:
            tick,name = heroes[pid]
            tags = slots[pid,tick,name]
            if len(tags)==1:
                bound[u] = pid,name,tags[0]
    return bound,setup


def edges(histories,actors,setup,states,width=18):
    """Use one unambiguous XY per observer and loop on a single living generation."""
    owners = {v[2]:u for u,v in actors.items()}
    scans = defaultdict(dict)
    for observer,rows in histories.items():
        if observer not in setup:
            continue
        for e in rows:
            unit = target(e)
            if not unit or unit.get("m_tag") not in owners:
                continue
            u = owners[unit["m_tag"]]
            pid,name,word = actors[u]
            if observer==u or (unit["m_snapshotControlPlayerId"],unit["m_snapshotUpkeepPlayerId"])!=(pid,pid):
                continue
            t = e["_gameloop"]
            live = at(states[divmod(word,1<<width)],t)
            if live is None or live[0]>=t or live[1:]!=(name,pid,True):
                continue
            series = scans[u,observer]
            p = xy(unit["m_snapshotPoint"]),live[0]
            if series.setdefault(t,p)!=p:
                series[t] = None
    samples = defaultdict(dict)
    for (u,observer),series in sorted(scans.items()):
        for t,a in series.items():
            b = series.get(t+1)
            if not a or not b or a[1]!=b[1] or a[0]==b[0]:
                continue
            samples[u].setdefault(t,(observer,a[0],b[0],a[1]))
    return samples


def angle(start,end,point):
    """Classify a ray by integer products. Tolerances are diagnostic choices."""
    dx,dy = end[0]-start[0],end[1]-start[1]
    x,y = point[0]-start[0],point[1]-start[1]
    product = (dx*dx+dy*dy)*(x*x+y*y)
    if not product:
        return None
    if dx*x+dy*y<=0:
        return "far"
    cross = (dx*y-dy*x)**2
    if 128**2*cross<=product:
        return "near"
    return "far" if 16**2*cross>=product else "between"


def preference(start,end,before,after):
    a,b = angle(start,end,before),angle(start,end,after)
    if (a,b)==("near","far"):
        return "previous"
    if (a,b)==("far","near"):
        return "current"
    if a==b=="near":
        return "both"
    return "undecided"


def bank_after(before,row):
    k = row["_eventid"]
    if k in (25,29,101,102):
        return None
    if k!=28 or row["m_controlGroupId"]!=10:
        return before
    d = row["m_delta"]
    if before is None and d["m_removeMask"]!={"ZeroIndices":[]}:
        return None
    try:
        remaining = remove_items(sorted(before or ()),d["m_removeMask"])
    except ValueError:
        return None
    return set(remaining)|set(d["m_addUnitTags"])

def contrasts(rows,actor,states):
    """Emit the earlier distinct point and the point encoded at the comparison tick."""
    pid,name,word = actor
    track = states[divmod(word,1<<18)]
    bank = set()
    high = 0
    uses = Counter(e.get("m_sequence") for e in rows)
    prior = issue = None
    for j,e in enumerate(rows):
        k,t,q = e["_eventid"],e["_gameloop"],e.get("m_sequence")
        fresh = q==high+1
        high = max(high,q or 0)
        if k not in (27,103,104,105):
            bank = bank_after(bank,e)
            prior = issue = None
            continue
        prev = rows[j-1] if j else None
        nxt = rows[j+1] if j+1<len(rows) else None
        if k==103:
            if not (is_close(e) or (prev and paired(prev,e))):
                prior = None
            continue
        before = prior
        prior = None
        if k==27:
            issue = e
        obj = target(e)
        if bank!={word} or not obj or "x" not in obj:
            continue
        current = at(track,t)
        if not current or current[0]>=t or current[1:]!=(name,pid,True):
            continue
        if k==27:
            role = "issue"
        elif issue is None or descriptor(issue)!=ORDINARY:
            continue
        elif q is None:
            role = "keyless"
        elif (prev and is_close(prev) and prev["_gameloop"]<t and fresh and uses[q]==2
              and paired(e,nxt) and nxt["i"]==e["i"]+1):
            role = "pair"
        else:
            continue
        point = xy(obj)
        prior = point,t,current[0]
        if (not before or before[1]>=t or before[2]!=current[0] or before[0]==point
                or issue is None or descriptor(issue)!=ORDINARY):
            continue
        if nxt and nxt["_gameloop"]==t:
            at_end = j+2 if role=="pair" else j+1
            while at_end<len(rows) and rows[at_end]["_gameloop"]==t and is_close(rows[at_end]):
                at_end += 1
            if at_end<len(rows) and rows[at_end]["_gameloop"]==t:
                continue
        following = None
        for z in range(j+1,len(rows)):
            future = rows[z]
            if future["_gameloop"]>t+3:
                break
            if is_close(future) or (z==j+1 and paired(e,future)):
                continue
            other = target(future)
            if other and "x" in other:
                following = xy(other)
            break
        yield e["i"],role,t,before[0],point,current[0],following


def assess(histories,events,width=18,select=contrasts):
    actors,setup = bind(events,width)
    states = timeline(events)
    samples = edges(histories,actors,setup,states,width)
    counts,table = Counter(),defaultdict(Counter)
    examples = []
    for u,actor in actors.items():
        for i,role,t,old,new,start,following in select(histories.get(u,()),actor,states):
            counts[role] += 1
            found = {}
            for offset in OFFSETS:
                edge = samples[u].get(t+offset)
                if edge is None or edge[3]!=start:
                    continue
                observer,a,b,_ = edge
                check(observer!=u,"Self sample")
                outcome = preference(a,b,old,new)
                table[role+"/"+str(offset)][outcome] += 1
                other = preference(a,b,following,new) if following is not None else "absent"
                if following is not None:
                    table[role+"/next/"+str(offset)][other] += 1
                found[offset] = observer,outcome,other
            if 0 in found and 2 in found and found[0][0]==found[2][0]:
                a,b = found[0][1],found[2][1]
                table[role+"/joint"][a+"/"+b] += 1
                if role in ("pair","repeat") and (a,b)==("previous","current"):
                    examples.append(i)
                    table[role+"/switch"][found[2][2]] += 1
    return dict(bound=len(actors),moving_edges=sum(map(len,samples.values())),eligible=counts,
                comparisons=table,switches=sorted(examples))

def analyze(job):
    path,group,build,key,expected,_ = job
    protocol,raw,_ = members(path,key,build)
    check(digest(raw)==expected,"Different game member")
    with closing(MPQArchive(path)) as arc:
        tracker = read_member(arc,"replay.tracker.events")
    events = list(protocol.decode_replay_tracker_events(tracker))
    streams = defaultdict(list)
    bits = 0
    for i,e in enumerate(protocol.decode_replay_game_events(raw)):
        bits += e["_bits"]
        if e["_eventid"] in FILTER:
            e["i"] = i
            streams[user(e)].append(e)
    check(bits==len(raw)*8,"Partial game member")
    measured = assess(streams,events)
    check(measured["bound"]>0,"No matched spawns")
    return key,dict(group=group,game=expected,tracker=digest(tracker),**measured)


def summarize(recordings):
    groups = {}
    for key,record in recordings.items():
        name = record["group"]
        total = groups.setdefault(name,dict(eligible=Counter(),comparisons=defaultdict(Counter),
                                            recordings=0,bound=0,moving_edges=0))
        total["recordings"] += 1
        total["eligible"].update(record["eligible"])
        for attr in ("bound","moving_edges"):
            total[attr] += record[attr]
        for label,counts in record["comparisons"].items():
            total["comparisons"][label].update(counts)
    return groups


def measure(ten,controls,public,workers):
    jobs = [row for row in cases(ten,controls,public) if row[2] in (41810,42178)]
    check(len(jobs)==len({row[4] for row in jobs})==30,"Unexpected sample")
    with ProcessPoolExecutor(max_workers=workers) as pool:
        recordings = dict(pool.map(analyze,jobs))
    return dict(groups=summarize(recordings),recordings=recordings,inputs_added=0,
                precise_point_verified=False,dispatch_verified=False,playback_verified=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("ten","controls","public","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--workers",type=int,choices=(1,2,3),default=2)
    args = vars(cli.parse_args())
    out = args.pop("output")
    report = measure(**args)
    with out.open("xb") as f:
        f.write((json.dumps(report,sort_keys=True,separators=(",",":"))+"\n").encode())
    for key,group in report["groups"].items():
        print(key,group["eligible"],group["comparisons"]["pair/joint"])
