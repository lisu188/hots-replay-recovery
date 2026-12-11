"""Verify Dragon Knight objective cycles and test slot/generation shortcuts against physical replays."""
import argparse
from collections import Counter
from contextlib import closing
from itertools import combinations
import json
from pathlib import Path

from click_controls_98858 import LIBS, STOCK, catalog_files
from dragon_startup_births import predict
from dragon_vehicle_cycles import RESPAWN_LOOPS, activation_owners, timer_evidence, vehicle_cycles
from encoders import encode_tracker_events
from literal_inputs_98785 import check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import BUILD, ROOT, EXPECTED
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_unit_tags import components
from unit_generation_evidence import game_tags
from verify_signed_tracker import frames
from well_resources_98785 import WELLS


def opening(path,hash_value,size,lib):
    pinned(path,size,hash_value)
    with closing(MPQArchive(path)) as arc:
        parts=[read_member(arc,n) for n in ("Objects","Regions","MapScript.galaxy")]
    units,_=predict(*parts,lib)
    statue,=[r for r in units if r["m_unitTypeName"]==b"VehicleDragon"]
    return statue


def case(path,h,build,size,start):
    p=load_protocol(41810) if build==41810 else target_protocol()
    pinned(path,size,h)
    with closing(MPQArchive(path)) as arc:
        head=p.decode_replay_header(arc.header["user_data_header"]["content"])
        v=head["m_version"]
        check((v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"])==(build,)*3 and
              (build==41810 or head["m_ngdpRootKey"]["m_data"].hex()==ROOT),"Unexpected build")
        lobby=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]
        teams={i:s["m_teamId"]+1 for i,s in enumerate(lobby["m_slots"],1) if s.get("m_hero") and s["m_teamId"] in (0,1)}
        raw=read_member(arc,"replay.tracker.events")
        game=read_member(arc,"replay.game.events")
    allframes=frames(raw,p)
    tracker=[r for r,*_ in allframes]
    coord=start["m_x"],start["m_y"]
    cycles=vehicle_cycles(tracker,coord,teams,head["m_elapsedGameLoops"])
    check(cycles[0].tag==(start["m_unitTagIndex"],start["m_unitTagRecycle"]) and
          not activation_owners(cycles,tracker,build)["different"],"Opening or ownership differs")
    tags={c.tag:c for c in cycles}
    previous_births={}
    previous_deaths={}
    last_death=None
    records=[]
    verified=Counter()
    for r,prev,pos,n in allframes:
        tick,kind=r["_gameloop"],r["_eventid"]
        pair=(r.get("m_unitTagIndex"),r.get("m_unitTagRecycle"))
        if (pair in tags and kind in (1,2,3)) or r.get("m_eventName")==b"DragonKnightActivated":
            check(encode_tracker_events([{**r,"_gameloop":tick-prev}],p)==raw[pos:pos+n],"Physical cycle frame differs")
            verified[kind]+=1
        if kind in (1,6):
            slot,gen=pair
            if pair in tags and r["m_unitTypeName"]==b"VehicleDragon":
                c=tags[pair]
                check(kind==1 and tick==c.born,"Incorrect objective birth")
                earlier=previous_births.get(slot)
                previous=cycles[c.ordinal-2] if c.ordinal>=2 else None
                record=dict(cycle=c.ordinal,born=tick,activated=c.activated,died=c.died,
                            tag=list(pair),previous_dragon_tag=list(previous.tag) if previous else None,
                            x=r["m_x"],y=r["m_y"],owner=r["m_controlPlayerId"],upkeep=r["m_upkeepPlayerId"])
                if previous:
                    check(previous.died is not None and tick-previous.died==RESPAWN_LOOPS,"Unbound respawn")
                    patch={
                        "reuse_previous_dragon_slot_next_generation":(previous.tag[0],previous.tag[1]+1),
                        "next_slot_above_visible_high_water":(max(previous_births)+1,1),
                        "most_recent_visible_death_next_generation":(last_death[0],last_death[1]+1),
                    }
                    record.update(predictions={name:list(value) for name,value in patch.items()},
                                  previous_visible_birth_same_slot=earlier,
                                  previous_death_same_slot=previous_deaths.get(slot),
                                  visible_generation_prediction_with_oracle_slot=(earlier["generation"]+1 if earlier else 1))
                records.append(record)
            previous_births[slot]=dict(loop=tick,unit=r["m_unitTypeName"].decode(),generation=gen)
        if kind==2:
            last_death=pair
            previous_deaths[pair[0]]=dict(loop=tick,generation=pair[1])
    check(len(records)==len(cycles) and all(verified[k] for k in (1,2,3,10)),"Incomplete physical cycles")
    game_pings=[]
    for i,r in enumerate(p.decode_replay_game_events(game)):
        if r["_eventid"]==36 and r["m_unit"]:
            pair=components(r["m_unit"],18 if build==41810 else 22)
            if pair in tags:
                c=tags[pair]
                tick=r["_gameloop"]
                check(c.active_at(tick),"Dragon ping outside generation lifetime")
                game_pings.append(dict(ordinal=i,loop=tick,cycle=c.ordinal,after_activation=c.activated is not None and tick>c.activated))
    return dict(sha256=h,build=build,records=records,physical_tracker_frames=dict(verified),pings=game_pings)


