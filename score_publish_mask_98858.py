"""Verify the old native score-publisher gate, current scripts and observer and TEN leave evidence."""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import struct

from build_gate_order_map import definition
from dispatch_layout_98785 import fingerprints
from dispatch_layout_98858 import LATEST, TEXT
from lift_protocol_98785 import Image, OLD_PE, check, pinned
from literal_inputs_98785 import SOURCE
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from sound_live_globals_98858 import load_sources
from verify_dragon_announcer_producer import ordered


OBSERVER="e4ea38615186e82141a1baebee46f3cf27d6613f385754ae24483b74eb0b9ca8"


def static(prior,current,reference):
    pe=Image(pinned(prior,OLD_PE))
    code=pinned(reference,TEXT)
    def at(a,n):
        return code[a-0xba000:a-0xba000+n]
    def op(a,s):
        data=bytes.fromhex(s)
        check(at(a,len(data))==data,"Different native instructions at "+hex(a))
    def rel(a,s,target):
        data=bytes.fromhex(s)
        op(a,s)
        end=a+len(data)+4
        check(end+struct.unpack("<i",at(end-4,4))[0]==target,"Relative target at "+hex(a))
    # Event 101 enters the event-user callback and passes its original byte into the singleton request.
    selector=at(0xb5fa60+101-14,1)[0]
    check(selector==21 and struct.unpack("<I",at(0xb5f9ec+4*selector,4))[0]==0xb5f823,"Leave arm")
    op(0xb5f823,"48 8b 8c 24 20 0a 00 00 49 8b d7")
    rel(0xb5f82e,"e8",0xb61170)
    op(0xb61182,"80 7a 29 10 48 8b fa")
    op(0xb612a6,"0f b6 4f 29")
    rel(0xb612bf,"e9",0xa15e30)
    op(0xa15e30,"80 f9 10 73 10 b8 01 00 00 00 66 d3 e0 0f b7 c8")
    rel(0xa15e40,"e9",0xa155c0)
    # Group requests and singleton requests share the same 16-bit gate.
    op(0xa15579,"3c 10")
    op(0xa15580,"66 0f ab cb")
    rel(0xa155ae,"e9",0xa155c0)
    op(0xa15648,"0f b7 87 64 71 0c 00 66 f7 d0")
    op(0xa15659,"66 23 c1")
    rel(0xa15663,"0f84",0xa15e1f)
    op(0xa157bd,"3c 10 73 15 0f b6 c8 0f b7 87 64 71 0c 00 66 0f ab c8 66 89 87 64 71 0c 00")
    rel(0xa15d37,"e8",0x1340fe0)
    op(0x1341006,"ff 90 98 02 00 00 84 c0")
    op(0x1341049,"c7 45 c7 0b 00 05 00")
    rel(0x1341068,"488d05",0x27bd7a0)
    check(struct.unpack("<Q",pe.read(0x27bd7a8,8))[0]==pe.base+0x133f8b0,"Score serializer")
    rel(0x13410b9,"e8",0x203b2a0)
    op(0x13410d1,"ff 90 80 01 00 00")
    # Distinguish the optional script timer and its display use from per-cell wire data.
    check(pe.read(0x26ef250,14)==b"SetScoreTimer\0","Wrong script native")
    rel(0x235eb4,"488d15",0x26ef250)
    rel(0x235ebb,"488d0d",0x4120b50+1371*24)
    check(struct.unpack("<I",at(0x200accc+4*1371,4))[0]==0x20043b1,"Timer VM slot")
    rel(0x20043b4,"e8",0xc29bb0)
    op(0xc29bc9,"80 7a 06 13")
    rel(0xc29be0,"e9",0xa16440)
    rel(0xa16440,"890d",0x35d0e34)
    for a in (0xa108a6,0xa156a6):
        rel(a,"8b05",0x35d0e34)
    rel(0x8b4707,"e8",0xa108a0)
    op(0x8b471c,"c1 eb 0c")
    rel(0x8b477e,"488d05",0x26896b0)
    check(pe.read(0x26896b0,21)==b"ChatDisplayTimeStamp\0","Wrong display setting")
    op(0xa156c9,"48 83 c0 18")
    op(0xa156d4,"8b 00 89 87 a8 4e 0b 00")
    mapping=fingerprints(prior,current,OLD_PE,LATEST)
    result={}
    for a in (0xb61170,0xb612a6,0xa15e30,0xa155c0,0xa157cb,0x1340fe0,0x1341049,0xc29bb0):
        try:
            result[hex(a)]=hex(mapping(a)[0])
        except ValueError:
            result[hex(a)]=None
    return result


