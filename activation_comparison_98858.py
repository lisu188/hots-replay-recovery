"""Compare targets across old state-two starts and within uninterrupted keyless runs."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from command_descriptor_history_98858 import cases, descriptor, digest
from historical_point_delta_98858 import FILTER, RADIUS, distance2
from literal_inputs_98785 import check
from mpq_reader import MPQArchive
from protocol_loader import load_protocol
from symbolic_command_starts import members


def target(e):
    kind = e["_eventid"]
    if kind==27:
        return e["m_data"].get("TargetPoint",e["m_data"].get("TargetUnit"))
    return e["m_target"] if kind in (104,105) else None


def compare(a,b):
    """Keep tag zero separate. Equality covers every named snapshot field."""
    shape = "".join("U" if "m_tag" in x else "P" for x in (a,b))
    if shape=="PP":
        d = distance2(a,b)
        edge = RADIUS**2
        yield "PP_"+("zero" if not d else "below" if d<edge else "boundary" if d==edge else "above")
    elif shape=="UU":
        if a["m_tag"]!=b["m_tag"]:
            yield "UU_switch"
        elif not a["m_tag"]:
            yield "UU_zero_exact" if a==b else "UU_zero_changed"
        elif a==b:
            yield "UU_exact"
        else:
            fields = {k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}
            yield "UU_xyz" if fields=={"m_snapshotPoint"} else "UU_other"
            for name in sorted(fields):
                yield "changed_"+name
    else:
        yield shape


def is_close(e):
    return e["_eventid"]==103 and e["m_state"]==0 and e["m_sequence"] is None


def paired(e,nxt):
    return (e["_eventid"] in (104,105) and e["m_sequence"] is not None
            and nxt is not None and nxt["_eventid"]==103 and nxt["m_state"]==2
            and e["m_sequence"]==nxt["m_sequence"] and e["_gameloop"]==nxt["_gameloop"])


def score(rows,build,stats,examples):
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
        step = q-high if q else None
        if q:
            high = max(high,q)
        if k==103:
            if (eligible and last is not None and step==1 and e["m_state"]==2
                    and is_close(prev) and e["_gameloop"]>prev["_gameloop"]):
                old = target(last)
                shape = "P" if "m_tag" not in old else "U" if old["m_tag"] else "zero"
                c = stats["bare"]
                c[shape] += 1
                if nxt and is_close(nxt):
                    c[shape+"_immediate_close"] += 1
                if nxt and nxt["_eventid"]==27 and nxt["m_sequence"]==q and target(nxt) is not None:
                    c["direct_return_"+next(compare(old,target(nxt)))] += 1
                examples.setdefault("bare_"+shape,[last["i"],prev["i"],e["i"]])
            # A bare activation has no visible starting target. Do not bridge it.
            if not is_close(e) and not (prev and paired(prev,e)):
                last = None
            continue
        current = target(e)
        issue = k==27 and descriptor(e)==ordinary and current is not None
        pair = paired(e,nxt)
        groups = []
        if eligible and last is not None:
            if pair:
                groups.append("pair")
                if is_close(prev):
                    groups.append("close_pair")
                    gap = e["_gameloop"]-prev["_gameloop"]
                    if gap>0:
                        groups.append("next" if step==1 else "jump" if step>1 else "nonincreasing")
                        if step==1 and e["i"]+1==nxt["i"]:
                            groups.append("adjacent")
            elif issue and step==1:
                if is_close(prev) and e["_gameloop"]>prev["_gameloop"]:
                    groups.append("close_issue")
                elif prev["_eventid"]==27:
                    groups.append("issue_issue")
        if groups:
            note(stats,examples,groups,last,e)
        if k==27:
            eligible = issue
        last = e if current is not None else None
        if not eligible or not (issue or pair):
            continue
        # A recorded issue or activation seeds a strictly delimited proxy for
        # one active key. None of the intervening updates actually carries K.
        start = j+(2 if pair else 1)
        end = start
        while end<len(rows) and rows[end]["_eventid"] in (104,105) and rows[end]["m_sequence"] is None:
            end += 1
        if end>=len(rows) or not is_close(rows[end]):
            continue
        previous = e
        for m in range(start,end):
            role = ("activation_first" if pair else "issue_first") if m==start else "continuation"
            note(stats,examples,["inside",role],previous,rows[m])
            previous = rows[m]


def note(stats,examples,groups,prior,e):
    labels = list(compare(target(prior),target(e)))
    primary = labels[0]
    delay = e["_gameloop"]-prior["_gameloop"]
    for group in groups:
        cell = stats[group]
        cell["rows"] += 1
        cell.update(labels)
        if delay==1:
            cell["one_loop_"+primary] += 1
    if primary not in ("PP_above","PU","UP"):
        examples.setdefault(groups[-1]+"_"+primary,[prior["i"],e["i"]])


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
    check(digest(raw)==game,"Different game member")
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
    groups = defaultdict(lambda:defaultdict(Counter))
    for item in records.values():
        for name,c in item["stats"].items():
            groups[item["group"]][name].update(c)
            groups["all"][name].update(c)
    return dict(groups=groups,recordings=records)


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
