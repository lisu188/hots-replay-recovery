"""Verify the detached output by independently filtering original command ordinals and unit state timelines."""

import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from encoders import encode_game_events
from literal_inputs_98785 import check
from match_selections import at, timeline
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol


def verify(source,output):
    p=load_protocol(41810)
    check(sha256(source.read_bytes()).hexdigest()==SOURCE,"Unexpected recording")
    with closing(MPQArchive(source)) as arc:
        tr=list(p.decode_replay_tracker_events(arc.read_file("replay.tracker.events")))
        material=arc.read_file("replay.game.events")
    _,owner=next((r["_gameloop"],r["m_controlPlayerId"]) for r in tr if r.get("m_unitTypeName")==b"HeroAbathur")
    user,=[r["m_userId"] for r in tr if r["_eventid"]==9 and r["m_playerId"]==owner]
    states={key:rows for key,rows in timeline(tr).items() if rows[0][1:3]==("AbathurSymbiote",owner)}
    original=[];ordinals=[];touched=[]
    for i,r in enumerate(p.decode_replay_game_events(material)):
        if r["_eventid"]!=27 or r["_userid"]["m_userId"]!=user or (r["m_abil"] or {}).get("m_abilLink")!=165:continue
        tick=r["_gameloop"]
        keys=[key for key,seq in states.items() if at(seq,tick) and at(seq,tick)[3]]
        check(len(keys)==1,"Multiple or no living controlled Symbiotes")
        key=keys[0]
        check(at(states[key],tick+1)==(tick+1,"AbathurSymbiote",owner,False),"Incorrect generation death tick")
        check(r["m_cmdFlags"]==1048832 and r["m_data"]=={"None":None},"Source input shape differs")
        touched.append(key)
        expected={k:v for k,v in r.items() if k!="_bits"}
        expected.update(m_abil={**r["m_abil"],"m_abilLink":188},m_cmdFlags=34078976,m_vector=None)
        original.append(expected)
        ordinals.append([i,tick,27])
    index=(output/"ordinals.private.json").read_bytes()
    raw=(output/"game-inputs.private.bin").read_bytes()
    target=target_protocol()
    decoded=list(target.decode_replay_game_events(raw))
    check(len(set(touched))==len(touched)==49 and json.loads(index)==ordinals and
          [{k:v for k,v in r.items() if k!="_bits"} for r in decoded]==original and
          sum(r["_bits"] for r in decoded)==len(raw)*8 and encode_game_events(original,target)==raw,
          "Detached command rows, original ordinals or target wire differ")
    return dict(verified_rows=len(original),unique_generations=len(set(touched)),named_fields_equal=True,
                sparse_sha256=sha256(raw).hexdigest(),ledger_sha256=sha256(index).hexdigest())


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    cli.add_argument("output",type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())),indent=2))
