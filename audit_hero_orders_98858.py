"""Rebuild both 98858 streams independently from original physical frames and audit overlap."""

import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from encoders import encode_game_events
from literal_inputs_98785 import check, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol

SONYA=b"HeroBarbarian"
BRIGHT=b"HeroFaerieDragon"
SPECS={
    (SONYA,148):("TargetPoint",2097408,258,1048832),
    (SONYA,182):("None",1048832,259,524544),
    (SONYA,183):("None",1048832,260,524544),
    (BRIGHT,128):("TargetPoint",256,271,256),
}


def audit(source,sonya,brightwing,parent):
    p=load_protocol(41810)
    pinned(source,635140,SOURCE)
    with closing(MPQArchive(source)) as arc:
        raw=read_member(arc,"replay.game.events")
        tracker=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    owners={r["m_controlPlayerId"]:r["m_unitTypeName"] for r in tracker if r["_eventid"]==1 and
            r["_gameloop"]<100 and r["m_unitTypeName"] in (SONYA,BRIGHT)}
    users={}
    for r in tracker:
        if r["_eventid"]==9 and r["m_playerId"] in owners:
            s=slots[r["m_slotId"]]; name=owners[r["m_playerId"]]
            check(s["m_userId"]==r["m_userId"] and s["m_hero"]==name[4:] and (s["m_control"],s["m_observe"])==(2,0),
                  "Different human hero owner")
            users[s["m_userId"]]=name
    check(len(users)==2 and set(users.values())=={SONYA,BRIGHT},"Ambiguous source owner")
    expected={SONYA:[],BRIGHT:[]}; ledger={SONYA:[],BRIGHT:[]}; seen=Counter()
    offset=previous=0
    for i,r in enumerate(p.decode_replay_game_events(raw)):
        n,rest=divmod(r["_bits"],8)
        check(n>0 and not rest,"Invalid frame size")
        tick=r["_gameloop"]
        if r["_eventid"]==27 and r["m_abil"] is not None:
            ab=r["m_abil"]; hero=users.get(r["_userid"]["m_userId"]); key=hero,ab["m_abilLink"]
            if key in SPECS:
                shape,flags,link,to_flags=SPECS[key]; seen[ab["m_abilLink"]]+=1
                check(list(r["m_data"])==[shape] and r["m_cmdFlags"]==flags and
                      ab["m_abilCmdIndex"]==0 and ab["m_abilCmdData"] is None and r["m_sequence"] is not None
                      and r["m_unitGroup"] is None and r["m_otherUnit"] is None, "Original issue tuple differs")
                check(encode_game_events([{**r,"_gameloop":tick-previous}],p)==raw[offset:offset+n],"Original frame differs")
                rebuilt={k:v for k,v in r.items() if k!="_bits"}
                rebuilt.update(m_abil={**ab,"m_abilLink":link},m_cmdFlags=to_flags,m_vector=None)
                expected[hero].append(rebuilt);ledger[hero].append([i,tick,27])
        previous,offset=tick,offset+n
    check(offset==len(raw) and seen=={148:58,182:8,183:51,128:56},"Original coverage differs")
    target=target_protocol(); total=set(); outputs={}
    for hero,folder in ((SONYA,sonya),(BRIGHT,brightwing)):
        idx=json.dumps(ledger[hero],separators=(",",":")).encode()
        wire=(folder/"game-inputs.private.bin").read_bytes()
        check((folder/"ordinals.private.json").read_bytes()==idx and encode_game_events(expected[hero],target)==wire
              and [{k:v for k,v in r.items() if k!="_bits"} for r in target.decode_replay_game_events(wire)]==
              expected[hero],"Different target time, user, sequence, target, flags or stream")
        ords={i for i,_,_ in ledger[hero]}
        check(not total&ords,"Overlapping branches");total|=ords
        outputs[hero.decode()]=dict(rows=len(ords),game_sha256=sha256(wire).hexdigest(),
                                    ledger_sha256=sha256(idx).hexdigest())
    base=parent.read_bytes()
    previous={v[0] for v in json.loads(base)}
    check(len(previous)==20545 and not previous&total,"Parent differs or contains a supplied ordinal")
    return dict(source_issues_by_link=dict(sorted(seen.items())),branches=outputs,unique_additional_rows=len(total),
                parent_rows=len(previous),parent_ledger_sha256=sha256(base).hexdigest(),overlap=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","sonya","brightwing","parent"):cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),indent=2))
