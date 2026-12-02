"""Reconstruct TEN's literal 98785 inputs and its Dragon Shire startup sound descriptors."""

import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from audit_native_game_fidelity import SOURCE_GAME_SHA256, _anonymous
from encoders import encode_game_events as named_encode
from first_sync_game import sound_key
from full_camera_inputs import FIELDS, GATE_MAP, MAP, map_geometry, signature
from literal_chat_input import verify_chat
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import GameEvent, encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from smartcam_tags import SRC_SCHEMA, DST_SCHEMA

CURRENT = 98785
ROOT_KEY = "3df8639047d04a9cdb8b3afdae20a3d8"
CANDIDATE = "fa349ed928b649ea203133237999e8d4202a6e13b328224619eb1399cff23d6c"
CONTROLS = {
    "15a6c8289223469540e2dc87ad7bffdb63fff4ab3c7e775f88fea6b7e20d745c":743279,
    "373c6f94fcb443fb856104480db6cbb0c4805e122ea046f238ff289681f3204e":799013,
    "fcc27fd12e3bd59d18a87551dd0dee27b002ffbebf17d58edb0c64bdcb27ab59":1986358,
}
BASE_COUNTS = {5:2,7:10,32:2,49:17593,101:2}
DRAGON = "5cb124138d8570dc016bb7d40bd8b9b7735b3e9e1e1526b1c37969fba3491436"
DRAGON_PACKAGE = "f557190f8aaab160789272ce086b8b69d6a8037b152de150332603dae3dc098f"


