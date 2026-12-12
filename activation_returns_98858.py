"""Compare targets before fresh activations with the first later order on the same key."""
from argparse import ArgumentParser
from bisect import bisect_right
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from activation_comparison_98858 import compare, is_close, paired, target
from command_descriptor_history_98858 import cases, descriptor, digest
from historical_point_delta_98858 import FILTER
from literal_inputs_98785 import check
from mpq_reader import MPQArchive
from protocol_loader import load_protocol
from symbolic_command_starts import members


def starts(rows,build):
    """Same start definitions as activation_comparison, plus recorded ordinary issues."""
    ordinary = (0x100108 if build in (41810,42178) else 0x80108,None,None,None,None)
    last = None
    eligible = False
    high = 0
    for j,e in enumerate(rows):
        k,q = e["_eventid"],e.get("m_sequence")
        prev,nxt = rows[j-1] if j else None,rows[j+1] if j+1<len(rows) else None
        if k not in (27,103,104,105):
            eligible = False
            last = None
            continue
        fresh = q==high+1
        if q:
            high = max(high,q)
        if (eligible and last is not None and fresh and is_close(prev)
                and e["_gameloop"]>prev["_gameloop"]):
            if k==103 and e["m_state"]==2:
                yield "bare",last,j
            elif paired(e,nxt) and e["i"]+1==nxt["i"]:
                yield "paired",last,j+1
        if k==103:
            if not is_close(e) and not (prev and paired(prev,e)):
                last = None
            continue
        value = target(e)
        if k==27:
            eligible = descriptor(e)==ordinary and value is not None
            if eligible and fresh:
                yield "recorded",e,j
        last = e if value is not None else None


def relation(before,after):
    if after is None:
        return "missing"
    if before==after:
        if "m_tag" not in before:
            return "PP_exact"
        return "UU_exact" if before["m_tag"] else "UU_zero_exact"
    return next(compare(before,after))


def record(stats,label,origin,end):
    value = relation(target(origin),target(end))
    stats[label][value] += 1
    return value


def score(rows,build,stats,examples):
    orders = defaultdict(list)
    for i,e in enumerate(rows):
        if e["_eventid"]==27:
            orders[e["m_sequence"]].append(i)
    for kind,old,i in starts(rows,build):
        event = rows[i]
        key = event["m_sequence"]
        counts = stats[kind+"_windows"]
        counts["starts"] += 1
        if kind=="bare" and i+1<len(rows):
            first = rows[i+1]
            if first["_eventid"] in (104,105) and first["m_sequence"] is None:
                record(stats,"bare_next_keyless",old,first)
            elif is_close(first):
                counts["next_close"] += 1
        positions = orders.get(key,())
        pos = bisect_right(positions,i)
        if pos==len(positions):
            continue
        j = positions[pos]
        end = rows[j]
        middle = rows[i+1:j]
        counts["returns"] += 1
        counts["more_returns"] += pos+1<len(positions)
        counts["other_order"] += any(r["_eventid"]==27 for r in middle)
        counts["same_key_between"] += any(r.get("m_sequence")==key and
                                           r["_eventid"] in (103,104,105) for r in middle)
        groups = ["all"]
        if not any(r["_eventid"] in (104,105) for r in middle):
            groups.append("unupdated")
            if len(middle)==1 and middle[0]["_eventid"]==27 and middle[0]["m_sequence"]==key+1:
                groups.append("single")
        origin = rows[i-1] if kind=="paired" else old
        age = end["_gameloop"]-event["_gameloop"]
        for group in groups:
            label = kind+"_"+group
            value = record(stats,label,origin,end)
            stats[label+"_delay"][str(min(age,4))] += 1
            if group=="single":
                stats[label+"_delay_target"][str(min(age,4))+"/"+value] += 1
            if kind=="paired":
                previous = record(stats,"prior_"+group,old,end)
                # Both the physical update and the earlier target are independently observable.
                if target(old)!=target(origin):
                    outcome = ("earlier" if target(old)==target(end) else
                               "activation" if target(origin)==target(end) else "neither")
                    stats["distinct_"+group][outcome] += 1
                    stats["distinct_"+group][previous+"/"+value] += 1
                    if group=="single":
                        examples.setdefault("distinct_"+outcome,
                                            [age,old["i"],origin["i"],event["i"],end["i"]])
        if kind=="bare" or groups[-1]=="single":
            # Keep one shortest-delay example per class. No payloads or user IDs are emitted.
            tag = kind+"_"+groups[-1]+"_"+value
            example = [age,old["i"],origin["i"],event["i"],end["i"]]
            if tag not in examples or example<examples[tag]:
                examples[tag] = example


def analyze(case):
    path,group,build,replay,game,schema = case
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
    stats,examples = defaultdict(Counter),{}
    for rows in users.values():
        score(rows,build,stats,examples)
    return replay,dict(group=group,game=game,stats=stats,examples=examples)


def measure(ten,controls,public,workers):
    jobs = [job for job in cases(ten,controls,public) if job[2]<=65006]
    check(len(jobs)==33,"Different historical cohort")
    with ProcessPoolExecutor(max_workers=workers) as pool:
        records = dict(pool.map(analyze,jobs))
    summary = defaultdict(Counter)
    for item in records.values():
        for label,c in item["stats"].items():
            summary[label].update(c)
    check(summary["bare_windows"]["starts"]==25779 and summary["paired_windows"]["starts"]==439828,
          "Different activation population")
    return dict(summary=summary,recordings=records)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("ten","controls","public","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--workers",type=int,default=3)
    args = vars(cli.parse_args())
    output = args.pop("output")
    result = measure(**args)
    with output.open("xb") as f:
        f.write((json.dumps(result,sort_keys=True,separators=(",",":"))+"\n").encode())
