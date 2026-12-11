"""Rebuild the ninth original Phoenix input separately from the eight witnessed summons."""

import argparse
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from encoders import encode_game_events, encode_tracker_events
from literal_inputs_98785 import check, digest, native_row
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from phoenix_issues_98785 import NEW_BUILD, TARGETS, scan, unit_ledger
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol


def inspect(path, fingerprint, size, build):
    profile, clean, evidence = scan(path, fingerprint, size, build)
    p = load_protocol(41810) if build == 41810 else target_protocol()
    with closing(MPQArchive(path)) as arc:
        game = read_member(arc,"replay.game.events")
        tracker = read_member(arc,"replay.tracker.events")
        slots = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        end = p.decode_replay_header(arc.header["user_data_header"]["content"])["m_elapsedGameLoops"]
    who, _, awards, lives, _ = unit_ledger(p,tracker,slots)
    owner,=awards
    owned = set()
    transitions = []
    summary_loops = set()
    previous=offset=0
    for r in p.decode_replay_tracker_events(tracker):
        size_bits,rem=divmod(r["_bits"],8)
        check(not rem and size_bits>0,"Invalid tracker boundary")
        tick=r["_gameloop"]
        tag=(r.get("m_unitTagIndex"),r.get("m_unitTagRecycle"))
        if (r["_eventid"]==1 and r["m_unitTypeName"]==b"HeroKaelthas" and tick<=82 and
                r["m_controlPlayerId"]==r["m_upkeepPlayerId"]==owner):
            owned.add(tag)
        if tag in owned and r["_eventid"] in (1,2,3,4,12):
            check(encode_tracker_events([{**r,"_gameloop":tick-previous}],p)==tracker[offset:offset+size_bits],
                  "Owner lifecycle frame differs")
            transitions.append((tick,r["_eventid"]))
        if r.get("m_eventName")==b"EndOfGameXPBreakdown":
            summary_loops.add(tick)
        previous,offset=tick,offset+size_bits
    check(offset==len(tracker) and len(owned)==1,"Ambiguous hero generation")
    previous=offset=0
    issues={}
    later={}
    for i,r in enumerate(p.decode_replay_game_events(game)):
        n,rem=divmod(r["_bits"],8)
        check(n>0 and not rem,"Invalid game boundary")
        tick=r["_gameloop"]
        uid=r["_userid"]["m_userId"]
        if r["_eventid"]==27 and who.get(uid)==owner:
            if build==41810 and tick>19517 and not later:
                later=dict(loop=tick,ordinal=i,sequence=r["m_sequence"])
            a=r["m_abil"]
            if a is not None and a["m_abilLink"]==profile[0]:
                check(tick>awards[owner] and a=={"m_abilLink":profile[0],"m_abilCmdIndex":0,"m_abilCmdData":None}
                      and r["m_cmdFlags"]==profile[1] and r["m_otherUnit"] is None and r["m_unitGroup"] is None
                      and r.get("m_vector") is None and tuple(r["m_data"])==("TargetPoint",)
                      and r["m_sequence"] is not None, "Mixed explicit ability issue")
                row={k:v for k,v in r.items() if k!="_bits"}
                frame=game[offset:offset+n]
                check(encode_game_events([{**row,"_gameloop":tick-previous}],p)==frame, "Input bytes differ")
                if build==NEW_BUILD:
                    check(native_encode([native_row(row,previous,p)])==frame,"Independent current frame differs")
                issues[i]=(row,digest(frame))
        previous,offset=tick,offset+n
    check(offset==len(game),"Truncated game stream")
    bursts={born:[r["_gameloop"] for r,_ in issues.values() if 1<=born-r["_gameloop"]<=8]
            for _,_,born,_,_,_ in lives}
    return profile,clean,issues,dict(owner=owner,award=awards[owner],tag=list(next(iter(owned))),
        transitions=transitions,summary_loops=sorted(summary_loops),end=end,lives=lives,bursts=bursts,later=later,
        unique=evidence["uniquely_linked_lives"])


def generate(source,control,output):
    check(not output.exists(),"Use a fresh destination")
    _,ref,size,_,_=TARGETS[NEW_BUILD]
    source_profile, clean, issues, s = inspect(source,SOURCE,635140,41810)
    target_profile, _, modern, t = inspect(control,ref,size,NEW_BUILD)
    check(source_profile==(573,2097408) and target_profile==(388,1048832) and len(clean)==8 and
          len(issues)==9 and len(modern)==10 and len(t["lives"])==8 and t["unique"]==7, "Unexpected anchors")
    ordinal,=issues.keys()-clean.keys()
    original,source_wire=issues[ordinal]
    tick=original["_gameloop"]
    check((ordinal,tick,original["_userid"]["m_userId"],s["owner"],s["award"],s["tag"])==
          (103952,19517,6,7,6529,[174,1]) and s["transitions"][-2:]==[(18440,2),(19480,12)] and
          max(row[4] for row in s["lives"])==18475 and s["summary_loops"]==[19634] and s["end"]==19732 and
          s["later"]=={"loop":19526,"ordinal":103984,"sequence":1795} and original["m_sequence"]==1794,
          "Different source issue or hero lifecycle")
    double={birth:ts for birth,ts in t["bursts"].items() if len(ts)>1}
    check(double=={11722:[11719,11721],13198:[13192,13194]} and sum(map(len,t["bursts"].values()))==10,
          "Different current issue-to-birth timing")
    row={**original,"m_abil":{**original["m_abil"],"m_abilLink":target_profile[0]},
         "m_cmdFlags":target_profile[1],"m_vector":None}
    p=target_protocol()
    wire=encode_game_events([row],p)
    frame=native_row(row,0,p)
    check(native_encode([frame])==wire and [f.event for f in iter_game_events(wire)]==[frame]
          and [{k:v for k,v in r.items() if k!="_bits"} for r in p.decode_replay_game_events(wire)]==[row],
          "Target input projection differs")
    ledger=json.dumps([[ordinal,tick,27]],separators=(",",":")).encode()
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"attempt"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(ledger)
        stage.rename(output)
    return dict(source_sha256=SOURCE,control_sha256=ref,target_build=NEW_BUILD,source_ordinal=ordinal,loop=tick,
        player=7,user_id=6,human_slot=True,observer=False,hero_tag=s["tag"],heroic_award_loop=s["award"],
        last_hero_death=18440,last_hero_revive=19480,last_phoenix_death=18475,
        end_of_game_stat_loop=19634,header_elapsed_loops=s["end"],next_same_player_issue=s["later"],
        source_point=original["m_data"]["TargetPoint"],source_sequence=original["m_sequence"],
        source_link=573,target_link=388,command_index=0,source_flags=source_profile[1],target_flags=target_profile[1],
        source_physical_frame_sha256=source_wire,current_physical_issues=10,current_complete_summons=8,
        current_two_issues_before_one_birth=double,source_later_phoenix_births=0,
        game_bytes=len(wire),game_sha256=digest(wire),ledger_sha256=digest(ledger),
        command_failure_reason_known=False,target_summon_predicted=False,target_sync_records_derived=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","control","output"):
        cli.add_argument(name,type=Path)
    print(json.dumps(generate(**vars(cli.parse_args())),indent=2))
