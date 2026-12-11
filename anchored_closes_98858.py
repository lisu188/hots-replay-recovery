"""Reconstruct state-zero close frames from source-bound orders and preceding target updates."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from bounded_point_sequences_98858 import BREAKS, FAMILY, delta_rows, summarize
from encoders import encode_game_events
from literal_inputs_98785 import ROOT_KEY, check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode,iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames
from unit_update_refs_98858 import cohorts, HISTORICAL, issue_class


def predictors(items,old):
    """The last update's sequence is an independent observed anchor in the newer controls."""
    starts=[i for i,(_,r,_,_) in enumerate(items) if r["_eventid"] in BREAKS or r["_eventid"]==27]
    busy=Counter(r["_gameloop"] for _,r,_,_ in items)
    seen=Counter()
    for j,left in enumerate(starts):
        order_ix,order,_,_=items[left]
        if order["_eventid"]!=27:
            seen.clear()
            continue
        seq,tick=order["m_sequence"],order["_gameloop"]
        seen[seq]+=1
        if seen[seq]!=1:
            continue
        right=starts[j+1] if j+1<len(starts) else len(items)
        if right-left<3:
            continue
        segment=items[left+1:right]
        closure=next((k for k,(_,r,_,_) in enumerate(segment) if r["_eventid"]==103),None)
        if closure is None or not closure:
            continue
        terminal=closure==len(segment)-1
        part=segment[:closure+1]
        close_ix,close,prev,frame=part[-1]
        if close["_eventid"]!=103 or close["m_state"]!=0 or not all(r["_eventid"] in (104,105) for _,r,_,_ in part[:-1]):
            continue
        anchor_ix,anchor,aprev,abytes=part[-2]
        if anchor["m_sequence"]!=seq and not(old and anchor["m_sequence"] is None):
            continue
        first=part[0][1]
        anchor_tick,end=anchor["_gameloop"],close["_gameloop"]
        nxt=items[right][1] if right<len(items) else None
        next_matches=nxt and nxt["_eventid"]==27 and nxt["m_sequence"]==seq+1
        previous_closed=False
        if j:
            k=starts[j-1]
            prior=items[k][1]
            records=items[k+1:left]
            previous_closed=(prior["_eventid"]==27 and prior["m_sequence"]==seq-1 and records
                  and records[-1][1]["_eventid"]==103 and records[-1][1]["m_state"]==0
                  and records[-1][1]["_gameloop"]<tick and all(r["_eventid"] in (104,105) for _,r,_,_ in records[:-1]))
        first_pair=first["_gameloop"]==tick and busy[tick]==2
        single_close=end>anchor_tick and busy[end]==1
        paired_close=end==anchor_tick and busy[end]==2
        prefix=issue_class(order)+("/unit/" if anchor["_eventid"]==105 else "/point/")
        labels=[prefix+"first_close_after_updates"]
        if first_pair:
            labels.append(prefix+"first_close_after_initial_pair")
        if single_close:
            labels.append(prefix+"first_close_solitary")
        if paired_close:
            labels.append(prefix+"first_close_paired")
        if first_pair and (single_close or paired_close):
            labels.append(prefix+"first_close_isolated_ends")
        if len(part)==2 and (single_close or paired_close):
            labels.append(prefix+"first_close_single_update")
        if terminal:
            labels.append(prefix+"contiguous")
        if next_matches and terminal:
            labels.append(prefix+"next_consecutive")
            if first_pair:
                labels.append(prefix+"next_and_first_pair")
            if single_close:
                labels.append(prefix+"next_and_solitary_close")
            if paired_close:
                labels.append(prefix+"next_and_closing_pair")
            if first_pair and (single_close or paired_close):
                labels.append(prefix+"next_and_isolated_ends")
            if len(part)==2 and (single_close or paired_close):
                labels.append(prefix+"next_single_update_isolated_close")
        if previous_closed and terminal:
            labels.append(prefix+"previous_closed")
            if next_matches:
                labels.append(prefix+"closed_previous_and_next")
        yield (close_ix,close,prev,frame),(order_ix,order),(anchor_ix,anchor,aprev,abytes),seq,labels


