"""Recheck published point ordinals against actual Phoenix endpoint cells and audit other transformation hypotheses."""

import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from encoders import encode_game_events
from initial_talent_tracker import history
from literal_inputs_98785 import CURRENT, ROOT_KEY, check
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol


def original(path,output,parent):
    check(sha256(path.read_bytes()).hexdigest()==SOURCE,"Unexpected source")
    p=load_protocol(41810)
    with closing(MPQArchive(path)) as arc:
        tr=list(p.decode_replay_tracker_events(arc.read_file("replay.tracker.events")))
        raw=arc.read_file("replay.game.events")
    setup,heroes,_=history(tr)
    living={};paths=[]
    for r in tr:
        key=r.get("m_unitTagIndex"),r.get("m_unitTagRecycle")
        if r.get("m_unitTypeName")==b"KaelthasPhoenix":
            living[key]=r
        elif r["_eventid"]==2 and key in living:
            born=living.pop(key);owner=born["m_controlPlayerId"]
            user,=[u for u,(_,pl,*_) in setup.items() if pl==owner]
            check(heroes[owner][1]=="HeroKaelthas" and r["m_killerPlayerId"]==owner,"Phoenix owner differs")
            paths.append((user,born["_gameloop"],r["m_x"],r["m_y"]))
    expected=[];ledger=[];matched=set();unwitnessed=0
    for i,r in enumerate(p.decode_replay_game_events(raw)):
        if r["_eventid"]!=27 or (r["m_abil"] or {}).get("m_abilLink")!=573:continue
        a=r["m_data"]["TargetPoint"]
        keys=[j for j,(u,b,x,y) in enumerate(paths) if r["_userid"]["m_userId"]==u and 0<b-r["_gameloop"]<=8 and
              (x,y)==(a["x"]//4096,a["y"]//4096)]
        if not keys:
            unwitnessed+=1
            continue
        check(len(keys)==1 and keys[0] not in matched and r["m_cmdFlags"]==2097408,"Ambiguous source command")
        matched.add(keys[0])
        target={k:v for k,v in r.items() if k!="_bits"}
        target.update(m_abil={**r["m_abil"],"m_abilLink":388},m_cmdFlags=1048832,m_vector=None)
        expected.append(target);ledger.append([i,r["_gameloop"],27])
    target=target_protocol()
    emitted=(output/"game-inputs.private.bin").read_bytes()
    index=(output/"ordinals.private.json").read_bytes()
    parent_data=(parent/"ordinals.private.json").read_bytes()
    reserved={v[0] for v in json.loads(parent_data)}
    decoded=list(target.decode_replay_game_events(emitted))
    check(len(matched)==len(paths)==8 and unwitnessed==1 and not living and not set(z[0] for z in ledger)&reserved and
          len(reserved)==21052 and json.loads(index)==ledger and sum(r["_bits"] for r in decoded)==len(emitted)*8 and
          [{k:v for k,v in r.items() if k!="_bits"} for r in decoded]==expected and encode_game_events(expected,target)==emitted,
          "Different source ordinals, retained fields, destination bytes or parent")
    return dict(matched_full_lifetimes=8,withheld_without_lifetime=unwitnessed,parent_rows=len(reserved),overlap=0,
                parent_ledger_sha256=sha256(parent_data).hexdigest(),game_sha256=sha256(emitted).hexdigest(),
                ledger_sha256=sha256(index).hexdigest())


def control(f):
    h=sha256(f.read_bytes()).hexdigest()
    check(f.name.split(".")[0]==h,"Reference identity differs")
    p=target_protocol()
    with closing(MPQArchive(f)) as a:
        head=p.decode_replay_header(a.header["user_data_header"]["content"]);v=head["m_version"]
        check((v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"])==(CURRENT,)*3 and
              head["m_ngdpRootKey"]["m_data"].hex()==ROOT_KEY,"Unexpected control build/root")
        tr=list(p.decode_replay_tracker_events(a.read_file("replay.tracker.events")))
    tags=set();roster=Counter();changes=bugs=phoenix=0
    for r in tr:
        key=r.get("m_unitTagIndex"),r.get("m_unitTagRecycle")
        if r["_eventid"]==1:
            name=r["m_unitTypeName"]
            if r["_gameloop"]<=82:
                if name in (b"HeroGreymane",b"HeroAnubarak",b"HeroKaelthas"):roster[name.decode()]+=1
                if name==b"HeroGreymane":tags.add(key)
            if name==b"KaelthasPhoenix":phoenix+=1
            if name.startswith(b"AnubarakCarrionSwarm"):bugs+=1
        elif r["_eventid"]==4 and key in tags:changes+=1
    return dict(sha256=h,heroes=dict(roster),greymane_type_changes=changes,swarm_bug_births=bugs,phoenix_births=phoenix)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ("source","output","parent"):cli.add_argument(n,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    args=cli.parse_args()
    refs=sorted((control(f) for f in args.controls),key=lambda r:r["sha256"])
    check(len({r["sha256"] for r in refs})==len(refs),"Repeated native reference")
    print(json.dumps(dict(output=original(args.source,args.output,args.parent),controls=refs),indent=2))
