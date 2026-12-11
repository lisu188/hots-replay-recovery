"""Rebuild contiguous runs of ordinary point updates with every internal reference masked."""
import argparse
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import BREAKS,FAMILY,delta_rows
from encoders import encode_game_events
from implicit_point_issues import eligible
from literal_inputs_98785 import ROOT_KEY,check,digest,native_row
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode,iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from point_sessions_98858 import verify_map
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames
from unit_update_refs_98858 import HISTORICAL,cohorts


def forecast(items,old,parent=None):
    busy=Counter(r["_gameloop"] for _,r,_,_ in items)
    issuer=seed=prior=None
    seq=None
    depth=0
    seen=Counter()
    for i,r,prev,frame in items:
        key=r["_eventid"]
        if key in BREAKS or key==27:
            if key in BREAKS:
                seen.clear()
            else:
                seen[r["m_sequence"]]+=1
            issuer=seed=prior=None
            if key==27 and eligible(r) and r["m_cmdFlags"]==(0x100108 if old else 0x80108):
                seq=r["m_sequence"]
                if seen[seq]==1 and (parent is None or i in parent and eligible(parent[i]) and
                   parent[i]["m_cmdFlags"]==0x80108 and parent[i]["m_sequence"]==seq):
                    issuer=i
            continue
        if key!=104:
            issuer=seed=prior=None
            continue
        if issuer is None:
            continue
        if busy[r["_gameloop"]]!=1:
            seed=None
        if parent is not None:
            # Only a previously published/verified parent update supplies a new seed.
            if i in parent:
                if parent[i]["_eventid"]==104 and parent[i]["m_sequence"]==seq and parent[i]["_userid"]==r["_userid"]:
                    seed,depth=i,0
                else:
                    seed=None
                prior=i
                continue
        if seed is not None:
            depth+=1
            yield i,r,prev,frame,issuer,seed,prior,seq,depth
        elif parent is None and (r["m_sequence"]==seq or old and r["m_sequence"] is None):
            # Once the seed is selected, all following keys stay hidden until the loop/stream boundary.
            seed,depth=i,0
        prior=i


def scan(case,parent=None):
    path,h,build=case
    old=build==41810
    p=load_protocol(41810) if old else target_protocol()
    check(digest(path.read_bytes())==h,"Replay differs")
    with closing(MPQArchive(path)) as arc:
        hdr=p.decode_replay_header(arc.header["user_data_header"]["content"])
        version=hdr["m_version"]
        check((version["m_build"],version["m_baseBuild"],hdr["m_dataBuildNum"])==(build,)*3,"Wrong build")
        if not old:
            check(hdr["m_ngdpRootKey"]["m_data"].hex()=={98785:ROOT_KEY,98858:ROOT}[build],"Wrong root")
        raw=read_member(arc,"replay.game.events")
    users=defaultdict(list)
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        if r["_eventid"] in FAMILY|BREAKS:
            users[r["_userid"]["m_userId"]].append((i,r,prev,frame))
    by_depth=defaultdict(Counter)
    forecast_rows={}
    encoded=[]
    reference=bytearray()
    for rows in users.values():
        for i,r,prev,wire,issuer,seed,prior,seq,depth in forecast(rows,old,parent):
            key=r["m_sequence"]
            status="absent" if key is None else "match" if seq==key else "different"
            by_depth[depth][status]+=1
            check(encode_game_events([{**r,"_gameloop":r["_gameloop"]-prev}],p)==wire,"Source wire differs")
            if not old:
                encoded.append(native_row(r,prev,p))
                reference.extend(wire)
                if len(encoded)==512:
                    check(native_encode(encoded)==reference,"Native frames differ")
                    encoded.clear()
                    reference.clear()
            if parent is not None:
                forecast_rows[i]=(r,issuer,seed,prior,seq,depth,digest(wire))
    if encoded:
        check(native_encode(encoded)==reference,"Final native frames differ")
    return dict(sha256=h,build=build,by_depth=by_depth),forecast_rows


def control(case):
    return scan(case)[0]


