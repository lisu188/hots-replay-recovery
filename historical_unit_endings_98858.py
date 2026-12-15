"""Check the shape of historical closes without selecting for their presence."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from command_descriptor_history_98858 import cases, descriptor
from literal_inputs_98785 import check, digest
from paired_point_starts_98858 import FAMILY, LEGACY, TRACKED
from symbolic_command_starts import members


def sequence(c):
    return c.get("m_sequence")


def windows(items):
    """Stop at a fresh paired K+1. Do not select on the count or place of closes."""
    uses = Counter(sequence(r) for _,r in items if r["_eventid"] in FAMILY)
    high = 0
    for j,(i,row) in enumerate(items):
        k,t = row["_eventid"],row["_gameloop"]
        q = sequence(row)
        before = high
        if k in FAMILY:
            high = max(high,q or 0)
        if (k!=27 or not j or not q or q<=before or uses[q]!=1 or uses[q+1]!=2
                or descriptor(row)!=LEGACY or set(row["m_data"])!={"TargetUnit"}):
            continue
        pos = j+1
        closes,updates = [],[]
        while pos<len(items):
            u = items[pos][1]
            if sequence(u) is not None:
                break
            if u["_eventid"]==105:
                updates.append(pos)
            elif u["_eventid"]==103 and u["m_state"]==0:
                closes.append(pos)
            else:
                break
            pos += 1
        if not updates or pos+1>=len(items):
            continue
        a,change = items[pos]
        b,boundary = items[pos+1]
        if (change["_eventid"] not in (104,105) or a+1!=b or boundary["_eventid"]!=103
                or boundary["m_state"]!=2 or sequence(change)!=q+1 or sequence(boundary)!=q+1
                or change["_gameloop"]!=boundary["_gameloop"]):
            continue
        yield j,updates,closes,pos,t-items[j-1][1]["_gameloop"]


def score(items):
    results = defaultdict(Counter)
    for j,updates,closes,pos,gap in windows(items):
        src = items[j][1]["m_data"]["TargetUnit"]
        group = ["any"]
        if gap>=3:
            group.append("spaced")
            if all(items[k][1]["m_target"]==src for k in updates):
                group.append("spaced_identical")
            if all(dict(items[k][1]["m_target"],m_snapshotPoint=src["m_snapshotPoint"])==src
                   for k in updates):
                group.append("spaced_same_metadata")
        for key in group:
            c = results[key]
            c["intervals"] += 1
            c["unit_updates"] += len(updates)
            if len(closes)!=1:
                c["missing" if not closes else "multiple"] += 1
                continue
            end = closes[0]
            c["one"] += 1
            if end!=pos-1:
                c["premature"] += 1
            elif items[end][1]["_gameloop"]>=items[pos][1]["_gameloop"]:
                c["no_later_tick"] += 1
            else:
                c["last_and_separated"] += 1
    return results


def examine(case):
    path,group,build,replay,member,schema = case
    p,raw,_ = members(path,replay,build)
    check(schema is None and digest(raw)==member,"Wrong recording")
    users,bits = defaultdict(list),0
    for i,r in enumerate(p.decode_replay_game_events(raw)):
        bits += r["_bits"]
        if r["_eventid"] in TRACKED:
            users[r["_userid"]["m_userId"]].append((i,r))
    check(bits==8*len(raw),"Partial source")
    totals = defaultdict(Counter)
    for rows in users.values():
        for g,c in score(rows).items():
            totals[g].update(c)
    return group,totals


def measure(ten,controls,public,workers):
    jobs = [job for job in cases(ten,controls,public) if job[2] in (41810,42178)]
    check(len(jobs)==30,"History count")
    result = defaultdict(lambda:defaultdict(Counter))
    with ProcessPoolExecutor(workers) as pool:
        for group,counters in pool.map(examine,jobs):
            for name,c in counters.items():
                result[group][name].update(c)
                result[group][name]["recordings"] += 1
    return result


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("ten","controls","public"):
        cli.add_argument(key,type=Path)
    cli.add_argument("--workers",type=int,choices=(1,2,3),default=2)
    print(json.dumps(measure(**vars(cli.parse_args())),sort_keys=True,indent=2))
