"""Re-evaluate TEN's visible startup, group assignments and wave shape on the well candidate."""

import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from blast_wave_98785 import BLAST, run as blast_wave
from dispatch_group_source import player_groups, predict as assign_groups
from dragon_startup_births import predict
from encoders import encode_tracker_events
from first_sync_dispatch_98785 import participants, summarize_rows
from hero_camera_lifetimes import lobby_predictions
from hero_revive_wire import GATE_MAP, starts, team_slots
from literal_inputs_98785 import check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import BIRTH, compare, opening_observations, target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from unit_slot_pool import UnitSlotPool
from verify_historical_wave_clock import GAME, HOOK, function


WELL = "3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e"
CODE = "MapScript.galaxy"
UNITS = r"Base.StormData\GameData\UnitData.xml"
REMOVED = "libGame_gt_TownTownHallKilledMoonwellSearch"
WELLS = {"TownMoonwellL2", "TownMoonwellL3"}


def members(path):
    with closing(MPQArchive(path)) as arc:
        names = read_member(arc, "(listfile)").decode("ascii").splitlines()
        return {k: read_member(arc,k) for k in names}


def evaluate(gate, blast, well, source, mechanics, library, ordered, dragon, projection, tracker_pieces, game_stream):
    pinned(blast,2226033,BLAST)
    pinned(well,2240899,WELL)
    pinned(source,635140,SOURCE)
    check(digest(gate.read_bytes()) == GATE_MAP, "Unexpected gate map")
    old, new = members(blast), members(well)
    check(old.keys() == new.keys() and len(old) == 73 and {n for n in old if old[n] != new[n]} == {UNITS,CODE},
          "Unexpected map changes")
    line = ("    " + REMOVED + "_Init();\r\n").encode()
    check(old[CODE].count(line) == 1 and old[CODE].replace(line,b"") == new[CODE], "Additional script changes")
    stock = pinned(library,1179642,GAME).decode("utf-8-sig")
    callback = function(stock,REMOVED + "_Func")
    init = stock.split("void " + REMOVED + "_Init () {",1)[1].split("}",1)[0].strip()
    check(init.splitlines()[0].strip() == f'{REMOVED} = TriggerCreate("{REMOVED}_Func");'
          and init.splitlines()[1].strip() == f"TriggerAddEventUnitDied({REMOVED}, null);" and len(init.splitlines()) == 2
          and "lv_structureType == libGame_ge_TownStructureTypes_TownHall" in callback
          and callback.count("UnitKill(") == 2, "Changed removed-registration semantics")
    # Compare every original override, including old annotations, and enumerate only new records.
    before_xml, after_xml = ET.fromstring(old[UNITS]), ET.fromstring(new[UNITS])
    a = [ET.tostring(node).strip() for node in before_xml]
    b = [ET.tostring(node).strip() for node in after_xml]
    check(all(raw in b for raw in a) and list(x for x in b if x in a) == a, "Prior unit records changed")
    added = [node for node in after_xml if ET.tostring(node).strip() not in a]
    check(len(added)==2 and {node.get("id") for node in added} == WELLS and all(node.tag == "CUnit" for node in added),
          "Unexpected added unit records")
    affected = sorted({f.tag for node in added for f in node})
    check(set(affected) == {"FlagArray","BehaviorArray"}, "Unexpected type of unit change")
    proto = load_protocol(41810)
    target = target_protocol()
    with closing(MPQArchive(source)) as arc:
        raw = read_member(arc,"replay.tracker.events")
        controls, setup, spectators = participants(arc,proto)
        original_inputs,_ = summarize_rows(read_member(arc,"replay.game.events"),proto,"source")
    startup, primary, _ = opening_observations(raw,proto)
    base = members(gate)
    check(all(base[k] == new[k] for k in ("MapInfo","Objects")), "Cannot use the physical historical spawn/group records")
    points,_ = starts(gate,41810)
    slots = team_slots(source,proto)
    roles = lobby_predictions(source,41810)
    baseline = None
    for package in (old,new):
        births, info = predict(package["Objects"],package["Regions"],package[CODE],mechanics.read_bytes())
        pool = UnitSlotPool()
        placed = []
        for r in births:
            check(pool.allocate() == (r["m_unitTagIndex"],r["m_unitTagRecycle"]), "Visible startup pool disagreement")
            placed.append(dict(_eventid=1,_event=BIRTH,_gameloop=0,**r))
        heroes = []
        for tick,_,_,owner,upkeep,unit in roles:
            index,generation = pool.allocate()
            x,y = points[slots[owner]]
            heroes.append(dict(_eventid=1,_event=BIRTH,_gameloop=tick,m_unitTagIndex=index,m_unitTagRecycle=generation,
                               m_unitTypeName=unit,m_controlPlayerId=owner,m_upkeepPlayerId=upkeep,m_x=x,m_y=y))
        if baseline is not None:
            check((placed,heroes,info) == baseline, "Candidate's named allocations changed")
        baseline = (placed,heroes,info)
    startup_witness,_ = compare(placed,startup,raw,target)
    hero_witness,_ = compare(heroes,primary,raw,target)
    check(startup_witness["ordered_exact_frames"] == len(placed) == 172 and hero_witness["ordered_exact_frames"] == len(heroes) == 10,
          "Physical TEN births differ from the model")
    groups = assign_groups(player_groups(gate,41810),controls)
    check(not spectators and {u:g for u,_,g in groups} == setup and len(groups)==10, "Group assignment disagrees with TEN setup")
    inputs, n = summarize_rows(game_stream.read_bytes(),target,"target")
    check(n == 671 and len(inputs)==30 and [r[:3] for r in inputs] == [r[:3] for r in original_inputs], "Unexpected first 64-loop inputs")
    dispatch = [(tick,kind,16 if user==16 else setup[user]) for tick,kind,user,body in inputs]
    events = list(proto.decode_replay_tracker_events(raw))
    types = {(e["m_unitTagIndex"],e["m_unitTagRecycle"]): e["m_unitTypeName"].decode() for e in events if e["_eventid"] in (1,6)}
    deaths = [(e["_gameloop"], types.get((e["m_unitTagIndex"],e["m_unitTagRecycle"]))) for e in events if e["_eventid"]==2]
    deaths_before_wave = Counter(name for loop,name in deaths if loop<691)
    hall_first = min(t for t,name in deaths if name and name.startswith("TownTownHall"))
    check(hall_first>699 and all(name and "Blocker" in name for name in deaths_before_wave) and sum(deaths_before_wave.values())==54,
          "Unexpected pre-wave deaths")
    original_script, candidate_script = (p[CODE].decode("ascii") for p in (old,new))
    function_head = "void gf_HistoricalGameInitTriggers () {"
    original_init = original_script.split(function_head,1)[1].split("\n}",1)[0].splitlines()
    candidate_init = candidate_script.split(function_head,1)[1].split("\n}",1)[0].splitlines()
    original_calls = [s.strip() for s in original_init if s.strip().endswith("_Init();")]
    candidate_calls = [s.strip() for s in candidate_init if s.strip().endswith("_Init();")]
    removed_call = REMOVED + "_Init();"
    index = original_calls.index(removed_call)
    check(len(original_calls)==175 and index==102 and original_calls[:index]+original_calls[index+1:] == candidate_calls
          and candidate_calls[index] == "libGame_gt_HeroMount_Init();", "Unexpected named trigger initializer ordering")
    routines = {k: digest(function(candidate_script,k).encode()) for k in (HOOK, "gt_HistoricalMinionWave_Func")}
    check(all(function(original_script,k)==function(candidate_script,k) for k in routines), "Wave dispatch bodies differ")
    wave = blast_wave(ordered,blast,source,dragon,projection,tracker_pieces)
    pre = wave["pre_wave"]
    check(pre["projected_visible_births"] == len(placed+heroes) == 182 and pre["removed_gate_blockers"] == 54, "Wave model differs")
    return dict(map_sha256=WELL,parent_sha256=BLAST,original_ten_sha256=SOURCE,unchanged_map_members=71,
                startup=dict(authored=info["authored"],scripted=info["scripted"],startup_frames=startup_witness,
                             primary_heroes=hero_witness,visible_wells=dict(Counter(r["m_unitTypeName"].decode() for r in placed
                             if r["m_unitTypeName"].decode() in WELLS)),first_slot=0,last_slot=181,
                             sparse_named_birth_sha256=digest(encode_tracker_events(placed+heroes,target))),
                group_dispatch=dict(physical_setup_participants=len(groups),recorded_inputs=len(dispatch),through_loop=64,
                                    prefix_bytes=n,group_assignment_trace_sha256=digest(json.dumps(dispatch,separators=(",",":")).encode())),
                structural_wave=dict(regular_templates=wave["unchanged_conditional_tracker"]["regular_wave_templates"],
                                     first_spawn_loop=691,pre_wave_visible_model=pre["projected_visible_births"],
                                     source_visible=pre["source_visible_births"],source_pre_wave_death_types=dict(deaths_before_wave),
                                     projected_first_tag_verified=False,identical_wave_callback_sha256=routines),
                changed_runtime_dependencies=dict(removed_trigger_objects=1,removed_unit_death_subscriptions=1,
                      removed_routine=REMOVED,changed_well_fields=affected,earliest_source_town_hall_death=hall_first,
                      removed_ordinal_one_based=index+1,parent_named_init_calls=len(original_calls),
                      candidate_named_init_calls=len(candidate_calls),following_named_init_calls=len(candidate_calls)-index,
                      subsequent_trigger_handle_values_verified=False,native_allocator_state_verified=False),
                new_game_stream=False,verified_target_sync_records=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("gate","blast","well","source","mechanics","library","ordered","dragon","projection","tracker_pieces","game_stream"):
        parser.add_argument(k,type=Path)
    print(json.dumps(evaluate(**vars(parser.parse_args())),indent=2))
