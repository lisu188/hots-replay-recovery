"""Verify TEN's historic Swarm and the distinct Cocoon pick in the native 98785 Anub'arak control."""

import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from build_extended_spikes_map import require
from encoders import encode_game_events
from initial_talent_tracker import compare, history, stat
from literal_inputs_98785 import ROOT_KEY
from mpq_reader import MPQArchive
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol


CASES = {
    SOURCE: (41810,"AnubarakHeroicAbilityCarrionSwarm",12),
    "6d807d51907a6b629a5d0d95048aaaf7ae591d206bb64556dbaf7fdc71819288": (98785,"AnubarakHeroicAbilityCocoon",10)
}


def verify(path):
    fingerprint=sha256(path.read_bytes()).hexdigest()
    build,talent,selector=CASES[fingerprint]
    p=load_protocol(41810 if build==41810 else 96477)
    with closing(MPQArchive(path)) as arc:
        hdr=p.decode_replay_header(arc.header["user_data_header"]["content"])
        version=hdr["m_version"]
        require((version["m_build"],version["m_baseBuild"],hdr["m_dataBuildNum"])==(build,)*3,"Different build")
        if build==98785:
            require(hdr["m_ngdpRootKey"]["m_data"].hex()==ROOT_KEY,"Different native 98785 root")
        game=arc.read_file("replay.game.events")
        raw=arc.read_file("replay.tracker.events")
    events=list(p.decode_replay_tracker_events(raw))
    setup,heroes,levels=history(events)
    item,=[e for e in events if e.get("m_eventName")==b"TalentChosen" and
           any(n["m_key"]==b"PurchaseName" and n["m_value"]==talent.encode() for n in e["m_stringData"])]
    pid,=[n["m_value"] for n in item["m_intData"] if n["m_key"]==b"PlayerID"]
    uid,=[uid for uid,(_,player) in setup.items() if player==pid]
    tick=item["_gameloop"]-1
    require(heroes[pid][1]=="HeroAnubarak" and heroes[pid][0]<tick and
            max(n for t,n in levels[pid] if t<tick)==10,"Different owner or level")
    award,=compare([stat(tick+1,pid,talent)],events,raw,p)
    offset=prior=0
    hits=[]
    for i,e in enumerate(p.decode_replay_game_events(game)):
        size,tail=divmod(e["_bits"],8)
        require(size>0 and tail==0,"Invalid input frame")
        if (e["_gameloop"],e["_eventid"],e["_userid"]["m_userId"])==(tick,110,uid):
            wire=game[offset:offset+size]
            require(e["m_index"]==selector and encode_game_events([{**e,"_gameloop":tick-prior}],p)==wire,
                    "Selection differs")
            hits.append((i,sha256(wire).hexdigest()))
        offset+=size
        prior=e["_gameloop"]
    (ordinal,input_hash),=hits
    require(offset==len(game),"Incomplete game member")
    return dict(sha256=fingerprint,build=build,talent=talent,index=selector,level=10,player=pid,user=uid,
                input_ordinal=ordinal,input_loop=tick,input_frame_sha256=input_hash,award_ordinal=award,award_loop=tick+1)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    cli.add_argument("current_control",type=Path)
    args=cli.parse_args()
    rows=[verify(args.source),verify(args.current_control)]
    require([r["build"] for r in rows]==[41810,98785],"Different fixture order")
    print(json.dumps(dict(observed=rows,native_locust_swarm_exact_pick_verified=False),indent=2))
