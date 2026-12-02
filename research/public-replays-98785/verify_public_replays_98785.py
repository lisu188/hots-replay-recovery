"""Verify the complete replay streams and opening unit-link observations in genuine 98785 controls."""

import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from audit_native_game_fidelity import SCHEMA_PINS, _anonymous
from encoders import VersionedEncoder, encode_details, encode_game_events, encode_header, encode_initdata, encode_message_events, encode_tracker_events
from first_sync_selections import encode_frame, selections, single
from initial_talent_tracker import compare, history, stat
from mpq_reader import MPQArchive
from native_game_events import PROFILE, GameEvent, _profile, encode_game_events as encode_native, iter_game_events
from portable_sync_98348 import decode_sync, encode_sync
from protocol_loader import load_protocol
from verify_extended_spikes_choice import physical_input


ROOT_KEY = "3df8639047d04a9cdb8b3afdae20a3d8"
HOST = "https://heroeslounge.gg/storage/app/uploads/public/"
CASES = {
    "15a6c8289223469540e2dc87ad7bffdb63fff4ab3c7e775f88fea6b7e20d745c":(743279,"6b0/889/842/6b0889842c002277611662"),
    "373c6f94fcb443fb856104480db6cbb0c4805e122ea046f238ff289681f3204e":(799013,"6b0/894/d10/6b0894d109ade463341444"),
    "fcc27fd12e3bd59d18a87551dd0dee27b002ffbebf17d58edb0c64bdcb27ab59":(1986358,"6b0/896/2d8/6b08962d82d54928274069"),
    "5cb124138d8570dc016bb7d40bd8b9b7735b3e9e1e1526b1c37969fba3491436":(1454835,"6b0/b66/daa/6b0b66daaa17b840018022"),
    "7e4a58a27a7b365f369a841cd3609761483c4b9294319cfabb86dd566906f736":(1596557,"6b0/c68/fb4/6b0c68fb4607d976757880"),
    "1cd9a1f8fc4d0186d7a82329c55e7d45670868fde78c01d6ea6b4b399f47693c":(934020,"6b0/8a4/11c/6b08a411cc6fe492708288"),
    "6d807d51907a6b629a5d0d95048aaaf7ae591d206bb64556dbaf7fdc71819288":(1148070,"6b0/f38/4e7/6b0f384e759a6438402773"),
    "9d043256a861b99564b0ae5bd80da495a1141144d2f0b2c698bd194f403abce1":(971815,"6b0/c83/8b2/6b0c838b26eb0270366633"),
}
HEROES = {b"HeroGreymane", b"HeroFaerieDragon", b"HeroKaelthas", b"HeroAnubarak"}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def record(raw):
    return {"bytes":len(raw), "sha256":sha256(raw).hexdigest()}


def selection_links(protocol, raw, tracker, slots):
    players = {r["m_userId"]:i for i,r in enumerate(slots,1) if r.get("m_hero") and
               r["m_control"]==2 and not r["m_observe"] and r.get("m_userId") is not None}
    live, retired = {}, {}
    observations = []
    for r in tracker:
        if r["_gameloop"]>256:
            break
        if r["_eventid"] not in (1,2,3):
            continue
        tag = r["m_unitTagIndex"] << 22 | r["m_unitTagRecycle"]
        if r["_eventid"]==1 and r["m_unitTypeName"] in HEROES:
            check(tag not in live, "Repeated opening hero tag")
            live[tag]=(r["_gameloop"],r["m_controlPlayerId"],r["m_unitTypeName"].decode("ascii"))
        elif tag in live:
            retired.setdefault(tag,r["_gameloop"])
    for row, prior, physical in selections(protocol,raw,256):
        chosen = single(row)
        if chosen is None or chosen[0] not in live:
            continue
        tag, group = chosen
        born,owner,hero = live[tag]
        tick = row["_gameloop"]
        if not born < tick < retired.get(tag,257) or players.get(row["_userid"]["m_userId"])!=owner:
            continue
        check(encode_frame(row,prior,protocol)==physical, "Selection frame did not match physical bytes")
        observations.append(dict(hero=hero,birth=born,tick=tick,tag_index=tag>>22,tag_recycle=tag&((1<<22)-1),
                                 unit_link=group["m_unitLink"],subgroup_priority=group["m_subgroupPriority"],
                                 intra_priority=group["m_intraSubgroupPriority"],frame_sha256=sha256(physical).hexdigest()))
    return observations


