"""Reproduce the four detached Slam frames against the original and the Spear parent."""

import argparse
from contextlib import closing
import json
from pathlib import Path

from encoders import encode_game_events
from literal_inputs_98785 import check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames


EXPECTED={
    59199:(10274,48,1,569,324,1639),97678:(18168,175,1,739,468,2860),
    97706:(18171,175,1,739,468,2862),99520:(18372,8,1,569,324,2944),
}


def verify(source, parent, child):
    p=load_protocol(41810);t=target_protocol()
    pinned(source,635140,SOURCE)
    par=pinned(parent/"ordinals.private.json",350079,"a47ebe316966f4e46212284ccad91b18d8d68b88aec17d5b4c0419cf4da8396f")
    pinned(parent/"game-inputs.private.bin",191583,"b570f2c8ae512d3eab28904b2cab86f950291a86fbbb2e2923bcb48d9b376e58")
    check(len(json.loads(par))==21295 and not EXPECTED.keys()&{row[0] for row in json.loads(par)},"Parent overlaps additions")
    ledger=pinned(child/"ordinals.private.json",69,"e3accc1222e3d68bdc781323ed9a08418353aa5aa55daedfe23af5459374a28e")
    check(json.loads(ledger)==[[i,v[0],27] for i,v in EXPECTED.items()],"Incorrect source ordinals")
    body=pinned(child/"game-inputs.private.bin",135,"9879ae70d630c15c95dba17945db0a338255471dc6abaf0f51cf244e54eab492")
    with closing(MPQArchive(source)) as arc:game=read_member(arc,"replay.game.events")
    verified=[]
    for i,(r,prev,physical) in enumerate(iter_frames(p,game)):
        if i not in EXPECTED:continue
        tick,index,gen,old,new,seq=EXPECTED[i]
        snap=r["m_data"]["TargetUnit"]
        check((r["_gameloop"],r["_eventid"],r["_userid"]["m_userId"],r["m_sequence"],r["m_cmdFlags"])==
              (tick,27,9,seq,0x200100) and
              (snap["m_tag"]>>18,snap["m_tag"]%2**18,snap["m_snapshotUnitLink"])==(index,gen,old) and
              r["m_abil"]==dict(m_abilLink=261,m_abilCmdIndex=0,m_abilCmdData=None) and
              encode_physical(p,r,prev)==physical,"Original input differs")
        n={**strip(r),"m_cmdFlags":0x100100,"m_vector":None,
           "m_data":{"TargetUnit":{**snap,"m_tag":(index<<22)|gen,"m_snapshotUnitLink":new}}}
        verified.append(n)
    check(len(verified)==4 and [strip(r) for r in t.decode_replay_game_events(body)]==verified and
          encode_game_events(verified,t)==body,"Changed an unapproved field")
    native=[native_row(row,verified[i-1]["_gameloop"] if i else 0,t) for i,row in enumerate(verified)]
    check([f.event for f in iter_game_events(body)]==native and native_encode(native)==body,"Native frame mismatch")
    return dict(parent_rows=21295,overlap=0,checked_rows=len(native),game_sha256=digest(body),ledger_sha256=digest(ledger))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","parent","child"):cli.add_argument(name,type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())),indent=2))