def run(a):
    p=target_protocol()
    geo=verify_map(a.gate,a.wells)
    parent=read_parent(a.parent,(201571,"1084ffda12a0fbaa08b80eaa1ddbed4a4da8a31ae87219c00f437f26261524a6"),
        (357885,"e58cc6f0a75ba8867371b6e5b7f9993106b82284546a234b03712b841f6fab82"),p)
    new=read_parent(a.updates,(3059,"a090d4c0643e0f43a0381475945215b728f6f0955debb6f4be73daee2ec3b228"),
        (3232,"b7d96f0a41fa2a324d60574ff3cb1c6e12f9a235583290bb40b5f73ecec63fd9"),p)
    check(parent.keys().isdisjoint(new) and len(new)==186,"Parent overlap")
    parent.update(new)
    older,train,test=cohorts(a.cohort)
    hist={digest(path.read_bytes()):path for path in a.history}
    refs={digest(path.read_bytes()):path for path in a.references}
    check(set(hist)==set(HISTORICAL) and set(refs)==older|train|test,"Different controls")
    cases=[(path,h,41810) for h,path in hist.items()]
    cases.extend((path,h,98785 if h in older else 98858) for h,path in refs.items())
    with ProcessPoolExecutor(max_workers=3) as pool:
        reports=sorted(pool.map(control,cases),key=lambda d:d["sha256"])
    origin,trials=scan((a.source,SOURCE,41810),parent)
    origin_all=control((a.source,SOURCE,41810))
    groups=[[r for r in reports if r["sha256"] in g] for g in (older,train,test,set(hist))]
    results=[]
    limit=0
    for depth in sorted(origin["by_depth"]):
        counts=[sum((r["by_depth"].get(depth,Counter()) for r in g),Counter()) for g in groups]
        recordings=[sum(r["by_depth"].get(depth,{}).get("match",0)>0 for r in g) for g in groups[:3]]
        old_count=counts[-1]+origin_all["by_depth"].get(depth,Counter())
        valid=all(c["different"]==c["absent"]==0 for c in counts[:3]) and min(recordings)>=2 and not old_count["different"]
        if valid and depth==limit+1:
            limit=depth
        results.append(dict(depth=depth,modern=[dict(c) for c in counts[:3]],recordings=recordings,historical=dict(old_count)))
    added,proofs={},[]
    for i,(r,issuer,seed,prior,seq,depth,frame) in sorted(trials.items()):
        if depth>limit:
            continue
        check(r["m_sequence"] in (None,seq) and i not in parent and seed in parent and (prior in parent or prior in added)
              and parent[seed]["m_sequence"]==seq and (parent[prior] if prior in parent else added[prior])["m_sequence"]==seq,
              "Missing root or preceding confirmed update")
        pt=r["m_target"]
        check(0<=pt["x"]<=248*4096 and 0<=pt["y"]<=208*4096,"Outside target geometry")
        added[i]={**strip(r),"m_sequence":seq}
        proofs.append(dict(ordinal=i,issuer=issuer,seed=seed,previous_update=prior,depth=depth,source_enclosing_sha256=frame))
    rows=list(added.values())
    raw=encode_game_events(rows,p)
    native=delta_rows(rows,p)
    check(native_encode(native)==raw and [f.event for f in iter_game_events(raw)]==native and
          [strip(r) for r in p.decode_replay_game_events(raw)]==rows,"Different projected wire")
    ledger=json.dumps([[i,r["_gameloop"],104] for i,r in added.items()],separators=(",",":")).encode()
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        staged=Path(tmp)/"inputs"
        staged.mkdir()
        (staged/"game-inputs.private.bin").write_bytes(raw)
        (staged/"ordinals.private.json").write_bytes(ledger)
        (staged/"series-links.private.json").write_bytes(json.dumps(proofs,separators=(",",":")).encode())
        check(not a.output.exists(),"Use a fresh destination")
        staged.rename(a.output)
    return dict(build=98858,root=ROOT,source=SOURCE,geometry=geo,source_trials=len(trials),depth_limit=limit,
        additions=len(added),maximum_source_depth=max((d["depth"] for d in proofs),default=0),
        matched_seed_count=len({d["seed"] for d in proofs}),groups=[sorted(g) for g in (older,train,test,set(hist))],
        depth_measurements=results,wire_bytes=len(raw),wire_sha256=digest(raw),ledger_bytes=len(ledger),ledger_sha256=digest(ledger))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","parent","updates","cohort","gate","wells"):
        cli.add_argument(name,type=Path)
    cli.add_argument("references",nargs=31,type=Path)
    cli.add_argument("--history",type=Path,nargs=4,required=True)
    cli.add_argument("--output",type=Path,required=True)
    cli.add_argument("--report",type=Path,required=True)
    a=cli.parse_args()
    a.report.write_bytes((json.dumps(run(a),indent=2)+"\n").encode())
