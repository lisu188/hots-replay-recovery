"""Project independently anchored state-zero close frames into a separate 98858 TEN input stream."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import BREAKS,FAMILY,delta_rows,summarize
from repeated_unit_controls_98858 import BLIND
from command_chain_controls_98858 import HISTORICAL,RECENT,cohorts,scan
from encoders import encode_game_events
from literal_inputs_98785 import check,digest,pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode,iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames

GAME=(208470,"6111d39987a70e84004b4721cc84636260b9551286fc678783a2c5d09d2c5d6c")
INDEX=(363784,"dc55f8c180d9f71541e34771bb5030a541c6458f2249fe5b52f03c0398a0e4ad")


def hero_scan(source,parents):
    p=load_protocol(41810)
    with closing(MPQArchive(source)) as arc: raw=read_member(arc,"replay.game.events")
    by_user=defaultdict(list)
    all_orders=defaultdict(list)
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        u=r["_userid"]["m_userId"];k=r["_eventid"]
        if k in BREAKS|FAMILY:by_user[u].append((i,r,prev,frame))
        if k==27:all_orders[u,r["m_sequence"]].append(i)
    results=defaultdict(Counter)
    focus={"kael_bomb_fixed","kael_bomb_recorded","kael_orders","greymane"}
    for user,rows in by_user.items():
        name=None
        for j,(i,r,prev,frame) in enumerate(rows):
            k=r["_eventid"]
            if k in BREAKS:name=None
            if k==27:
                name=parents.get(i)
                if name in focus:results[name]["orders"]+=1
                continue
            if name not in focus or k not in (104,105):continue
            summary=results[name]
            summary["point" if k==104 else "unit"]+=1
            seq=r["m_sequence"]
            close=rows[j+1] if j+1<len(rows) else None
            if close:
                _,m,prior,mframe=close
                if m["_eventid"]==103 and m["m_state"]==1 and m["_gameloop"]==r["_gameloop"] and seq is not None and m["m_sequence"]==seq:
                    summary["same_loop_state_one_with_same_key"]+=1
                    for event,t,wire in ((r,prev,frame),(m,prior,mframe)):
                        check(encode_game_events([dict(event,_gameloop=event["_gameloop"]-t)],p)==wire,"Wrong historical pair")
            summary["same_key_on_an_earlier_order"]+=any(ix<i for ix in all_orders[user,seq])
            summary["same_key_on_a_later_order"]+=any(ix>i for ix in all_orders[user,seq])
    return dict(results)


def produce(source,baseline,cohort,scores,blind,families,output):
    p=target_protocol()
    parent=read_parent(baseline,GAME,INDEX,p)
    origin,proposals=scan((source,SOURCE,41810),retain=True)
    records=json.loads(pinned(scores,258370,"40a40a235031cbfe94f05847d277a269d8325b3eb4a0970f18d61dc4dd58af74"))
    records+=json.loads(pinned(blind,34310,"aef37e8d01f5c98af8009ec073ec802b448aef4c133f67150987c1fd6f8c72bf"))
    grouped={r["sha256"]:r for r in records}
    groups=[*cohorts(cohort),RECENT,BLIND]
    check(set(grouped)==set.union(*groups,set(HISTORICAL)) and len(records)==len(grouped),"Control list differs")
    refs=[[grouped[k] for k in sorted(group)] for group in groups]
    older=[origin]+[grouped[k] for k in HISTORICAL]
    names={}
    for i,t,k in json.loads(pinned(baseline/"ordinals.private.json",*INDEX)):
        if k==27:names[i]=None
    expected=[("greymane","c7c46482b3788ff6a294df6b55b729ba74805e3478fe3762e837c1a86e8fde8f"),
              ("kael_orders","d7347db1f3a1d2fba2b7f4159ee52c2465020b167b79dc36ee9954d2deb46f15"),
              ("kael_bomb_fixed","de696112330bd4ad534de210e85706fd95466aafcadedb3c7b172a7d43f55725"),
              ("kael_bomb_recorded","f3a7d467f1ed5f6b0f7144671a0a57c9be1ef91778c52fadf4c8424cf15da53c")]
    for path,(name,h) in zip(families,expected,strict=True):
        data=path.read_bytes()
        check(digest(data)==h,"Wrong hero-issue ledger")
        for i,t,k in json.loads(data):
            check(i in names and k==27 and names[i] is None,"Unexpected overlapping hero orders")
            names[i]=name
    hero=hero_scan(source,names)
    admitted={};proofs=[];rules={};shortlist=defaultdict(list)
    for i,cases in proposals.items():
        for label,issuer,anchors,seq,close,frame in cases:
            if i in parent or issuer not in parent or any(a not in parent for a in anchors):continue
            cmd=parent[issuer]
            check(cmd["_eventid"]==27 and cmd["_userid"]==close["_userid"] and issuer<min(anchors)<=max(anchors)<i,"Invalid issuer")
            if cmd["m_sequence"]!=seq or any(parent[a]["m_sequence"]!=seq or parent[a]["_userid"]!=cmd["_userid"] or
                    parent[a]["_eventid"] not in (104,105) for a in anchors):continue
            shortlist[label].append((i,issuer,anchors,seq,close,frame))
    for label,items in sorted(shortlist.items()):
        evidence=[summarize(group,label) for group in refs];hist=summarize(older,label)
        qualified=not hist["differences"] and all(g["witnesses"]>=2 and not g["differences"] and not g["absent"] for g in evidence)
        examples=[next((r["counterexamples"][label] for r in group if label in r["counterexamples"]),None) for group in refs]
        rules[label]=dict(accepted=qualified,candidates=len(items),native=evidence,historical=hist,counterexamples=examples)
        if not qualified:continue
        for i,issuer,anchors,seq,close,frame in items:
            check(close["m_sequence"] in (None,seq) and close["m_state"]==0 and close["_eventid"]==103,"Historical contradiction")
            row=dict(strip(close),m_sequence=seq)
            check(admitted.setdefault(i,row)==row,"Conflicting predictions")
            proofs.append(dict(ordinal=i,issuer=issuer,anchors=anchors,rule=label,source_sha256=frame))
    order=sorted(admitted)
    rows=[admitted[i] for i in order]
    wire=encode_game_events(rows,p)
    native=delta_rows(rows,p)
    check(native_encode(native)==wire and [f.event for f in iter_game_events(wire)]==native and
           [strip(r) for r in p.decode_replay_game_events(wire)]==rows,"Target encoders or decoders disagree")
    index=json.dumps([[i,r["_gameloop"],103] for i,r in zip(order,rows)],separators=(",",":")).encode()
    check(order and not output.exists(),"No fully justified additions or output exists")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"inputs";stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(index)
        (stage/"source-anchors.private.json").write_bytes(json.dumps(proofs,separators=(",",":")).encode())
        stage.rename(output)
    return dict(build=98858,root=ROOT,source_sha256=SOURCE,parent=len(parent),additions=len(order),hero_windows=hero,
                rule_groups=[sorted(g) for g in groups],historical_references=sorted(HISTORICAL),rules=rules,
                wire_bytes=len(wire),wire_sha256=digest(wire),ledger_bytes=len(index),ledger_sha256=digest(index),sync_added=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","baseline","cohort","scores","blind","output","receipt"):cli.add_argument(name,type=Path)
    cli.add_argument("families",type=Path,nargs=4)
    a=vars(cli.parse_args());file=a.pop("receipt")
    report=produce(**a)
    with file.open("xb") as out:out.write((json.dumps(report,indent=2)+"\n").encode())
    print({k:v for k,v in report.items() if k not in ("rules","rule_groups","historical_references")})