def handles(values):
    check(all(len(x)==40 for x in values),"Unexpected cache handle width")
    return [dict(type=x[:4].decode("ascii"),region=x[4:8].strip(b"\x00").decode("ascii"),sha256=x[8:].hex()) for x in values]


def encode_sorted_details(details,protocol):
    """Keep the named types and write the root's present fields in numeric tag order."""
    types=list(protocol.typeinfos)
    key=protocol.game_details_typeid
    kind,(fields,)=types[key]
    check(kind=="_struct" and len({tag for _,_,tag in fields})==len(fields),"Unexpected details schema")
    types[key]=(kind,[sorted(fields,key=lambda r:r[2])])
    encoder=VersionedEncoder(types)
    encoder.instance(key,details)
    return encoder.getvalue()


def envenomed_nests(protocol,game,tracker,tracker_raw):
    setup,heroes,levels=history(tracker)
    expected="AbathurMasteryEnvenomedNestsToxicNest"
    eligible={uid:p for uid,(_,p) in setup.items() if heroes.get(p,(0,None))[1]=="HeroAbathur"}
    if not eligible:
        return []
    seen=[]
    for index,row in enumerate(protocol.decode_replay_game_events(game)):
        uid=row["_userid"]["m_userId"]
        if row["_eventid"]!=110 or uid not in eligible:
            continue
        player=eligible.pop(uid)
        tick=row["_gameloop"]
        check(heroes[player][0]<tick and any(t<tick and lv==1 for t,lv in levels[player]),"No preceding starting state")
        observed=[r for r in tracker if r["_gameloop"]==tick+1 and r.get("m_eventName")==b"TalentChosen"
                  and {"m_key":b"PlayerID","m_value":player} in r["m_intData"]]
        check(len(observed)==1,"Ambiguous target purchase")
        if observed[0]["m_stringData"]==[dict(m_key=b"PurchaseName",m_value=expected.encode())]:
            physical_input(index,protocol,game,protocol,{k:v for k,v in row.items() if k!="_bits"})
            pos,=compare([stat(tick+1,player,expected)],tracker,tracker_raw,protocol)
            seen.append(dict(input_ordinal=index,selection_loop=tick,player=player,user=uid,selector=row["m_index"],
                             tracker_ordinal=pos,award_loop=tick+1,award=expected))
        if not eligible:break
    check(not eligible,"No initial Abathur choice")
    return seen


