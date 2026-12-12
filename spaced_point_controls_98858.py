"""Hide update and close sequences when scoring separated consecutive ordinary point intervals."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from functools import partial
import json
from pathlib import Path

from closed_point_controls_98858 import physical, table
from command_descriptor_history_98858 import receipt
from hanamura_transition_67679 import GAME, REPLAY, EXAMPLE
from literal_inputs_98785 import SOURCE, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from order_exposure_98858 import target
from protocol_loader import load_protocol
from score_public_command_transition import SCHEMAS
from single_prefix_98858 import REPORT


def windows(masked):
    """Consume only tick, event ID, issue key and issue target class."""
    counts = Counter(q for t,k,q,shape in masked if k==27)
    high = 0
    for i,(tick,kind,key,shape) in enumerate(masked):
        if kind!=27:
            continue
        fresh = key>high
        high = max(high,key)
        if not i or not fresh or counts[key]!=1 or shape!="P" or masked[i-1][1]!=103:
            continue
        c = i+1
        while c<len(masked) and masked[c][1]==104:
            c += 1
        if c+1>=len(masked) or masked[c][1]!=103:
            continue
        nxt,k,q,what = masked[c+1]
        if k==27 and what in ("P","U") and q==key+1 and counts[q]==1 and nxt>masked[c][0]:
            yield i,c,key,tick-masked[i-1][0],what


def score(masked,truth,stats,examples):
    for i,c,key,gap,what in windows(masked):
        n = c-i-1
        label = ("spaced" if gap>=3 else f"gap{gap}")+("_empty" if not n else "")
        counts = stats[label]
        counts["windows"] += 1
        counts["to_"+what] += 1
        counts["points"] += n
        counts["max_points"] = max(n,counts["max_points"])
        counts["four_plus"] += n>=4
        counts["twenty_plus"] += n>=20
        missing = wrong = 0
        for j in range(i+1,c+1):
            ordinal,actual = truth[j]
            which = "point" if j<c else "close"
            if actual is None:
                counts["absent_"+which] += 1
                missing += 1
            elif actual!=key:
                counts["wrong_"+which] += 1
                wrong += 1
                examples.setdefault(label+"_"+which,[truth[i-1][0],truth[i][0],ordinal,
                                                       truth[c][0],truth[c+1][0],key,actual])
        counts["any_wrong"] += bool(wrong)
        counts["complete"] += not missing


def modern(job, evaluator=None):
    key,path,index,proof = job
    meta,users,h = table(index)
    build = 98785 if proof["group"]=="98785" else 98858
    check(meta["replay"]==key==digest(path.read_bytes()) and meta["size"]==path.stat().st_size
          and meta["build"]==build and meta["game"]==proof["game"] and h==proof["index"],"Different control")
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc,"replay.game.events")
    check(digest(raw)==meta["game"],"Different game member")
    stats,examples = defaultdict(Counter),{}
    for uid,rows in users.items():
        masked,truth = [],[]
        for row in rows:
            ordinal,tick,kind,q,_,state = row[:6]
            shape = None
            if kind==27:
                data = target(raw,row,int(uid))
                shape = data[0] if data else None
            if kind==103:
                check(state==0,"Different manager state")
            masked.append((tick,kind,q if kind==27 else None,shape))
            truth.append((ordinal,q))
        if evaluator is not None:
            evaluator(masked,truth,stats,examples,(raw,rows,int(uid)))
            continue
        # All participants in the scored intervals have their actual fields
        # checked against the member, including preceding and following frames.
        for i,c,*_ in windows(masked):
            for j in (i-1,c):
                physical(raw,rows[j],int(uid),False)
            for j in range(i+1,c):
                target(raw,rows[j],int(uid))
        score(masked,truth,stats,examples)
    return key,dict(build=build,game=meta["game"],group=proof["group"],stats=stats,examples=examples)


def intermediate(job, evaluator=None):
    key,path,build,game = job
    check(digest(path.read_bytes())==key,"Wrong transition replay")
    p = load_protocol(build)
    schema = Path(p.__file__).read_bytes().replace(b"\r\n",b"\n")
    check(digest(schema)==SCHEMAS[68509 if build==67679 else build],"Transition protocol mismatch")
    with closing(MPQArchive(path)) as arc:
        raw = arc.read_file("replay.game.events")
    check(digest(raw)==game,"Wrong transition member")
    histories,truth = defaultdict(list),defaultdict(list)
    bits = 0
    for i,r in enumerate(p.decode_replay_game_events(raw)):
        bits += r["_bits"]
        k,q = r["_eventid"],r.get("m_sequence")
        if k not in (25,27,28,29,101,102,103,104,105):
            continue
        user = r["_userid"]["m_userId"]
        shape = None
        if k==27 and r["m_cmdFlags"]==0x80108 and all(r.get(f) is None for f in
                ("m_abil","m_otherUnit","m_unitGroup","m_vector")):
            shape = {"TargetPoint":"P","TargetUnit":"U"}.get(next(iter(r["m_data"])))
        classify=getattr(evaluator,"classify_explicit",None)
        if k==27 and classify and classify(r):
            shape="tap"
        if k==103:
            check(r["m_state"]==0,"Nonzero manager in transition controls")
        histories[user].append((r["_gameloop"],k,q if k==27 else None,shape))
        truth[user].append((i,q))
    check(bits==len(raw)*8,"Partial transition decode")
    stats,examples = defaultdict(Counter),{}
    for u,masked in histories.items():
        (evaluator or score)(masked,truth[u],stats,examples)
    return key,dict(build=build,game=game,group="transition",stats=stats,examples=examples)


def measure(paths,original,additional,fresh,holdout,previous,public,hanamura,workers,evaluator=None):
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
    other = [(REPLAY,hanamura/(EXAMPLE[2]+".private.StormReplay"),67679,GAME)]
    for ref in receipt("public-sequence-transition.json",
                       "f1e5a15ab36c095a6ed4a3c3abf9fb6f8ebec702346a4680b61b828f99627795"):
        if ref["physical_build"] in (66488,68509,75589):
            other.append((ref["replay_sha256"],public/(ref["git_blob_sha1"]+".private.StormReplay"),
                          ref["physical_build"],ref["game_member_sha256"]))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        cases = dict(pool.map(partial(intermediate,evaluator=evaluator),other))
        if evaluator is None:
            for case in cases.values():
                print(case["build"],dict(case["stats"]["spaced"]),flush=True)
        cases.update(pool.map(partial(modern,evaluator=evaluator),jobs))
    check(Counter(c["build"] for c in cases.values())=={66488:1,67679:1,68509:1,75589:1,98785:14,98858:57}
          and len({c["game"] for c in cases.values()})==75,"Different controls")
    groups = defaultdict(lambda:defaultdict(Counter))
    for item in cases.values():
        for cls,c in item["stats"].items():
            dest = groups[item["build"]][cls]
            longest = max(dest["max_points"],c["max_points"])
            dest.update(c)
            dest["max_points"] = longest
    return dict(inventory=REPORT,summary=groups,recordings=cases)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("paths","original","additional","fresh","holdout","previous","public","hanamura","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--workers",type=int,choices=(1,2,3),default=3)
    args = vars(cli.parse_args())
    output = args.pop("output")
    result = measure(**args)
    with output.open("xb") as f:
        f.write((json.dumps(result,sort_keys=True,separators=(",",":"))+"\n").encode())
