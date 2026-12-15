"""Measure clear high-key intervals independently of their state-zero count."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from command_descriptor_history_98858 import cases, digest
from historical_point_delta_98858 import FILTER
from literal_inputs_98785 import check
from mpq_reader import MPQArchive
from ordinary_intervals_98858 import FAMILY, boundaries
from protocol_loader import load_protocol
from symbolic_command_starts import members


def opening(rows,offset,last,uses,high):
    """Classify a fresh issue, or a fresh activation with an optional physical prefix."""
    item = rows[offset]
    key = item.get("m_sequence")
    if not key:
        return None
    if item["_eventid"]==27:
        shape = "issue"
    else:
        if item.get("m_state")!=2:
            return None
        shape = "bare"
        if offset>last+1:
            before = rows[offset-1]
            if before["_eventid"] in (104,105) and before["m_sequence"]==key:
                if before["_gameloop"]!=item["_gameloop"] or before["i"]+1!=item["i"]:
                    return None
                shape = "point" if before["_eventid"]==104 else "unit"
                offset -= 1
    if uses[key]!=1+int(shape in ("point","unit")) or key<=high[offset]:
        return None
    return offset,shape


def intervals(rows,build):
    """Do not use the position or count of closes for admission."""
    starts = list(boundaries(rows,build,True))
    high = []
    top = 0
    uses = Counter()
    for e in rows:
        high.append(top)
        value = e.get("m_sequence")
        if value and e["_eventid"] in FAMILY:
            uses[value] += 1
            top = max(top,value)
    for (i,_,_),(j,_,_) in zip(starts,starts[1:]):
        left = opening(rows,i,-1,uses,high)
        right = opening(rows,j,i,uses,high)
        if left is None or right is None or left[1]=="bare" or right[1]=="issue":
            continue
        x,y = left[0],right[0]
        if not all(e["_eventid"] in (103,104,105) and e.get("m_state",0)==0
                   and e["m_sequence"] is None for e in rows[i+1:y]):
            continue
        relation = "next" if rows[j]["m_sequence"]==rows[i]["m_sequence"]+1 else "jump"
        yield x,i,y,j,left[1],right[1],relation


def collect(rows,build,table,examples):
    for x,i,y,j,kind,boundary,relation in intervals(rows,build):
        body = rows[i+1:y]
        closes = [v for v in body if v["_eventid"]==103]
        group = kind+"/"+relation
        counts = table[group]
        counts["windows"] += 1
        counts["right_"+boundary] += 1
        if len(closes)!=1:
            counts["none" if not closes else "many"] += 1
            examples.setdefault(group,[rows[x]["i"],rows[j]["i"]])
            continue
        counts["one"] += 1
        if body[-1]["_eventid"]!=103:
            counts["more_after"] += 1
        elif body[-1]["_gameloop"]==rows[j]["_gameloop"]:
            counts["same_tick"] += 1
        else:
            counts["separated"] += 1


def analyze(case):
    path,group,build,key,game,schema = case
    if schema is None:
        p,raw,_ = members(path,key,build)
    else:
        check(digest(path.read_bytes())==key,"Unexpected transitional recording")
        p = load_protocol(build)
        check(digest(Path(p.__file__).read_bytes().replace(b"\r\n",b"\n"))==schema,"Protocol changed")
        with closing(MPQArchive(path)) as arc:
            head = p.decode_replay_header(arc.header["user_data_header"]["content"])
            check(head["m_version"]["m_build"]==head["m_version"]["m_baseBuild"]==
                  head["m_dataBuildNum"]==build,"Different build")
            raw = arc.read_file("replay.game.events")
    check(digest(raw)==game,"Wrong game member")
    histories = defaultdict(list)
    bits = 0
    for i,e in enumerate(p.decode_replay_game_events(raw)):
        bits += e["_bits"]
        if e["_eventid"] in FILTER:
            e["i"] = i
            histories[e["_userid"]["m_userId"]].append(e)
    check(bits==8*len(raw),"Incomplete recording")
    summary,examples = defaultdict(Counter),{}
    for rows in histories.values():
        collect(rows,build,summary,examples)
    return key,dict(group=group,game=game,counts=summary,exceptions=examples)


def measure(ten,controls,public,workers):
    jobs = [job for job in cases(ten,controls,public) if job[2]<=65006]
    check(len(jobs)==len({v[4] for v in jobs})==33,"Different historical inventory")
    with ProcessPoolExecutor(max_workers=workers) as pool:
        recordings = dict(pool.map(analyze,jobs))
    groups = defaultdict(lambda:defaultdict(Counter))
    for report in recordings.values():
        for shape,counts in report["counts"].items():
            for name in (report["group"],"all"):
                groups[name][shape].update(counts)
    return dict(groups=groups,recordings=recordings,inputs_added=0,sequence_observed=False)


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
    for name,v in sorted(report["groups"]["all"].items()):
        print(name,v)