def verify(path, early_only=False):
    digest=sha256(path.read_bytes()).hexdigest()
    size,suffix=CASES[digest]
    check(path.stat().st_size==size,"Wrong fixture length")
    protocol=load_protocol(96477)
    check(protocol.recovery_schema_sha256==SCHEMA_PINS[96477],"Different named schema")
    with closing(MPQArchive(path)) as arc:
        raw_header=arc.header["user_data_header"]["content"]
        names=arc.read_file("(listfile)").decode("ascii").splitlines()
        check(len(names)==len(set(names)),"Duplicate listed member")
        members={n:arc.read_file(n) for n in names}
        for n,raw in members.items():
            block=arc.block_table[arc.get_hash_table_entry(n).block_table_index]
            check(len(raw or b"")==block.size,"Incomplete member "+n)
    header=protocol.decode_replay_header(raw_header)
    check((header["m_version"]["m_build"],header["m_version"]["m_baseBuild"],header["m_dataBuildNum"])==(98785,)*3 and
          header["m_ngdpRootKey"]["m_data"].hex()==ROOT_KEY, "Different physical replay build or data root")
    details=protocol.decode_replay_details(members["replay.details"])
    setup=protocol.decode_replay_initdata(members["replay.initData"])
    lobby=setup["m_syncLobbyState"]
    desc=lobby["m_gameDescription"]
    raw_game=members["replay.game.events"]
    tracker=list(protocol.decode_replay_tracker_events(members["replay.tracker.events"]))
    result=dict(sha256=digest,bytes=size,source_url=HOST+suffix+".stormreplay",build=98785,root_key=ROOT_KEY,
                map_title=details["m_title"].decode("utf8"),elapsed_game_loops=header["m_elapsedGameLoops"],
                map_checksum=desc["m_mapFileSyncChecksum"],mod_checksum=desc["m_modFileSyncChecksum"],
                init_handles=handles(desc["m_cacheHandles"]),details_handles=handles(details["m_cacheHandles"]),
                selections=selection_links(protocol,raw_game,tracker,lobby["m_lobbyState"]["m_slots"]),
                envenomed_nests=envenomed_nests(protocol,raw_game,tracker,members["replay.tracker.events"]))
    if early_only:
        return result
    result["members"]={n:record(v or b"") for n,v in sorted(members.items())}
    streams={"header":(raw_header,encode_header(header,protocol)),
             "replay.details":(members["replay.details"],encode_sorted_details(details,protocol)),
             "replay.initData":(members["replay.initData"],encode_initdata(setup,protocol)),
             "replay.tracker.events":(members["replay.tracker.events"],encode_tracker_events(tracker,protocol))}
    messages=list(protocol.decode_replay_message_events(members["replay.message.events"]))
    streams["replay.message.events"]=(members["replay.message.events"],encode_message_events(messages,protocol))
    sync=decode_sync(members["replay.sync.events"])
    streams["replay.sync.events"]=(members["replay.sync.events"],encode_sync(sync))
    event_counts=Counter()
    _, supported=_profile(PROFILE)
    omitted=Counter()
    native_frames=native_bytes=native_canonical_bytes=0

    def named_rows():
        nonlocal native_frames,native_bytes,native_canonical_bytes
        prior=offset=start=0
        pending=[]
        def verify_span(end):
            nonlocal start,native_frames,native_bytes,native_canonical_bytes
            if not pending:
                return
            span=raw_game[start:end]
            for (event,bits),physical in zip(pending,iter_game_events(span),strict=True):
                check(physical.event==event and physical.aligned_end_bit-physical.start_bit==bits,
                      "Physical game frame differs between decoders")
            native_frames+=len(pending)
            native_bytes+=len(span)
            native_canonical_bytes+=len(span) if encode_native(e for e,_ in pending)==span else 0
            pending.clear()
        for row in protocol.decode_replay_game_events(raw_game):
            kind=row["_eventid"]
            bits=row["_bits"]
            check(bits>0 and bits%8==0,"Invalid physical frame extent")
            if kind in supported:
                if not pending:
                    start=offset
                values={k:v for k,v in row.items() if not k.startswith("_")}
                tid,_=protocol.game_event_types[kind]
                event=GameEvent(row["_gameloop"]-prior,row["_userid"]["m_userId"],kind,_anonymous(values,protocol.typeinfos,tid))
                pending.append((event,bits))
            else:
                verify_span(offset)
                omitted[kind]+=1
            prior=row["_gameloop"]
            offset+=bits//8
            event_counts[kind]+=1
            if len(pending)>=4096:
                verify_span(offset)
            yield row
        verify_span(offset)
        check(offset==len(raw_game),"Unconsumed game bytes")
    streams["replay.game.events"]=(raw_game,encode_game_events(named_rows(),protocol))
    result["native_game"]=dict(verified_frames=native_frames,verified_bytes=native_bytes,
                               supported_spans_with_byte_exact_encoding=native_canonical_bytes,
                               outside_profile_by_event_id=dict(sorted(omitted.items())))
    result["byte_exact"]={n:raw==actual for n,(raw,actual) in streams.items()}
    check(all(result["byte_exact"].values()),"A complete control stream failed byte-for-byte reconstruction")
    check(native_canonical_bytes==native_bytes,"A supported game event span failed byte-for-byte reconstruction")
    result["details_using_schema_declaration_order_byte_exact"]=encode_details(details,protocol)==members["replay.details"]
    result["event_counts"]=dict(game=sum(event_counts.values()),tracker=len(tracker),message=len(messages),sync=len(sync))
    result["sync_types"]=dict(sorted(Counter(r.event_id for r in sync).items()))
    result["sync_first_last"]=[sync[0].gameloop,sync[-1].gameloop] if sync else []
    return result


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("replays",nargs="+",type=Path)
    cli.add_argument("--early-only",action="store_true")
    cli.add_argument("--out",type=Path)
    args=cli.parse_args()
    result=sorted((verify(p,args.early_only) for p in args.replays),key=lambda x:x["sha256"])
    check(len({r["sha256"] for r in result})==len(result),"Duplicate fixture")
    data=json.dumps(dict(fixtures=result),indent=2,ensure_ascii=True)
    if args.out:
        with args.out.open("x", encoding="utf-8",newline="\n") as f:f.write(data+"\n")
    else:
        print(data)
