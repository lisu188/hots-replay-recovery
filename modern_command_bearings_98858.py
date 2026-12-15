"""Measure movement after physical same-descriptor 98858 point orders."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from activation_comparison_98858 import target
from command_bearings_98858 import assess, bank_after, summarize, user, xy
from command_descriptor_history_98858 import descriptor, digest
from historical_point_delta_98858 import FILTER
from literal_inputs_98785 import check, read_case
from match_selections import at
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from talent_inverse_98858 import PINS, read_report

ORDINARY = (0x80108,None,None,None,None)


def close(e,k):
    return e is not None and e.get("m_state")==0 and k and k==e.get("m_sequence")


def repeated(rows,actor,states):
    """Retain physical order K directly after a keyed close and a visible point."""
    pid,name,word = actor
    track = states[divmod(word,1<<22)]
    bank = set()
    high = 0
    issues = Counter(e.get("m_sequence") for e in rows if e["_eventid"]==27)
    prior = issue = None
    for j,e in enumerate(rows):
        k,t,q = e["_eventid"],e["_gameloop"],e.get("m_sequence")
        fresh = q==high+1
        high = max(high,q or 0)
        if k not in (27,103,104,105):
            bank = bank_after(bank,e)
            prior = issue = None
            continue
        before_key = issue["m_sequence"] if issue else None
        if k==103:
            if not close(e,before_key):
                prior = issue = None
            continue
        before = prior
        prior = None
        if k==27:
            issue = e
        obj = target(e)
        if (bank!={word} or not obj or "x" not in obj or not q or not issue or
                issues[q]!=1 or issue["m_sequence"]!=q or descriptor(issue)!=ORDINARY):
            continue
        current = at(track,t)
        if not current or current[0]>=t or current[1:]!=(name,pid,True):
            continue
        point = xy(obj)
        prior = point,t,current[0]
        if not before or before[1]>=t or before[2]!=current[0] or before[0]==point:
            continue
        prev = rows[j-1]
        if k==27:
            if not (fresh and close(prev,before_key) and prev["_gameloop"]<t):
                continue
            role = "repeat"
        else:
            if prev["_eventid"] not in (27,104):
                continue
            role = "update"
        stop = j+1
        while stop<len(rows) and rows[stop]["_gameloop"]==t and close(rows[stop],q):
            stop += 1
        if stop<len(rows) and rows[stop]["_gameloop"]==t:
            continue
        following = None
        for z in range(j+1,len(rows)):
            future = rows[z]
            if future["_gameloop"]>t+3:
                break
            if close(future,q):
                continue
            other = target(future)
            if other and "x" in other:
                following = xy(other)
            break
        yield e["i"],role,t,before[0],point,current[0],following


def analyze(job):
    key,path,spec = job
    protocol = target_protocol()
    raw,_,_,_ = read_case(path,key,spec["bytes"],98858,protocol)
    check(digest(raw)==spec["game"],"Different game member")
    with closing(MPQArchive(path)) as arc:
        head = protocol.decode_replay_header(arc.header["user_data_header"]["content"])
        check(head["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Wrong current content root")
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
    measured = assess(streams,events,22,repeated)
    check(measured["bound"]>0,"No matched spawns")
    return key,dict(group="98858",game=spec["game"],tracker=digest(tracker),**measured)


def measure(inventory,refs,workers,remaining=None):
    name = "december-unit-controls-98858.json"
    cases = read_report(inventory,PINS[name])["controls"]
    size = 12
    if remaining is not None:
        full = read_report(remaining,"28da17cd9994b09e827760ea1f4782a1413269cee6203dc03da0c8ef7672f6ea")
        roster = full["captures"]
        check(len({s["game"] for s in roster.values()})==72 and
              all(roster[k]["game"]==item["game"] for k,item in cases.items()),"Different cohort")
        cases = {k:v for k,v in roster.items() if k not in cases}
        size = 60
    inputs = {digest(path.read_bytes()):path for path in refs}
    check(inputs.keys()==cases.keys() and len(refs)==len({v["game"] for v in cases.values()})==size,
          "Unexpected current sample")
    jobs = [(key,inputs[key],cases[key]) for key in sorted(inputs)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        recordings = dict(pool.map(analyze,jobs))
    return dict(groups=summarize(recordings),recordings=recordings,inputs_added=0,dispatch_verified=False,
                playback_verified=False,precise_point_verified=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("inventory",type=Path)
    cli.add_argument("refs",nargs="+",type=Path)
    cli.add_argument("--workers",type=int,choices=(1,2,3),default=2)
    cli.add_argument("--remaining",type=Path,help="Use the other sixty recordings in the stock audit")
    cli.add_argument("--output",type=Path,required=True)
    args = vars(cli.parse_args())
    out = args.pop("output")
    report = measure(**args)
    with out.open("xb") as f:
        f.write((json.dumps(report,sort_keys=True,separators=(",",":"))+"\n").encode())
    group = report["groups"]["98858"]
    print(group["eligible"],group["comparisons"]["repeat/joint"])