def inspect(path,old):
    check(sha256(path.read_bytes()).hexdigest()==(SOURCE if old else OBSERVER),"Different recording")
    p=load_protocol(41810) if old else target_protocol()
    with closing(MPQArchive(path)) as arc:
        header=p.decode_replay_header(arc.header["user_data_header"]["content"])
        build=41810 if old else 98858
        check((header["m_version"]["m_build"],header["m_version"]["m_baseBuild"],header["m_dataBuildNum"])==(build,)*3
              and (old or header["m_ngdpRootKey"]["m_data"].hex()==ROOT),"Different physical build")
        lobby=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]
        game=read_member(arc,"replay.game.events")
        tracker=read_member(arc,"replay.tracker.events")
    lookup={s["m_userId"]:(i,s["m_observe"]) for i,s in enumerate(lobby["m_slots"])
            if s["m_userId"] is not None and s["m_control"]==2}
    leaves=[(r["_gameloop"],r["_userid"]["m_userId"]) for r in p.decode_replay_game_events(game) if r["_eventid"]==101]
    scores=[]
    gates,digests=[],[]
    for r in p.decode_replay_tracker_events(tracker):
        if r.get("m_eventName")==b"GatesOpen":
            gates.append(r["_gameloop"])
        if r.get("m_eventName")==b"EndOfGameXPBreakdown":
            digests.append(r["_gameloop"])
        if r["_eventid"]==11:
            times=Counter(v["m_time"] for field in r["m_instanceList"] for slot in field["m_values"] for v in slot)
            time,count=next(iter(times.items()))
            check(len(times)==1,"Multiple sampled times in one scoreboard")
            scores.append([r["_gameloop"],time,count])
    check(gates==[610] and len(digests)==10 and len(set(digests))==1,"Unexpected gates or digests")
    if old:
        check(leaves==[(19732,7),(19732,1)] and all(v[1]==0 for v in lookup.values())
              and len(lookup)==10 and len(scores)==1 and scores[0][:2]==[19650,1228],"Source leave or score sequence differs")
    else:
        check(len(lookup)==11 and [u for u,v in lookup.items() if v[1]]==[5] and lookup[5]==(15,1) and
              [u for t,u in leaves if t==28009]==[5] and len(leaves)==11 and {u for _,u in leaves}==lookup.keys() and
              scores[0][:2]==[28004,1750] and scores[1][:2]==[28009,1750] and len(scores)==2,"Observer/control association")
        check((scores[0][0]-gates[0])//16<scores[0][1],"Gate timer no longer ruled out")
    return dict(build=build,gate=gates[0],digest=digests[0],scores=scores,leaves=leaves,
                observer_users=sorted(u for u,v in lookup.items() if v[1]))


def audit(prior,current,reference,root,index,wells,original,observer):
    mapping=static(prior,current,reference)
    custom,libs=load_sources(root,index,wells)
    calls=[key for key,src in dict(libs,custom=custom).items() if "SetScoreTimer(" in src]
    check(calls==["heroeslib.galaxy"],"Additional setter in the current include graph")
    game=libs["gamelib.galaxy"]
    check("SetScoreTimer(libGame_gv_gameTimer);" in libs["heroeslib.galaxy"],"Score timer differs")
    ordered(definition(game,"bool","libGame_gt_OpenTheGatesOpenTheGatesTimerExpires_Func"),
            'StatEventCreate("GatesOpen");',"TimerStart(libGame_gv_gameTimer, c_timerDurationInfinite, false, c_timeGame);")
    ordered(definition(game,"bool","libGame_gt_CoreDiesGameOver_Func"),"libGame_gv_gameOver = true;",
            "TimerPause(libGame_gv_gameTimer, true);")
    ordered(definition(game,"void","libGame_gf_GameOver"),"DataMiningSendEndOfGameDigests(lp_winningTeam)",
            "if ((libGame_gv_endofMatchAwardsDisabled == true))","Wait(lv_endGameTimeDelay, c_timeGame);",
            "libGame_gf_EndGameForPlayerStorm(lv_itPlayer)")
    ordered(definition(game,"void","libGame_gf_EndGameForPlayerStorm"),
            "libGame_gf_ScoreValuesReportForPlayer(lp_player);","GameOver(lp_player,")
    old,control=inspect(original,True),inspect(observer,False)
    mask=sum(1<<u for t,u in old["leaves"])
    check(mask==0x82 and old["digest"]==19634,"Different terminal users or digest")
    return dict(native_verified_build=98348,current_unwind_candidates=mapping,old=old,control=control,
                source_leave_mask=mask,candidate_terminal_to_leave_interval=old["leaves"][0][0]-old["digest"],
                target_cell_time=None,additional_target_scores=None)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ("prior","current","reference","root","index","wells","original","observer"):
        cli.add_argument(arg,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),indent=2,sort_keys=True))
