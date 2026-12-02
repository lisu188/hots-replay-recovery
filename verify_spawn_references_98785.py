"""Verify physical Toxic Nest and Holo Decoy births in two public build-98785 recordings."""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from encoders import encode_tracker_events
from initial_talent_tracker import history
from literal_inputs_98785 import CURRENT, ROOT_KEY, check, pinned
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol


CASES={
    "4b7533cf38861a0990586a1dfcbf03d87a5473cd4d05d7eb956021e0000e4f7d":
        (666294,"Sky Temple","HeroAbathur","AbathurToxicNest",48,"27774","6b0/c83/736/6b0c837362dbf134383497"),
    "b00e19355789b907882858a13b8fcf980f859088e5a07ed6f84c9ce0051def18":
        (1191738,"Garden of Terror","HeroNova","NovaHoloClone",36,"27786","6b0/896/3dc/6b08963dc5a67296566533")
}


def verify(file):
    fingerprint=sha256(file.read_bytes()).hexdigest()
    size,map_name,hero,unit,count,match,key=CASES[fingerprint]
    pinned(file,size,fingerprint)
    protocol=target_protocol()
    with closing(MPQArchive(file)) as archive:
        hdr=protocol.decode_replay_header(archive.header["user_data_header"]["content"])
        version=hdr["m_version"]
        check((version["m_build"],version["m_baseBuild"],hdr["m_dataBuildNum"])==(CURRENT,)*3 and
              hdr["m_ngdpRootKey"]["m_data"].hex()==ROOT_KEY,"Unexpected replay build")
        title=protocol.decode_replay_details(archive.read_file("replay.details"))["m_title"]
        check(title==map_name.encode(),"Different map")
        tracker=archive.read_file("replay.tracker.events")
    events=list(protocol.decode_replay_tracker_events(tracker))
    setup,heroes,_=history(events)
    pid,=[pid for pid,(_,name) in heroes.items() if name==hero]
    uid,=[uid for uid,(_,player) in setup.items() if player==pid]
    physical=sha256()
    rows=[]
    ownership=Counter()
    previous=offset=0
    for i,r in enumerate(events):
        length,tail=divmod(r["_bits"],8)
        check(length>0 and tail==0,"Unaligned tracker frame")
        if r["_eventid"]==1 and r["m_unitTypeName"]==unit.encode():
            wire=tracker[offset:offset+length]
            check(encode_tracker_events([{**r,"_gameloop":r["_gameloop"]-previous}],protocol)==wire,
                  "Physical birth frame differs")
            rows.append((i,r["_gameloop"]))
            ownership[r["m_controlPlayerId"]]+=1
            physical.update(wire)
        previous,offset=r["_gameloop"],offset+length
    check(offset==len(tracker) and len(rows)==count and set(ownership)=={pid},"Different owner or birth count")
    return dict(sha256=fingerprint,bytes=size,build=CURRENT,root_key=ROOT_KEY,map=map_name,hero=hero,user=uid,player=pid,
                hero_spawn_loop=heroes[pid][0],unit_type=unit,births=count,first_ordinal=rows[0][0],
                first_loop=rows[0][1],last_ordinal=rows[-1][0],last_loop=rows[-1][1],
                concatenated_birth_frames_sha256=physical.hexdigest(),match_url="https://heroeslounge.gg/match/view/"+match,
                public_replay_url="https://heroeslounge.gg/storage/app/uploads/public/"+key+".stormreplay")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("abathur",type=Path)
    cli.add_argument("nova",type=Path)
    args=cli.parse_args()
    rows=[verify(args.abathur),verify(args.nova)]
    check([r["hero"] for r in rows]==["HeroAbathur","HeroNova"],"Unexpected control order")
    print(json.dumps(dict(controls=rows,point_input_linkage_verified=False),indent=2))
