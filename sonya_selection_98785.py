"""Rebuild TEN's initial Sonya selection using a native 98785 selection and independent target snapshots."""

import argparse
from collections import Counter
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from dragon_startup_births import predict
from encoders import encode_game_events, encode_tracker_events
from first_sync_selections import encode_frame,single
from hero_revive_wire import GATE_MAP
from literal_inputs_98785 import CURRENT,ROOT_KEY,check,digest,native_row,pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode,iter_game_events
from opening_birth_wire import FIELDS,model,target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_unit_tags import pack

CONTROL="0ef4a186b74a127ad278612773af6abde0de018942d02d86f096bd69b9f321c1"
URL="https://heroeslounge.gg/storage/app/uploads/public/6b0/9f2/8f1/6b09f28f1facb819412523.stormreplay"
SHEET="https://heroeslounge.gg/match/view/27785"
MAP="7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79"
STOCK="1e4bc827d905d70772f6e3cd06707b147fa2e8349e94ae9c659b6aa91a79444f"
TRACKER="d61bdc39dcd255614372eec841a8ad19ac6b4924e3bab8be5e5b35ba30268fc5"
UNIT=b"HeroBarbarian"


def scan(path,fingerprint,size,build):
    pinned(path,size,fingerprint)
    proto=load_protocol(41810) if build==41810 else target_protocol()
    with closing(MPQArchive(path)) as arc:
        h=proto.decode_replay_header(arc.header["user_data_header"]["content"]);v=h["m_version"]
        check((v["m_build"],v["m_baseBuild"],h["m_dataBuildNum"])==(build,)*3 and
              (build==41810 or h["m_ngdpRootKey"]["m_data"].hex()==ROOT_KEY),"Replay build or root differs")
        lobby=proto.decode_replay_initdata(arc.read_file("replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        market=proto.decode_replay_details(arc.read_file("replay.details"))["m_title"].decode()
        raw=arc.read_file("replay.game.events");tracker=arc.read_file("replay.tracker.events")
    tr=list(proto.decode_replay_tracker_events(tracker))
    birth,=[r for r in tr if r["_eventid"]==1 and r["_gameloop"]<=82 and r["m_unitTypeName"]==UNIT]
    key=birth["m_unitTagIndex"],birth["m_unitTagRecycle"];owner=birth["m_controlPlayerId"]
    check(birth["m_upkeepPlayerId"]==owner,"Sonya upkeep owner differs")
    setup,=[r for r in tr if r["_eventid"]==9 and r["m_playerId"]==owner]
    user=setup["m_userId"];s=lobby[setup["m_slotId"]]
    check((s["m_control"],s["m_userId"],s["m_observe"],s["m_hero"])==(2,user,0,b"Barbarian"),"Unexpected caster slot")
    tag=pack(*key,18 if build==41810 else 22)
    end=min((r["_gameloop"] for r in tr if r["_eventid"] in (2,3,4) and
             (r["m_unitTagIndex"],r["m_unitTagRecycle"])==key),default=2**32)
    prev=offset=0
    for r in tr:
        n,bits=divmod(r["_bits"],8)
        check(n and not bits,"Bad tracker byte boundary")
        if r is birth or r is setup:
            check(encode_tracker_events([dict(r,_gameloop=r["_gameloop"]-prev)],proto)==tracker[offset:offset+n],
                  "Physical Sonya birth/setup record differs")
        prev=r["_gameloop"];offset+=n
    check(offset==len(tracker),"Incomplete physical tracker stream")
    selections=[];snap=Counter();snap_links=Counter();uidset=set();previous=offset=0
    for i,r in enumerate(proto.decode_replay_game_events(raw)):
        tick=r["_gameloop"];kind=r["_eventid"];uid=r["_userid"]["m_userId"]
        n,bits=divmod(r["_bits"],8);check(n and not bits,"Invalid game frame boundary")
        value=r.get("m_data",{}).get("TargetUnit") if kind==27 else (r["m_target"] if kind==105 else None)
        selection=single(r) if kind==28 and uid==user and birth["_gameloop"]<tick<end else None
        own=selection is not None and selection[0]==tag
        target=value is not None and value["m_tag"]==tag and uid!=user
        if own or target:
            physical=raw[offset:offset+n]
            check(encode_game_events([dict(r,_gameloop=tick-previous)],proto)==physical,"Physical selection or snapshot differs")
            if build==CURRENT:check(native_encode([native_row(r,previous,proto)])==physical,"Independent native frame differs")
        if own:
            group=selection[1]
            selections.append((i,{k:v for k,v in r.items() if k!="_bits"},group,previous,offset,n))
        if target:
            check((value["m_snapshotControlPlayerId"],value["m_snapshotUpkeepPlayerId"])==(owner,owner),"Target snapshot owner differs")
            snap_links[value["m_snapshotUnitLink"]]+=1
            snap[kind]+=1
            if birth["_gameloop"]<tick<end:uidset.add(uid)
        previous=tick;offset+=n
    check(offset==len(raw),"Incomplete game member")
    sel,=selections
    i,r,group,previous,offset,n=sel
    check((group["m_subgroupPriority"],group["m_intraSubgroupPriority"],group["m_count"])==(15,1,1) and
          set(snap_links)=={group["m_unitLink"]} and uidset,"Insufficient independent singleton/snapshot evidence")
    return r,birth,dict(replay_sha256=fingerprint,bytes=size,build=build,map=market,player=owner,user=user,
                        birth_loop=birth["_gameloop"],generation=list(key),tag=tag,first_transition_loop=end if end<2**32 else None,
                        selection_ordinal=i,selection_loop=r["_gameloop"],selection_bytes=n,selection_offset=offset,
                        selection_frame_sha256=digest(raw[offset:offset+n]),unit_link=group["m_unitLink"],
                        priorities=[15,1],count=1,snapshot_counts=dict(snap),other_users_with_first_life_snapshots=len(uidset))


def target_generation(source,gate,package,mechanics,tracker,birth):
    check(digest(gate.read_bytes())==GATE_MAP,"Wrong historical map")
    pinned(package,2226033,MAP)
    tables=[];geometry=[]
    for path in (gate,package):
        with closing(MPQArchive(path)) as arc:
            parts=[read_member(arc,n) for n in ("Objects","Regions","MapScript.galaxy")]
            geom=read_member(arc,"MapInfo"),parts[0],parts[1]
            tables.append(predict(*parts,mechanics.read_bytes())[0]);geometry.append(geom)
    check(tables[0]==tables[1] and len(tables[0])==172 and geometry[0]==geometry[1],"Opening input or allocation differs")
    _,heroes,_=model(source,41810,load_protocol(41810),gate,mechanics)
    expected,=[r for r in heroes if r["m_unitTypeName"]==UNIT]
    raw=pinned(tracker,19229,TRACKER)
    candidates=[];key=expected["m_unitTagIndex"],expected["m_unitTagRecycle"]
    for r in target_protocol().decode_replay_tracker_events(raw):
        if r["_gameloop"]>84:break
        if r.get("m_unitTagIndex")==key[0] and r.get("m_unitTagRecycle")==key[1] and r["_eventid"] in (1,2,3,4):
            candidates.append(r)
    decoded,=candidates
    check(all(expected[k]==birth[k]==decoded[k] for k in ("_gameloop",*FIELDS)) and expected["_gameloop"]==82,
          "Original, independently allocated and target wire Sonya births disagree")
    return key


def generate(source,control,catalog,gate,package,mechanics,tracker,output):
    check(not output.exists(),"Choose a fresh detached directory")
    root=ET.fromstring(pinned(catalog,157999,STOCK))
    check(root.find("CHero[@id='Barbarian']/AttributeId").get("value")=="Barb" and root.find("CUnit[@id='HeroBarbarian']") is not None,
          "Native hero or unit catalog differs")
    old,birth,src=scan(source,SOURCE,635140,41810)
    _,_,ref=scan(control,CONTROL,1339241,CURRENT)
    key=target_generation(source,gate,package,mechanics,tracker,birth)
    check((src["selection_ordinal"],src["selection_loop"])==(421,84),"Unexpected source selection")
    dst=deepcopy(old)
    dst["m_delta"]["m_addUnitTags"]=[pack(*key,22)]
    dst["m_delta"]["m_addSubgroups"][0]["m_unitLink"]=ref["unit_link"]
    target=target_protocol();data=encode_frame(dst,0,target)
    read,=target.decode_replay_game_events(data)
    check({k:v for k,v in read.items() if k!="_bits"}==dst and read["_bits"]==len(data)*8 and
          list(iter_game_events(data))[0].event==native_row(dst,0,target),"Detached wire does not reproduce original selection")
    index=json.dumps([[421,84,28]],separators=(",",":")).encode()
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"sparse";stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(data);(stage/"ordinals.private.json").write_bytes(index)
        stage.rename(output)
    return dict(target_build=CURRENT,root_key=ROOT_KEY,map_sha256=MAP,tracker_prefix_sha256=TRACKER,source=src,reference=ref,
                reference_match=SHEET,reference_url=URL,native_catalog_sha256=STOCK,projected_unit_tag=pack(*key,22),
                sparse_rows=1,game_bytes=len(data),game_sha256=digest(data),ledger_bytes=len(index),
                ledger_sha256=digest(index),verified_target_sync_records=0,live_target_simulation_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ("source","control","catalog","gate","package","mechanics","tracker","output"):cli.add_argument(n,type=Path)
    print(json.dumps(generate(**vars(cli.parse_args())),indent=2))
