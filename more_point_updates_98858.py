"""Rebuild old point updates using already verified adjacent command references."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import BREAKS,FAMILY,delta_rows,summarize
from encoders import encode_game_events
from implicit_point_issues import LEGACY_FLAGS
from literal_inputs_98785 import ROOT_KEY,check,digest,native_row,pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode,iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98858 import verify_map
from point_sessions_98785 import strip
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames
from unit_update_refs_98858 import HISTORICAL,cohorts,issue_class


def windows(commands,old):
    dividers=[j for j,(_,r,_,_) in enumerate(commands) if r["_eventid"] in BREAKS or r["_eventid"]==27]
    busy=Counter(r["_gameloop"] for _,r,_,_ in commands)
    seen=Counter()
    for left,right in zip(dividers,dividers[1:]+[len(commands)]):
        issuer,cmd,_,_=commands[left]
        if cmd["_eventid"]!=27:
            seen.clear()
            continue
        seq=cmd["m_sequence"]
        seen[seq]+=1
        if seen[seq]!=1:
            continue
        shape=issue_class(cmd)
        if cmd["m_abil"] is None:
            flag=LEGACY_FLAGS.get(cmd["m_cmdFlags"]) if old else cmd["m_cmdFlags"]
            if flag not in LEGACY_FLAGS.values():
                continue
            shape+=f"_{flag:x}"
        next_cmd=commands[right][1] if right<len(commands) else None
        consecutive=bool(next_cmd and next_cmd["_eventid"]==27 and next_cmd["m_sequence"]==seq+1)
        run=commands[left+1:right]
        if not run:
            continue
        point_count=next((k for k,(_,r,_,_) in enumerate(run) if r["_eventid"]!=104),len(run))
        end=run[point_count] if point_count<len(run) else None
        close=end if end and end[1]["_eventid"]==103 and end[1]["m_state"]==0 else None
        if close and (close[1]["m_sequence"] not in (None,seq) or (not old and close[1]["m_sequence"]!=seq)):
            close=None
        first_pair=(run[0][1]["_gameloop"]==cmd["_gameloop"] and busy[cmd["_gameloop"]]==2)
        for n in range(point_count):
            i,r,prev,frame=run[n]
            opts={}
            def propose(label,*anchors):
                if all(a and (a[1]["m_sequence"]==seq or (old and a[1]["m_sequence"] is None)) for a in anchors):
                    ids=tuple(a[0] for a in anchors)
                    opts[shape+"/"+label]=ids
                    if consecutive:
                        opts[shape+"/"+label+"_next_issue"]=ids
                    if busy[r["_gameloop"]]==1:
                        opts[shape+"/"+label+"_solitary"]=ids
            before=run[n-1] if n else None
            after=run[n+1] if n+1<point_count else None
            if before:
                propose("past_update",before)
            if after:
                propose("next_update",after)
            if before and after:
                propose("between_updates",before,after)
            if close:
                propose("verified_close",close)
                if n==point_count-1:
                    propose("immediate_close",close)
                if before:
                    propose("past_update_and_close",before,close)
            if n and first_pair:
                propose("initial_pair",run[0])
                if close:
                    propose("initial_pair_and_close",run[0],close)
            if opts:
                yield i,r,prev,frame,issuer,cmd,seq,opts


def scan(case):
    path,h,build=case
    old=build==41810
    p=load_protocol(41810) if old else target_protocol()
    check(digest(path.read_bytes())==h,"Wrong replay")
    with closing(MPQArchive(path)) as arc:
        hdr=p.decode_replay_header(arc.header["user_data_header"]["content"])
        version=hdr["m_version"]
        check((version["m_build"],version["m_baseBuild"],hdr["m_dataBuildNum"])==(build,)*3,"Wrong build")
        if not old:
            check(hdr["m_ngdpRootKey"]["m_data"].hex()=={98785:ROOT_KEY,98858:ROOT}[build],"Wrong root")
        raw=read_member(arc,"replay.game.events")
    users=defaultdict(list)
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        if r["_eventid"] in BREAKS|FAMILY:
            users[r["_userid"]["m_userId"]].append((i,r,prev,frame))
    scores=defaultdict(Counter)
    bad={}
    original={}
    checked=[]
    physical=bytearray()
    for records in users.values():
        for i,r,prev,frame,issuer,cmd,seq,opts in windows(records,old):
            actual=r["m_sequence"]
            status="absent" if actual is None else "match" if seq==actual else "different"
            for label,anchors in opts.items():
                scores[label][status]+=1
                if status=="different" and label not in bad:
                    bad[label]=dict(replay=h,ordinal=i,loop=r["_gameloop"],proposed=seq,recorded=actual,
                                    issuer=issuer,anchors=anchors,physical_sha256=digest(frame))
            check(encode_game_events([{**r,"_gameloop":r["_gameloop"]-prev}],p)==frame,"Source frame differs")
            if old:
                original[i]=(r,issuer,seq,opts,digest(frame),issue_class(cmd))
            else:
                checked.append(native_row(r,prev,p))
                physical.extend(frame)
                if len(checked)==512:
                    check(native_encode(checked)==physical,"Physical anchor-window frame differs")
                    checked.clear()
                    physical.clear()
    if checked:
        check(native_encode(checked)==physical,"Final physical anchor-window frames differ")
    return dict(sha256=h,build=build,scores=scores,counterexamples=bad),original


def measure(case):
    return scan(case)[0]


def inventory(source,parent,gre):
    p=load_protocol(41810)
    with closing(MPQArchive(source)) as arc:
        raw=read_member(arc,"replay.game.events")
    shapes=Counter()
    target_updates=Counter()
    links=defaultdict(list)
    last={}
    post=[]
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        k=r["_eventid"]
        uid=r["_userid"]["m_userId"]
        if k in BREAKS:
            last.pop(uid,None)
        if k==27:
            shapes[issue_class(r)+("/emitted" if i in parent else "/missing")]+=1
            last[uid]=i
            links[uid,r["m_sequence"]].append(i)
        if k==104 and i not in parent and last.get(uid) in gre:
            target_updates["following_recovered_greymane_order"]+=1
            target_updates["absent" if r["m_sequence"] is None else "explicit"]+=1
            post.append((i,uid,r["m_sequence"],last[uid]))
    for i,u,s,issuer in post:
        target_updates["any_earlier_same_user_order"]+=any(ix<i for ix in links[u,s])
        target_updates["equal_to_nearest_greymane_order"]+=issuer in links[u,s]
    return dict(source_issues_by_kind=shapes,greymane_following_104=target_updates)


def project(a):
    map_geometry=verify_map(a.gate,a.wells)
    p=target_protocol()
    parent=read_parent(a.parent,(201571,"1084ffda12a0fbaa08b80eaa1ddbed4a4da8a31ae87219c00f437f26261524a6"),
        (357885,"e58cc6f0a75ba8867371b6e5b7f9993106b82284546a234b03712b841f6fab82"),p)
    gre={i for i,t,k in json.loads(pinned(a.greymane,5252,"c7c46482b3788ff6a294df6b55b729ba74805e3478fe3762e837c1a86e8fde8f"))}
    check(len(parent)==21746 and len(gre)==321 and gre<=parent.keys(),"Wrong parent")
    older,train,test=cohorts(a.cohort)
    hist={digest(path.read_bytes()):path for path in a.history}
    refs={digest(path.read_bytes()):path for path in a.references}
    check(set(hist)==set(HISTORICAL) and set(refs)==older|train|test,"Wrong references")
    origin,proposals=scan((a.source,SOURCE,41810))
    cases=[(path,h,41810) for h,path in hist.items()]
    cases.extend((path,h,98785 if h in older else 98858) for h,path in refs.items())
    with ProcessPoolExecutor(max_workers=3) as pool:
        reports=sorted(pool.map(measure,cases),key=lambda d:d["sha256"])
    grps=[[r for r in reports if r["sha256"] in g] for g in (older,train,test)]
    decisions={}
    for label in sorted(origin["scores"]):
        measures=[summarize(g,label) for g in grps]
        history=summarize([origin,*[r for r in reports if r["build"]==41810]],label)
        accepted=not history["differences"] and all(g["witnesses"]>=2 and not g["differences"] and not g["absent"] for g in measures)
        examples=[next((r["counterexamples"][label] for r in g if label in r["counterexamples"]),None) for g in grps]
        decisions[label]=dict(accepted=accepted,historical=history,modern=measures,counterexamples=examples)
    allowed={k for k,s in decisions.items() if s["accepted"]}
    new={}
    proofs=[]
    skip=Counter()
    for i,(r,issuer,seq,opts,frame,shape) in sorted(proposals.items()):
        possible=allowed.intersection(opts)
        if not possible:
            skip["contradicted_or_unwitnessed_rule"]+=1
            continue
        if issuer not in parent:
            skip["issuer_not_projected"]+=1
            continue
        cmd=parent[issuer]
        check(cmd["_eventid"]==27 and cmd["m_sequence"]==seq and cmd["_userid"]==r["_userid"] and
              issue_class(cmd)==shape,"Wrong source issuer")
        agree={k:opts[k] for k in sorted(possible) if all(ix in parent and parent[ix]["_eventid"] in (103,104)
               and parent[ix]["m_sequence"]==seq and parent[ix]["_userid"]==r["_userid"] for ix in opts[k])}
        if not agree:
            skip["missing_verified_anchors"]+=1
            continue
        pt=r["m_target"]
        check(r["m_sequence"] in (None,seq) and 0<=pt["x"]<=248*4096 and 0<=pt["y"]<=208*4096,"Source key or map bounds differ")
        row={**strip(r),"m_sequence":seq}
        if i in parent:
            check(parent[i]==row,"Parent differs")
            skip["exact_overlap"]+=1
            continue
        new[i]=row
        proofs.append(dict(ordinal=i,issuer=issuer,issuer_type=shape,anchors=agree,source_enclosing_sha256=frame))
    rows=list(new.values())
    raw=encode_game_events(rows,p)
    native=delta_rows(rows,p)
    check(native_encode(native)==raw and [f.event for f in iter_game_events(raw)]==native and
          [strip(r) for r in p.decode_replay_game_events(raw)]==rows,"Independent output differs")
    ledger=json.dumps([[i,r["_gameloop"],104] for i,r in new.items()],separators=(",",":")).encode()
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        stage=Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(raw)
        (stage/"ordinals.private.json").write_bytes(ledger)
        (stage/"issuer-links.private.json").write_bytes(json.dumps(proofs,separators=(",",":")).encode())
        check(not a.output.exists(),"Use a fresh destination")
        stage.rename(a.output)
    return dict(source=SOURCE,build=98858,root=ROOT,parents=len(parent),map_geometry=map_geometry,inventory=inventory(a.source,parent,gre),
        groups=[sorted(g) for g in (older,train,test,set(hist))],decisions=decisions,source_proposals=len(proposals),
        skipped=skip,additions=len(new),by_issuer_type=Counter(x["issuer_type"] for x in proofs),greymane_additions=sum(
        x["issuer"] in gre for x in proofs),wire_bytes=len(raw),wire_sha256=digest(raw),ledger_bytes=len(ledger),ledger_sha256=digest(ledger))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ("source","parent","greymane","cohort","gate","wells"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("references",nargs=31,type=Path)
    cli.add_argument("--history",type=Path,nargs=4,required=True)
    cli.add_argument("--output",type=Path,required=True)
    cli.add_argument("--report",type=Path,required=True)
    args=cli.parse_args()
    args.report.write_bytes((json.dumps(project(args),indent=2)+"\n").encode())
