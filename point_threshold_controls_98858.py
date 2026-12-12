"""Measure consecutive target displacements in the physical build 98785 and 98858 captures."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from closed_point_controls_98858 import table
from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from single_prefix_98858 import REPORT

LIMIT = 256**2
BUCKETS = ("zero","below","equal","above")


def point(raw, row, user):
    """Unpack XY directly from a type-104 frame or any point-targeted type-27 frame."""
    i,t,k,seq,eligible,_,offset,size,prior = row
    end = offset+size
    pos = 8*offset
    def take(n):
        nonlocal pos
        out = 0
        while n:
            byte,shift = divmod(pos,8)
            width = min(n,8-shift)
            out = (out<<width) | ((raw[byte]>>shift)&((1<<width)-1))
            n -= width
            pos += width
        return out
    check(take((6,14,22,32)[take(2)])==t-prior and take(5)==user and take(7)==k,
          "Different frame boundary")
    if k==27:
        flags = take(26)
        ability = take(1)
        if ability:
            pos += 21
            if take(1):
                pos += 8
        if take(2)!=1:
            check(eligible is None, "Missing eligible target")
            return None
    else:
        check(k==104 and (1+take(32) if take(1) else None)==seq, "Different update key")
    x,y = take(20),take(20)
    pos += 32
    if k==27:
        vector = take(1)
        if vector:
            pos += 72
        check(take(32)+1==seq,"Different issuing key")
        optional = False
        for _ in range(2):
            if take(1):
                optional = True
                pos += 32
        check(eligible==(None if ability or vector or optional else flags),"Different issue shape")
    check(take((-pos)%8)==0 and pos==8*end, "Wrong frame padding or length")
    return i,t,seq,x,y


def blank():
    return dict(counts=dict.fromkeys(BUCKETS,0),examples={})


def retain(examples, bucket, example):
    # Entries begin with squared distance, recording hash and previous/current ordinals.
    if bucket not in examples or (example>examples[bucket] if bucket=="below" else example<examples[bucket]):
        examples[bucket] = example


def note(stats, label, key, a, b):
    dx,dy = b[3]-a[3],b[4]-a[4]
    d2 = dx*dx+dy*dy
    bucket = "zero" if not d2 else "below" if d2<LIMIT else "equal" if d2==LIMIT else "above"
    if label not in stats:
        stats[label] = blank()
    s = stats[label]
    s["counts"][bucket]+=1
    retain(s["examples"],bucket,[d2,key,a[0],b[0],dx,dy,b[1]-a[1]])
    return d2


def verify_example(raw, r, uid, protocol):
    frame = raw[r[6]:r[6]+r[7]]
    event, = protocol.decode_replay_game_events(frame)
    check((event["_eventid"],event["_userid"]["m_userId"],event["m_sequence"],event["_gameloop"])
          ==(r[2],int(uid),r[3],r[1]-r[8]) and encode_game_events([event],protocol)==frame,
          "Different physical example")
    if r[2]==105:
        return None
    pt = event["m_target"] if r[2]==104 else event["m_data"]["TargetPoint"]
    check((pt["x"],pt["y"])==point(raw,r,int(uid))[3:],"Coordinate decoder disagreement")
    return pt


def score(job):
    key,path,index,proof = job
    meta,users,h = table(index)
    build = 98785 if proof["group"]=="98785" else 98858
    check(meta["replay"]==key==digest(path.read_bytes()) and meta["size"]==path.stat().st_size
          and meta["build"]==build and meta["game"]==proof["game"] and h==proof["index"],
          "Different control, build or history index")
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc,"replay.game.events")
    check(digest(raw)==meta["game"],"Different game member")
    stats, exceptions = {}, []
    updates = samples = 0
    protocol = target_protocol()
    for uid,items in users.items():
        counts = Counter(r[3] for r in items if r[2]==27)
        previous = None
        prior_point = None
        active = {}
        sampled = set()
        for j,r in enumerate(items):
            kind,seq = r[2:4]
            if kind in (25,101,102):
                active.clear()
                previous = None
            elif kind in (103,105):
                active.pop(seq,None)
            elif kind in (27,104):
                value = point(raw,r,int(uid))
                if value is None:
                    continue
                if kind not in sampled:
                    verify_example(raw,r,uid,protocol)
                    sampled.add(kind)
                    samples+=1
                if kind==27:
                    if seq and counts[seq]==1 and r[4]==0x80108:
                        active[seq] = (j,value,"initial")
                else:
                    updates+=1
                    if previous is not None:
                        d2 = note(stats,"any_previous",key,previous,value)
                        if previous[2]!=seq:
                            note(stats,"different_key",key,previous,value)
                        elif d2<=LIMIT:
                            example = [s for s in items[prior_point:j+1] if s[3]==seq]
                            for event in example:
                                verify_example(raw,event,uid,protocol)
                            exceptions.append([d2,[[s[0],s[2]] for s in example]])
                    if seq in active:
                        prior,reference,phase = active[seq]
                        note(stats,"linked_"+phase,key,reference,value)
                        if prior==j-1:
                            note(stats,"adjacent_"+phase,key,reference,value)
                        if previous is not None:
                            note(stats,"previous_"+phase,key,previous,value)
                        active[seq] = (j,value,"later")
                previous,prior_point = value,j
    selected = {i for s in stats.values() for case in s["examples"].values() for i in case[2:4]}
    for uid,items in users.items():
        for r in items:
            if r[0] in selected:
                verify_example(raw,r,uid,protocol)
                selected.remove(r[0])
                samples += 1
    check(not selected,"Missing boundary example")
    return key,dict(build=build,group=proof["group"],game=meta["game"],updates=updates,samples=samples,
                    counts={n:s["counts"] for n,s in stats.items()},short_same_key=exceptions),stats


def measure(paths, original, additional, fresh, holdout, previous, workers):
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
    summary, cases = {}, {}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for key,case,stats in pool.map(score,jobs):
            cases[key] = case
            for group in [str(case["build"])] + (["holdout"] if case["group"]=="holdout" else []):
                totals = summary.setdefault(group,{})
                for label,row in stats.items():
                    if label not in totals:
                        totals[label] = blank()
                    out = totals[label]
                    for bucket,n in row["counts"].items():
                        out["counts"][bucket]+=n
                    for bucket,example in row["examples"].items():
                        retain(out["examples"],bucket,example)
    check(len({c["game"] for c in cases.values()})==71 and
          Counter(c["build"] for c in cases.values())=={98785:14,98858:57},"Different modern recordings")
    return dict(inventory=REPORT,limit_squared=LIMIT,summary=summary,controls=cases)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("paths","original","additional","fresh","holdout","previous","output"):
        cli.add_argument(n,type=Path)
    cli.add_argument("--workers",type=int,default=3)
    args = vars(cli.parse_args())
    dest = args.pop("output")
    result = measure(**args)
    with dest.open("xb") as f:
        f.write((json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
    for group,labels in result["summary"].items():
        for name,stat in sorted(labels.items()):
            print(group,name,tuple(stat["counts"].values()),{k:w[0] for k,w in stat["examples"].items()})