def check(condition,message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def pinned(path,size,expected):
    data=path.read_bytes()
    check(len(data)==size and digest(data)==expected,"File size or digest differs: "+path.name)
    return data


def field_values(row):
    return {k:v for k,v in row.items() if not k.startswith("_")}


def native_row(row,previous,target):
    event_id=row["_eventid"]
    type_id,name=target.game_event_types[event_id]
    check(name==row["_event"],"Event name differs from target grammar")
    return GameEvent(row["_gameloop"]-previous,row["_userid"]["m_userId"],event_id,
                     _anonymous(field_values(row),target.typeinfos,type_id))


def read_case(path,fingerprint,size,build,protocol):
    pinned(path,size,fingerprint)
    with closing(MPQArchive(path)) as arc:
        header=protocol.decode_replay_header(arc.header["user_data_header"]["content"])
        version=header["m_version"]
        check((version["m_build"],version["m_baseBuild"],header["m_dataBuildNum"])==(build,)*3,"Wrong build")
        if build==CURRENT:
            check(header["m_ngdpRootKey"]["m_data"].hex()==ROOT_KEY,"Unexpected 98785 data root")
        lobby=protocol.decode_replay_initdata(arc.read_file("replay.initData"))["m_syncLobbyState"]
        raw=arc.read_file("replay.game.events")
        tracker=protocol.decode_replay_tracker_events(arc.read_file("replay.tracker.events"))
        start=next(e for e in tracker if e.get("m_eventName")==b"GameStart")
    desc=lobby["m_gameDescription"]
    sizes={r["m_key"]:r["m_value"] for r in start["m_fixedData"]}
    fixed=(sizes[b"MapSizeX"],sizes[b"MapSizeY"])
    check(all(0<x<=256*4096 and x%4096==0 for x in fixed),"Unsupported tracker map dimensions")
    dimensions=tuple(x//4096 for x in fixed)
    map_bytes=(desc["m_mapSizeX"],desc["m_mapSizeY"])
    # The replay grammar stores these two lobby fields in single bytes.
    for field in ("m_mapSizeX","m_mapSizeY"):
        declarations={child for kind,args in protocol.typeinfos if kind=="_struct" for key,child,_ in args[0]
                      if key==field}
        check(len(declarations)==1 and protocol.typeinfos[declarations.pop()]==("_int",[(0,8)]),
              "Unexpected map-size grammar")
    check(map_bytes==tuple(x%256 for x in dimensions),"Lobby and tracker map coordinates disagree")
    users={s["m_userId"] for s in lobby["m_lobbyState"]["m_slots"]
           if s["m_control"]==2 and s["m_userId"] is not None}
    return raw,users,dimensions,desc["m_cacheHandles"][-1][8:].hex()


def translate_options(row,source_build):
    check((row["m_buildNum"],row["m_baseBuildNum"])==(source_build,source_build),"Mixed client options")
    return {**row,"m_buildNum":CURRENT,"m_baseBuildNum":CURRENT}


def scan(raw,p,target,build,users,dimensions):
    previous=offset=count=0
    kept,descriptors,pending=[],[],[]
    native_camera=sha256()
    touched=set()
    for i,e in enumerate(p.decode_replay_game_events(raw)):
        count=i+1
        tick,user,kind=e["_gameloop"],e["_userid"]["m_userId"],e["_eventid"]
        size,remainder=divmod(e["_bits"],8)
        check(not remainder and size>0 and offset+size<=len(raw) and tick>=previous,"Unaligned game member")
        frame=raw[offset:offset+size]
        if tick!=previous:
            pending.clear()
        if kind in (101,102):
            if kind==101 and user in users and user not in touched and e["m_leaveReason"]==0:
                pending.append((i,e))
            touched.add(user)
        if kind in BASE_COUNTS or (kind==56 and tick==0):
            # Every field of the source frame must re-encode at its actual enclosing delta.
            check(named_encode([{**e,"_gameloop":tick-previous}],p)==frame,"Source frame encoding differs")
            row=translate_options(e,build) if kind==7 else e
            n=native_row(row,previous,target)
            physical=native_encode([n])
            if build==CURRENT:
                check(physical==frame,"Original 98785 frame disagrees with native-derived writer")
            if kind==49:
                check(tuple(field_values(row))==FIELDS,"Unexpected camera fields")
                if user not in users:
                    check(build==CURRENT,"A TEN camera has no bound player")
                pos=row["m_target"]
                if pos is not None:
                    check(0<=pos["x"]<=dimensions[0]*256 and 0<=pos["y"]<=dimensions[1]*256,"Camera outside map")
                check(physical==frame,"Target camera does not preserve original physical fields")
                native_camera.update(physical)
            elif kind==32:
                verify_chat(row,previous,frame,p,target)
            elif kind==56:
                descriptors.append(sound_key(row))
            elif kind in (5,7):
                check(tick==0,"Late loading/options needs a separate review")
            if kind in (5,7,32,49,56):
                kept.append((i,row))
        offset+=size
        previous=tick
    check(offset==len(raw),"Incomplete game member")
    kept.extend(pending)
    kept.sort(key=lambda t:t[0])
    counts=Counter(r["_eventid"] for _,r in kept)
    if build==41810:
        check(counts=={**BASE_COUNTS,56:10} and count==104257 and previous==19732 and
              native_camera.hexdigest()=="8b0f3bf6d56473392b189b10b3a73d27469e57abb7661912c36f2640d33e7d84",
              "Unexpected original stream or camera projection")
    return kept,descriptors,dict(frames=count,last_loop=previous,eligible_counts=dict(sorted(counts.items())),
                                 camera_enclosing_sha256=native_camera.hexdigest())


def geometry(gates,candidate):
    pinned(gates,2149576,GATE_MAP)
    pinned(candidate,2204442,CANDIDATE)
    dims=map_geometry(gates,41810)[:2]
    with closing(MPQArchive(gates)) as a, closing(MPQArchive(candidate)) as b:
        result={}
        for name in ("MapInfo","Objects","t3Terrain.xml"):
            first=read_member(a,name)
            check(read_member(b,name)==first,"Candidate geometry differs at "+name)
            result[name]=digest(first)
    return dims,result


def generate(source,gates,candidate,controls,dragon,output):
    check(not output.exists(),"Use a new private output directory")
    dims,geometry_members=geometry(gates,candidate)
    old,target=load_protocol(41810),target_protocol()
    check(old.recovery_schema_sha256==SRC_SCHEMA and target.recovery_schema_sha256==DST_SCHEMA
          and signature(old)==signature(target),"Unexpected camera protocol")
    raw,users,observed,map_key=read_case(source,SOURCE,635140,41810,old)
    check(map_key==MAP and dims==observed and digest(raw)==SOURCE_GAME_SHA256,"Original game/map identity differs")
    ten,sounds,source_info=scan(raw,old,target,41810,users,dims)
    signatures=set(sounds)
    check(len(signatures)==1 and len(sounds)==10,"Unexpected original sound descriptors")
    refs=[]
    counts=Counter()
    for h,size in sorted({**CONTROLS,DRAGON:1454835}.items()):
        file=dragon if h==DRAGON else controls/(h+".StormReplay")
        data,humans,dimensions,key=read_case(file,h,size,CURRENT,target)
        _,descriptors,report=scan(data,target,target,CURRENT,humans,dimensions)
        if h==DRAGON:
            check(key==DRAGON_PACKAGE and dimensions==dims and len(descriptors)==10 and set(descriptors)==signatures,
                  "Missing exact current Dragon Shire sound witness")
        counts.update(report["eligible_counts"])
        refs.append(dict(sha256=h,bytes=size,game_member_bytes=len(data),game_member_sha256=digest(data),
                         game=report,opening_sound_frames=len(descriptors),
                         matching_original_sound_entries=sum(s in signatures for s in descriptors)))
    check(all(counts[k]>0 for k in BASE_COUNTS),"Missing a genuine current witness for an input class")
    rows=[r for _,r in ten]
    wire=named_encode(rows,target)
    zero=[e for e in rows if e["_gameloop"]==0]
    startup=named_encode(zero,target)
    check(len(zero)==22 and [i for i,e in ten if e["_gameloop"]==0]==list(range(22))
          and wire.startswith(startup) and native_encode([native_row(e,0,target) for e in zero])==startup,
          "Startup projection does not cover the consecutive original records")
    decoded=list(target.decode_replay_game_events(wire))
    native=list(iter_game_events(wire))
    before=0
    for expected,named,independent in zip(rows,decoded,native,strict=True):
        check({k:v for k,v in expected.items() if k!="_bits"}=={k:v for k,v in named.items() if k!="_bits"} and
              named["_bits"]==independent.aligned_end_bit-independent.start_bit and
              independent.event==native_row(expected,before,target),"Sparse output changed the original values or boundaries")
        before=expected["_gameloop"]
    check(native_encode([n.event for n in native])==wire and before==19732,"Native writer or match end differs")
    ledger=json.dumps([[i,r["_gameloop"],r["_eventid"]] for i,r in ten],separators=(",",":")).encode()
    with TemporaryDirectory(dir=output.parent) as temp:
        staged=Path(temp)/"inputs"
        staged.mkdir()
        (staged/"game-inputs.private.bin").write_bytes(wire)
        (staged/"TEN.startup.private.bin").write_bytes(startup)
        (staged/"ordinals.private.json").write_bytes(ledger)
        staged.rename(output)
    return dict(target_build=CURRENT,target_root_key=ROOT_KEY,source_sha256=SOURCE,source_game_member_bytes=len(raw),
                source_game_member_sha256=digest(raw),source=source_info,candidate_sha256=CANDIDATE,
                candidate_geometry_members=geometry_members,references=refs,projected_input_count=len(rows),
                omitted_inputs=source_info["frames"]-len(rows),target_bytes=len(wire),target_sha256=digest(wire),
                ledger_sha256=digest(ledger),changed_fields={"m_buildNum":10,"m_baseBuildNum":10},
                zero_loop_projected_inputs=len(zero),zero_loop_bytes=len(startup),zero_loop_sha256=digest(startup),
                original_checksum_option_preserved=True,full_game_member=False,target_sync_records_verified=0,
                target_simulation_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("source","gates","candidate","controls","dragon","output"):
        cli.add_argument(key,type=Path)
    print(json.dumps(generate(**vars(cli.parse_args())),indent=2))
