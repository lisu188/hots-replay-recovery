"""Rebuild TEN's conditional file-dispatch contribution and test a proposed checksum shortcut on native 98785 replays."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import struct
from zlib import crc32

from dispatch_group_source import player_groups, predict
from encoders import BitPackedEncoder, encode_game_events
from hero_revive_wire import GATE_MAP
from literal_inputs_98785 import CURRENT, ROOT_KEY, check, native_row
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import PROFILE, _Writer, _profile, encode_game_events as native_encode
from opening_birth_wire import target_protocol
from portable_sync_98348 import decode_sync, encode_sync
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol


MAP="7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79"
TEN_KINDS={5,7,27,28,56,104}
MASK=0xffffffff


def fingerprint(data):
    return sha256(data).hexdigest()


def summarize_rows(raw,protocol,scope):
    profile,roots=_profile(PROFILE)
    rows=[]; previous=offset=0
    for r in protocol.decode_replay_game_events(raw):
        tick=r["_gameloop"]
        if tick>64:break
        size,rem=divmod(r["_bits"],8)
        check(not rem and size>0 and offset+size<=len(raw),"Bad physical game-frame boundary")
        kind=r["_eventid"]
        wire=raw[offset:offset+size]
        check(encode_game_events([dict(r,_gameloop=tick-previous)],protocol)==wire,"Physical frame differs")
        payload=BitPackedEncoder(protocol.typeinfos)
        type_id,_=protocol.game_event_types[kind]
        payload.instance(type_id,r)
        body=payload.getvalue()
        if scope=="target" and kind in roots:
            ev=native_row(r,previous,protocol)
            check(native_encode([ev])==wire,"Independent physical frame differs")
            writer=_Writer(profile)
            writer.write(ev.payload,roots[kind]);writer.align()
            check(bytes(writer.raw)==body,"Independent standalone payload differs")
        rows.append((tick,kind,r["_userid"]["m_userId"],body))
        previous=tick;offset+=size
    return rows,offset


def participants(arc,p):
    slots=p.decode_replay_initdata(arc.read_file("replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    tracer=p.decode_replay_tracker_events(arc.read_file("replay.tracker.events"))
    setup={}
    for row in tracer:
        if row["_gameloop"]>0:break
        if row["_eventid"]==9 and row["m_userId"] is not None:
            uid=row["m_userId"]
            s=slots[row["m_slotId"]]
            check(s["m_userId"]==uid and s["m_control"]==2 and s["m_observe"]==0 and uid not in setup,"Unbound starting slot")
            setup[uid]=row["m_playerId"]
    observers=sorted(s["m_userId"] for s in slots if s["m_control"]==2 and s["m_observe"] and s["m_userId"] is not None)
    return slots,setup,observers


def trace(rows,lookup,kinds=None,end=64,seed=MASK):
    # A13C0 is kept as a non-complemented running register in the 98348 dispatcher.
    # zlib's caller-visible state is complemented; seed it at zero.
    chunks=[]; acc=seed^MASK; rawstate=seed; states={}
    for tick,kind,user,body in rows:
        if tick>end or kinds is not None and kind not in kinds:continue
        data=struct.pack("<IBI",tick,16 if user==16 else lookup[user],crc32(body))
        chunks.append(data)
        acc=crc32(data,acc)
        for b in data:
            rawstate^=b
            for _ in range(8):
                rawstate=(rawstate>>1)^(0xedb88320 if rawstate&1 else 0)
        check(rawstate==acc^MASK,"Independent CRC reduction differs")
        states[tick]=rawstate
    data=b"".join(chunks)
    return dict(count=len(chunks),bytes=len(data),sha256=fingerprint(data),raw32=rawstate,
                folded16=(rawstate>>16)^(rawstate&65535),state_by_loop=states)


def ten(source,gate,package,old_prefix,merged):
    check(fingerprint(source.read_bytes())==SOURCE and fingerprint(gate.read_bytes())==GATE_MAP
          and fingerprint(package.read_bytes())==MAP,"Unexpected source or map")
    target=target_protocol();old=load_protocol(41810)
    with closing(MPQArchive(source)) as arc:
        slots,setup,watch=participants(arc,old)
        used,source_n=summarize_rows(arc.read_file("replay.game.events"),old,"source")
        sync=arc.read_file("replay.sync.events")
    with closing(MPQArchive(gate)) as a,closing(MPQArchive(package)) as b:
        check(read_member(a,"MapInfo")==read_member(b,"MapInfo"),"MapInfo group source changed")
    groups=predict(player_groups(gate,41810),slots)
    check(not watch and {u:g for u,_,g in groups}==setup and len(setup)==10,"TEN group assignment differs")
    previous=old_prefix.read_bytes()
    before,n=summarize_rows(previous,target,"target")
    gamedata=(merged/"game-inputs.private.bin").read_bytes()
    now,n2=summarize_rows(gamedata,target,"target")
    ledger=json.loads((merged/"ordinals.private.json").read_text())
    ident=[row[:3] for row in used]
    check(len(used)==len(before)==len(now)==30 and [row[:3] for row in before]==ident==[row[:3] for row in now] and
          ledger[:30]==[[i,t,k] for i,(t,k,u) in enumerate(ident)] and ledger[30][0:2]==[30,65]
          and n==len(previous) and n2==671 and fingerprint(gamedata[:n2])=="314387499174606f72cff46774abec3b634c1f09baf8f562c0c30db241f55e92",
          "Opening input, boundary or wire changed")
    base=trace(before,setup)
    check(base["raw32"]==0x176e9dc3 and base["sha256"]=="4b01f15bd1931b326c562ed20e870dfe2b070be31c2f324f410255abd0394687",
          "Historical 98348 traced instruction model differs")
    changes=Counter(a[1] for a,b in zip(before,now) if a[3]!=b[3])
    old_events=list(target.decode_replay_game_events(previous))
    new_events=list(target.decode_replay_game_events(gamedata[:n2]))
    for a,b in zip(old_events,new_events,strict=True):
        if a["_eventid"]==7:
            check((a["m_buildNum"],a["m_baseBuildNum"])==(98348,98348),"Old option build differs")
            a={**a,"m_buildNum":CURRENT,"m_baseBuildNum":CURRENT}
        check(a==b,"Another opening field has changed")
    current=trace(now,setup)
    diff=current["raw32"]^base["raw32"]
    seeds=[0,*[1<<i for i in range(32)],MASK]
    check(all(trace(before,setup,seed=s)["raw32"]^trace(now,setup,seed=s)["raw32"]==diff for s in seeds),
          "Equal-length CRC differential depends on the initial register")
    mark=decode_sync(sync)
    check(len(mark)==308 and encode_sync(mark)==sync and mark[0].gameloop==64 and mark[0].words is None,"TEN sync differs")
    return dict(source=SOURCE,map=MAP,map_info_groups=len(groups),source_opening_extent=source_n,
                current_opening_extent=n2,prefix_sha256=fingerprint(gamedata[:n2]),changed_payloads_by_event_id=dict(changes),
                standalone_payload_bytes=sum(len(row[3]) for row in now),trace_98348=base,conditional_trace_98785=current,
                seed_independent_dispatch_xor32=diff,seed_independent_fold_xor16=(diff>>16)^(diff&65535),
                differential_seed_checks=len(seeds),
                recorded_source_markers=len(mark),verified_target_markers=0)


def native(path):
    data=path.read_bytes();h=fingerprint(data)
    check(path.name.split(".")[0]==h,"Unexpected control digest")
    p=target_protocol()
    with closing(MPQArchive(path)) as arc:
        head=p.decode_replay_header(arc.header["user_data_header"]["content"]);ver=head["m_version"]
        check((ver["m_build"],ver["m_baseBuild"],head["m_dataBuildNum"])==(CURRENT,)*3 and
              head["m_ngdpRootKey"]["m_data"].hex()==ROOT_KEY,"Unexpected current build")
        _,users,observers=participants(arc,p)
        map_id=p.decode_replay_details(arc.read_file("replay.details"))["m_cacheHandles"][-1][8:].hex()
        rows,n=summarize_rows(arc.read_file("replay.game.events"),p,"target")
        sync=arc.read_file("replay.sync.events")
    marks=decode_sync(sync)
    check(encode_sync(marks)==sync and all(r.event_id==2 and r.words is None and r.gameloop==64*i
          for i,r in enumerate(marks,1)) and marks,"Different physical sync profile")
    record=dict(sha256=h,bytes=len(data),map_id=map_id,rows=len(rows),wire_bytes=n,all_markers=len(marks),
                non_observer_player_groups=len(users),observers=len(observers),event_ids=dict(Counter(r[1] for r in rows)))
    results={}
    # Only use a complete unambiguous ten-player roster; never invent spectator dispatch mappings.
    if not observers and len(users)==10 and all(r[2] in users or r[2]==16 for r in rows):
        for label,kinds in (("all_file_events",None),("ten_six_classes",TEN_KINDS)):
            for end in (63,64):
                model=trace(rows,users,kinds,end)
                results[f"{label}_through_{end}"]=dict(rows=model["count"],folded=model["folded16"],
                                                        residual=marks[0].value_u16^model["folded16"])
    record["tested_shortcuts"]=results
    return record


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("source","gate","package","old_prefix","merged"):
        p.add_argument(key,type=Path)
    p.add_argument("controls",nargs="+",type=Path)
    args=p.parse_args()
    spec=ten(args.source,args.gate,args.package,args.old_prefix,args.merged)
    refs=sorted((native(f) for f in args.controls),key=lambda d:d["sha256"])
    check(len({r["sha256"] for r in refs})==len(refs),"Repeated control")
    groups=defaultdict(list)
    for case in refs:
        if case["tested_shortcuts"]:
            groups[case["map_id"]].append(case)
    result={}
    labels=next(r["tested_shortcuts"] for r in refs if r["tested_shortcuts"])
    for label in labels:
        valid=[r["tested_shortcuts"][label] for r in refs if r["tested_shortcuts"]]
        pairs=[(a,b) for group in groups.values() for i,a in enumerate(group) for b in group[:i]]
        result[label]=dict(matches=sum(v["residual"]==0 for v in valid),samples=len(valid),
                           same_map_pairs=len(pairs),pairs_with_equal_xor_correction=sum(
                               a["tested_shortcuts"][label]["residual"]==b["tested_shortcuts"][label]["residual"] for a,b in pairs))
    print(json.dumps(dict(ten=spec,shortcut_results=result,refs=refs),indent=2))


if __name__=="__main__":
    main()