def scan(case):
    path,h,build=case
    old=build==41810
    p=load_protocol(41810) if old else target_protocol()
    check(digest(path.read_bytes())==h,"Wrong replay")
    with closing(MPQArchive(path)) as arc:
        head=p.decode_replay_header(arc.header["user_data_header"]["content"])
        version=head["m_version"]
        check((version["m_build"],version["m_baseBuild"],head["m_dataBuildNum"])==(build,)*3,"Wrong build")
        if not old:
            check(head["m_ngdpRootKey"]["m_data"].hex()=={98785:ROOT_KEY,98858:ROOT}[build],"Wrong root")
        raw=read_member(arc,"replay.game.events")
    commands=defaultdict(list)
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        if r["_eventid"] in FAMILY|BREAKS:
            commands[r["_userid"]["m_userId"]].append((i,r,prev,frame))
    stats=defaultdict(Counter)
    proposals={}
    examples={}
    native_frames=[]
    original_bytes=bytearray()

    def validate_batch():
        if native_frames:
            check(native_encode(native_frames)==original_bytes,"Independent native frames differ")
            native_frames.clear()
            original_bytes.clear()

    for items in commands.values():
        for (i,close,prev,wire),(issuer,order),(anchor,update,uprev,upwire),seq,labels in predictors(items,old):
            for r,origin,frame in ((close,prev,wire),(update,uprev,upwire)):
                check(encode_game_events([{**r,"_gameloop":r["_gameloop"]-origin}],p)==frame,"Source frame differs")
                if not old:
                    native_frames.append(native_row(r,origin,p))
                    original_bytes.extend(frame)
                    if len(native_frames)==512:
                        validate_batch()
            recorded=close["m_sequence"]
            status="absent" if recorded is None else "match" if recorded==seq else "different"
            for label in labels:
                stats[label][status]+=1
                if status=="different" and label not in examples:
                    check((native_encode([native_row({**close,"m_sequence":seq},prev,p)])
                           if not old else encode_game_events([{**close,"m_sequence":seq,
                           "_gameloop":close["_gameloop"]-prev}],p))!=wire,"Incorrect reference re-encoded as the native frame")
                    examples[label]=dict(replay_sha256=h,issuer=issuer,anchor=anchor,ordinal=i,
                        loop=close["_gameloop"],proposed=seq,recorded=recorded,frame_sha256=digest(wire))
            if old:
                check(i not in proposals,"Duplicate close")
                proposals[i]=(close,issuer,anchor,seq,labels,issue_class(order),update["_eventid"],digest(wire))
    validate_batch()
    return dict(sha256=h,build=build,scores=dict(stats),counterexamples=examples),proposals


def measure(case):
    return scan(case)[0]


def read_parent(parent,bytes_pin,ledger_pin,p):
    raw=pinned(parent/"game-inputs.private.bin",*bytes_pin)
    ledger=json.loads(pinned(parent/"ordinals.private.json",*ledger_pin))
    rows={i:strip(r) for (i,t,k),r in zip(ledger,p.decode_replay_game_events(raw),strict=True)
          if (t,k)==(r["_gameloop"],r["_eventid"])}
    check(len(rows)==len(ledger),"Parent ordinal/wire mismatch")
    return rows