def source_references(source,known_ledger,cycle):
    digest_expected="9502352a3c6fda64899c75cbb121773c2cc00f08c5c4cee21d65cac7429b47ba"
    data=known_ledger.read_bytes()
    check(digest(data)==digest_expected,"Different historical reconstruction ledger")
    known={i for i,t,k in json.loads(data)}
    with closing(MPQArchive(source)) as arc:
        game=read_member(arc,"replay.game.events")
    slot,generation=cycle["tag"]
    expected=(slot<<18)|generation
    counts=Counter()
    hits=set()
    ordinals=set()
    for i,r in enumerate(load_protocol(41810).decode_replay_game_events(game)):
        refs=list(game_tags(r))
        if r["_eventid"]==39:
            refs.append(("unit_click",r["m_unitTag"]))
        for field,word in refs:
            if word==expected:
                counts[field]+=1
                ordinals.add(i)
                if i in known:
                    hits.add(i)
    return dict(cycle=cycle["cycle"],source_occurrences_by_field=counts,source_ordinals=len(ordinals),
                known_projection_ordinals=len(known),known_projection_ledger_sha256=digest_expected,
                overlapping_projected_ordinals=sorted(hits))


def generate(source,wells,stock,catalogs,known_ledger,paths):
    files=catalog_files(catalogs)
    lib=files[LIBS+"/mapmechanicslib.galaxy"]
    timing=timer_evidence(lib,files[LIBS+"/mapmechanicslib_h.galaxy"])
    text=lib.read_text(encoding="utf-8-sig")
    for statement in ('libMapM_gv_mMGardensDragonStatue = UnitLastCreated();',
                      'libMapM_gv_mMGardensDragonUnit = libGame_gv_players[EventPlayerEffectUsedUnitOwner(c_effectPlayerCaster)].lv_activeVehicle;',
                      'UnitBehaviorSetDurationRemaining(libMapM_gv_mMGardensDragonStatue, "VehicleDragonTimedLife", lv_duration);'):
        check(statement in text,"Objective assignment changed")
    native_start=opening(stock,STOCK,2228175,lib.read_bytes())
    old_start=opening(wells,WELLS,2240899,lib.read_bytes())
    old=case(source,SOURCE,41810,635140,old_start)
    current={}
    for path in paths:
        h=digest(path.read_bytes())
        check(h in EXPECTED and h not in current,"Unknown or repeated stock reference")
        current[h]=case(path,h,BUILD,EXPECTED[h],native_start)
    check(current.keys()==EXPECTED.keys(),"Incomplete Dragon Shire cohort")
    active=[r for c in current.values() for r in c["records"] if r["cycle"]>1]
    hits={key:sum(r["tag"]==r["predictions"][key] for r in active) for key in active[0]["predictions"]}
    collisions=[]
    for (ha,a),(hb,b) in combinations(sorted(current.items()),2):
        for ra in a["records"][1:]:
            for rb in b["records"][1:]:
                if (ra["previous_dragon_tag"],ra["cycle"],ra["x"],ra["y"],ra["owner"],ra["upkeep"])==(
                    rb["previous_dragon_tag"],rb["cycle"],rb["x"],rb["y"],rb["owner"],rb["upkeep"]):
                    collisions.append(dict(recordings=[ha,hb],cycle=ra["cycle"],prior=ra["previous_dragon_tag"],
                                           observed=[ra["tag"],rb["tag"]]))
    heldout={}
    for h,c in sorted(current.items()):
        rows=[]
        for r in c["records"][1:]:
            candidates={tuple(v["tag"]) for kh,cc in current.items() if kh!=h for v in cc["records"]
                        if r["cycle"]==v["cycle"] and r["previous_dragon_tag"]==v["previous_dragon_tag"]}
            rows.append((len(candidates),tuple(r["tag"]) in candidates))
        heldout[h]=dict(later_cycles=len(rows),with_prior_matched_in_training=sum(n>0 for n,hit in rows),
                        exact_pair_seen_in_training=sum(hit for n,hit in rows))
    return dict(build=BUILD,root=ROOT,source=old,current_controls=[current[h] for h in sorted(current)],
                respawn_timing=timing,later_native_cycles=len(active),native_shortcut_matches=hits,
                oracle_slot_visible_generation_matches=sum(r["visible_generation_prediction_with_oracle_slot"]==r["tag"][1] for r in active),
                equal_prior_and_map_state_case_pairs=len(collisions),
                differing_tags_under_equal_prior_and_map_state=sum(x["observed"][0]!=x["observed"][1] for x in collisions),
                equal_prior_witnesses=collisions,leave_one_recording_out=heldout,
                fourth_cycle_command_references=source_references(source,known_ledger,old["records"][3]),
                source_later_four_target_tag=None,additional_complete_ten_pings=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("source","wells","stock","catalogs","known_ledger"):
        cli.add_argument(key,type=Path)
    cli.add_argument("controls",nargs=len(EXPECTED),type=Path)
    cli.add_argument("--out",type=Path,required=True)
    a=cli.parse_args()
    result=generate(a.source,a.wells,a.stock,a.catalogs,a.known_ledger,a.controls)
    a.out.write_bytes((json.dumps(result,indent=2)+"\n").encode())
