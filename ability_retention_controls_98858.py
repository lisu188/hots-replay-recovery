"""Classify actual references to explicit order keys in independently indexed public games."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from bounded_aim_controls_98858 import check_boundary
from closed_point_controls_98858 import physical, table
from literal_inputs_98785 import SOURCE, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from order_exposure_98858 import target
from single_prefix_98858 import REPORT


def explicit(raw, offset):
    # The delta precedes the 5-bit user, 7-bit event ID and 26 command bits.
    bit = (8,16,24,34)[raw[offset]&3]+5+7+26
    return (raw[offset+bit//8] >> (bit%8)) & 1


def histories(rows):
    """Exclude any key that occurs on more than one order or before its issue."""
    issues = Counter(row[3] for row in rows if row[2]==27)
    uses = defaultdict(list)
    for row in rows:
        if row[2] in (103,104,105):
            uses[row[3]].append(row)
    for row in rows:
        if row[2]!=27:
            continue
        key = row[3]
        refs = uses.get(key,())
        if key is not None and issues[key]==1 and (not refs or refs[0][0]>row[0]):
            yield row,refs


def identify(event):
    a=event["m_abil"]
    check(a is not None,"Unexpected ability presence bit")
    shape,=event["m_data"]
    if (a["m_abilCmdData"] is not None or a["m_abilCmdIndex"]!=0
            or any(event[field] is not None for field in ("m_unitGroup","m_vector","m_otherUnit"))):
        return None
    return a["m_abilLink"],event["m_cmdFlags"],shape


def score(raw, users, codec):
    modes=defaultdict(Counter)
    totals=Counter()
    for user,rows in users.items():
        uid=int(user)
        for row,refs in histories(rows):
            if not explicit(raw,row[6]):
                continue
            order=check_boundary(raw,row,uid,codec)
            mode=identify(order)
            if mode is None:
                continue
            link,flags,shape=mode
            held=bool(flags & (1<<19))
            key=f"{link}/{flags}/{shape}"
            side="held" if held else "clear"
            totals[side]+=1
            if refs:
                totals[side+"_used"]+=1
                for ref in refs:
                    if ref[2]==103:
                        physical(raw,ref,uid,False)
                    else:
                        target(raw,ref,uid)
            bucket=modes[key]
            bucket["orders"]+=1
            if refs:
                bucket["used"]+=1
                bucket["closed"]+=int(refs[-1][2]==103)
                bucket["updated"]+=int(any(r[2]!=103 for r in refs))
    return dict(modes=dict(modes), totals=totals)


def analyze(job):
    key, path, index, proof=job
    meta,users,h=table(index)
    build=98785 if proof["group"]=="98785" else 98858
    check((h,meta["replay"],meta["game"],meta["size"],meta["build"])==
          (proof["index"],key,proof["game"],path.stat().st_size,build)
          and digest(path.read_bytes())==key,"Incorrect control inventory")
    with closing(MPQArchive(path)) as arc:
        body=read_member(arc,"replay.game.events")
    check(digest(body)==proof["game"],"Changed control stream")
    return key,build,score(body,users,target_protocol())


def aggregate(items):
    modes=defaultdict(Counter)
    totals=Counter()
    for sample in items:
        totals.update(sample["totals"])
        for key,data in sample["modes"].items():
            modes[key].update(data)
            modes[key]["games"]+=1
    return dict(games=len(items),totals=totals,modes=dict(modes))


def measure(paths, original, additional, fresh, holdout, previous, workers):
    files=json.loads(paths.read_bytes())
    raw=previous.read_bytes()
    check(digest(raw)==REPORT,"Different controls")
    records=json.loads(raw)["controls"]
    check(records.keys()|{SOURCE}==files.keys() and SOURCE not in records,"Inventory mismatch")
    jobs=[]
    for key,proof in sorted(records.items()):
        group=proof["group"]
        if group=="41810":
            continue
        folder={"holdout":holdout,"final6":fresh,"additional10":additional}.get(group,original)
        jobs.append((key,Path(files[key]),folder/(key+".private.z"),proof))
    check(len({j[3]["game"] for j in jobs})==len(jobs)==71,"Incorrect or duplicated controls")
    groups=defaultdict(list)
    proofs={}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i,(key,build,result) in enumerate(pool.map(analyze,jobs),1):
            groups[build].append(result)
            proofs[key]=digest(json.dumps(result,sort_keys=True,separators=(",",":")).encode())
            if i%10==0:
                print(i,flush=True)
    check(len(groups[98785])==14 and len(groups[98858])==57,"Different cohort sizes")
    return dict(controls=REPORT,summary={str(k):aggregate(v) for k,v in groups.items()},
                recording_digests=proofs,admission_proven=False,promoted_inputs=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("paths","original","additional","fresh","holdout","previous","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--workers",type=int,choices=(1,2,3),default=2)
    args=vars(cli.parse_args())
    out=args.pop("output")
    receipt=measure(**args)
    with out.open("xb") as f:
        f.write((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
    print({k:v["totals"] for k,v in receipt["summary"].items()})