def project(a):
    older,train,test=cohorts(a.cohort)
    refs={digest(path.read_bytes()):path for path in a.references}
    hist={digest(path.read_bytes()):path for path in a.history}
    check(set(refs)==older|train|test and set(hist)==set(HISTORICAL),"Wrong cohorts")
    cases=[(path,h,98785 if h in older else 98858) for h,path in refs.items()]
    cases += [(path,h,41810) for h,path in hist.items()]
    with ProcessPoolExecutor(max_workers=3) as pool:
        reports=sorted(pool.map(measure,cases),key=lambda d:d["sha256"])
    origin,proposals=scan((a.source,SOURCE,41810))
    reference_groups=[[r for r in reports if r["sha256"] in g] for g in (older,train,test)]
    decisions={}
    for label in sorted(origin["scores"]):
        groups=[summarize(g,label) for g in reference_groups]
        old=summarize([origin,*[r for r in reports if r["build"]==41810]],label)
        good=not old["differences"] and all(g["witnesses"]>=2 and not g["differences"] and not g["absent"] for g in groups)
        examples=[next((r["counterexamples"][label] for r in grp if label in r["counterexamples"]),None)
                  for grp in reference_groups]
        decisions[label]=dict(accepted=good,older_controls=old,modern=groups,counterexamples=examples)
    allowed={k for k,v in decisions.items() if v["accepted"]}
    p=target_protocol()
    previous=read_parent(a.baseline,(193580,"ad45d47b9a974a11621ba894ff0f3195414f574df4c6be1caa0e21899bde67fc"),
                         (351228,"fba5907d308d00a5e8347c18d162a1247711f5c781ddaf0c2f24d2f459a987fb"),p)
    ext=read_parent(a.unit_updates,(696,"6c0164cac7601f2e894d5695c32b4e95d2121a786044e171e95d3ef18a0a173a"),
                    (467,"5d7ffe94f9dbce53b5afc11f565e28cb8aa7c37998a2312f47da54feaf3ca8bd"),p)
    check(not previous.keys()&ext.keys(),"Duplicate parents")
    parent={**previous,**ext}
    new,links={},[]
    skipped=Counter()
    for i,(r,issuer,anchor,seq,labels,shape,anchor_kind,frame_sha) in sorted(proposals.items()):
        qualified=sorted(allowed.intersection(labels))
        if not qualified:
            skipped["no_accepted_native_pattern"]+=1
            continue
        if issuer not in parent or anchor not in parent:
            reason="missing_verified_anchor" if issuer in parent else "missing_verified_issuer"
            skipped[reason]+=1
            continue
        cmd,update=parent[issuer],parent[anchor]
        check(issuer<anchor<i and cmd["_eventid"]==27 and update["_eventid"]==anchor_kind
              and issue_class(cmd)==shape and cmd["_userid"]==update["_userid"]==r["_userid"],"Wrong parents")
        if cmd["m_sequence"]!=seq or update["m_sequence"]!=seq:
            skipped["verified_anchor_sequence_differs"]+=1
            continue
        check(r["m_sequence"] in (seq,None),"Historical close contradicts prediction")
        projected={**strip(r),"m_sequence":seq}
        if i in parent:
            check(projected==parent[i],"Earlier close differs")
            skipped["exact_existing"]+=1
            continue
        new[i]=projected
        links.append(dict(ordinal=i,issuer=issuer,anchor=anchor,issuer_type=shape,anchor_kind=anchor_kind,
                          rules=qualified,source_enclosing_sha256=frame_sha))
    rows=list(new.values())
    raw=encode_game_events(rows,p)
    native=delta_rows(rows,p)
    check(native_encode(native)==raw and [f.event for f in iter_game_events(raw)]==native and
          [strip(r) for r in p.decode_replay_game_events(raw)]==rows,"Close stream differs")
    index=json.dumps([[i,r["_gameloop"],103] for i,r in new.items()],separators=(",",":")).encode()
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        stage=Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(raw)
        (stage/"ordinals.private.json").write_bytes(index)
        (stage/"issuer-links.private.json").write_bytes(json.dumps(links,separators=(",",":")).encode())
        check(not a.output.exists(),"Use a fresh destination")
        stage.rename(a.output)
    return dict(build=98858,source=SOURCE,root=ROOT,parents=[len(previous),len(ext)],rules=decisions,
        control_groups=[sorted(g) for g in (older,train,test,set(hist))],source_proposals=len(proposals),
        withheld=skipped,added=len(rows),added_by_shape=Counter(x["issuer_type"] for x in links),
        added_by_anchor=Counter(x["anchor_kind"] for x in links),wire_bytes=len(raw),wire_sha256=digest(raw),
        ordinal_bytes=len(index),ordinal_sha256=digest(index),verified_target_sync_records=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ("source","cohort","baseline","unit_updates"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("references",nargs=31,type=Path)
    cli.add_argument("--history",type=Path,nargs=4,required=True)
    cli.add_argument("--output",type=Path,required=True)
    cli.add_argument("--report",type=Path,required=True)
    a=cli.parse_args()
    a.report.write_bytes((json.dumps(project(a),indent=2)+"\n").encode())
