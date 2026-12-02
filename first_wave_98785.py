"""Compare tag-independent wave fields and test allocation hypotheses on physical Dragon Shire replays."""

import argparse
from contextlib import closing
import json
from pathlib import Path

from blocker_drain_order import forbidden
from dragon_lane_roles import REGULAR, TEMPLATES, layouts, physical, tag, template_reference
from encoders import encode_tracker_events
from first_sound_timing import verify_manifest
from literal_inputs_98785 import CURRENT, DRAGON, DRAGON_PACKAGE, ROOT_KEY, check, digest, pinned, read_case
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import MAP, SOURCE
from protocol_loader import load_protocol
from unit_generation_evidence import BLOCKER_TYPES
from unit_slot_pool import UnitSlotPool
from verify_historical_wave_clock import HOOK, START, function
from verify_signed_tracker import frames

PACKAGE="0aecf5c80bce7b34581e0ba4665cd5cbfb76910d9f7bd3f546ef253efa1e4d35"
OLDER_COHORT="06f774268fe56fdf269c5ae0c9dbd72a37990c1ba4a6a42f6a3ea6e994e55ada"


def verify_layout(candidate,historic):
    pinned(candidate,2206738,PACKAGE)
    pinned(historic,2129774,MAP)
    with closing(MPQArchive(candidate)) as dest, closing(MPQArchive(historic)) as source:
        objects=read_member(dest,"Objects")
        check(objects==read_member(source,"Objects"),"Historical Objects member differs")
        raw=read_member(dest,"MapScript.galaxy")
    text=raw.decode("ascii")
    clock=function(text,HOOK)
    wave=function(text,"gt_HistoricalMinionWave_Func")
    check("Wait(4.9375, c_timeGame);" in clock and "libCore_gv_bALMinionWaveInterval = 30.0625;" in clock and
          'TriggerCreate("gt_HistoricalMinionWave_Func")' in clock and
          f"return {START}_Func(testConds, runActions);" in clock and
          f'{START} = TriggerCreate("{HOOK}");' in text and
          "const fixed lv_offsetChangePerGroup = 1.875;" in wave and
          "gf_HistoricalMinionSpawnMinion(lp_lane, lp_owner, lv_minionType, lv_spawnPoint);" in wave and
          "Wait(0.0625, c_timeGame);" in wave,"Historical wave clock or group dispatch differs")
    return dict(map_sha256=PACKAGE,map_bytes=2206738,objects_bytes=len(objects),objects_sha256=digest(objects),
                script_bytes=len(raw),script_sha256=digest(raw))


def analyze_recording(path,h,build):
    p=load_protocol(41810) if build==41810 else target_protocol()
    _,_,_,map_id=read_case(path,h,path.stat().st_size,build,p)
    check(map_id==(MAP if build==41810 else DRAGON_PACKAGE),"Unexpected Dragon Shire map")
    with closing(MPQArchive(path)) as arc:
        tracker=arc.read_file("replay.tracker.events")
    allframes=frames(tracker,p)
    gate,=[r["_gameloop"] for r,*_ in allframes if r.get("m_eventName")==b"GatesOpen"]
    start=gate+(81 if build==41810 else 2)
    blockers={tag(r) for r,*_ in allframes if r.get("m_unitTypeName") in BLOCKER_TYPES and r["_gameloop"]==0}
    removed=[tag(r) for r,*_ in allframes if r["_eventid"]==2 and r["_gameloop"]==gate and tag(r) in blockers]
    check(len(set(removed))==len(removed)==len(blockers)==54 and all(g==1 for i,g in removed),"Different blockers")
    older=[tag(r) for r,*_ in allframes if r["_eventid"] in (1,6) and r["_gameloop"]<start]
    by_slot={i:n for n,(i,g) in enumerate(removed)}
    before=max(i for i,g in older)
    wave=[]
    between=[]
    for i,(r,prev,off,size) in enumerate(allframes):
        tick=r["_gameloop"]
        if tick>start+8:break
        if tick<start:continue
        encoded=encode_tracker_events([{**r,"_gameloop":tick-prev}],p)
        check(encoded==tracker[off:off+size],"Original physical tracker frame differs")
        if r["_eventid"]==1 and r["m_unitTypeName"].decode() in REGULAR:
            wave.append((i,tick-start,physical(r),tag(r)))
        else:
            unit=r.get("m_unitTypeName")
            between.append(dict(ordinal=i,loop=tick,type=unit.decode() if unit is not None else r["_event"]))
    check(len(wave)==42 and len(set(w[3] for w in wave))==42,"Incomplete birth set")
    ranks=[by_slot.get(index) if gen==2 else None for _,_,_,(index,gen) in wave]
    seq=[w[3] for w in wave]
    meta=dict(build=build,replay_bytes=path.stat().st_size,sha256=h,gate_loop=gate,wave_start=start,
              first_six_tags=seq[:6],tags_reusing_blockers=sum(i in by_slot for i,g in seq),
              generation_two_blocker_reuses=sum(r is not None for r in ranks),first_forbidden=forbidden(ranks),
              previous_visible_high_water=before,
              first_six_next_clean_tags=seq[:6]==[(i,1) for i in range(before+1,before+7)],
              interleaved_other_events=between)
    return wave,removed,older,meta


def held_out_alternatives(blockers,occupied):
    # Keep one fixed reverse-index active traversal for both retirement passes. Withhold a
    # different blocker from the first pass, then let it retire in the second pass before
    # the wave. Both order-preserving drains execute before the next allocation.
    high=max(i for i,g in occupied)
    candidates=set()
    for delayed in blockers:
        pool=UnitSlotPool()
        slots=[pool.allocate() for _ in range(high+1)]
        for i,g in sorted(blockers,reverse=True):
            if (i,g)!=delayed:pool.retire(slots[i])
        pool.drain()
        pool.retire(slots[delayed[0]])
        pool.drain()
        first=pool.allocate()
        check(first==(delayed[0],2),"Counterfactual model disagrees")
        candidates.add(first)
    check(len(candidates)==54,"Alternative schedules collapsed")
    return len(candidates)


def generate(manifest,old_receipt,original_map,stock_map,custom_map,current):
    old=json.loads(pinned(old_receipt,7101,OLDER_COHORT))
    samples={r["sha256"]:r for r in old["cases"]}
    paths={h:(Path(s),b) for s,h,b in verify_manifest(json.loads(manifest.read_bytes()))}
    check(len(samples)==19 and set(samples)<=paths.keys(),"Missing reference set")
    meta=verify_layout(custom_map,original_map)
    cohort={h:analyze_recording(paths[h][0],h,paths[h][1]) for h in sorted(samples)}
    for h,(rows,dead,prior,result) in cohort.items():
        check(result["generation_two_blocker_reuses"]==samples[h]["eligible_generation_two_wave_units"] and
              result["first_forbidden"]==samples[h]["first_forbidden_subsequence"],"Older control audit diverged")
    pinned(current,1454835,DRAGON)
    cohort[DRAGON]=analyze_recording(current,DRAGON,CURRENT)
    templates={}
    for build,package in ((41810,original_map),(98348,stock_map)):
        lane,_=layouts(package,build)
        name=TEMPLATES[build]
        rows,anchors=template_reference(paths[name][0],build,lane)
        check(anchors["groups"]==anchors["lead_at_floored_map_projection"]==18,"Changed geometry")
        templates[build]=[(delta,sig) for delta,lane_no,rank,sig in rows]
    for wave,dead,prior,result in cohort.values():
        template=templates[41810 if result["build"]==41810 else 98348]
        result["predicted_loop_type_team_order"]=sum((delta,sig[:3])==(d,s[:3])
                                                     for (_,delta,sig,_),(d,s) in zip(wave,template,strict=True))
        result["predicted_complete_non_tag_fields"]=sum((delta,sig)==(d,s)
                                                       for (_,delta,sig,_),(d,s) in zip(wave,template,strict=True))
        check(result["predicted_loop_type_team_order"]==42,"Different regular first-wave group order")
    source,source_deaths,seen,ten=cohort[SOURCE]
    historical=[rows for rows,dead,_,r in cohort.values() if r["build"]==41810]
    check(all(dead==source_deaths for rows,dead,_,r in cohort.values() if r["build"]==41810),
          "Old ordered gate deaths differ")
    per_slot=[len({w[i][3] for w in historical}) for i in range(42)]
    source_candidates=held_out_alternatives(source_deaths,seen)
    wanted=[dict(source_ordinal=ordinal,loop=ten["wave_start"]+delta,unit_type=signature[0],
                 control_player=signature[1],upkeep_player=signature[2],x=signature[3],y=signature[4])
            for (ordinal,_,_,_),(delta,signature) in zip(source,templates[41810],strict=True)]
    actual_current=cohort[DRAGON][0]
    exact_current=sum((delta,sig)==(d,s) for (_,delta,sig,_),(d,s) in zip(actual_current,templates[41810],strict=True))
    check(ten["predicted_complete_non_tag_fields"]==42 and source[0][0]==328 and source[-1][0]==370 and
          all(n>1 for n in per_slot),"Unexpected first-wave frontier")
    return dict(target_build=CURRENT,target_root_key=ROOT_KEY,package=meta,
                field_projection=wanted,complete_non_tag_shapes_in_ten=42,
                same_historical_relative_shapes_in_native_current=exact_current,
                distinct_tags_by_wave_position_in_four_historical_recordings=per_slot,
                old_identical_ordered_gate_deaths=54,
                ordinary_pool_first_reuse_alternatives_given_unobserved_eligibility=source_candidates,
                model_assumptions=["recovered 98348 ordinary pool semantics","initially allocated generation-one blocker slots",
                    "two pre-wave drains","unobserved per-slot eligibility","no interleaved allocations in this counterexample"],
                controls=[row[3] for row in cohort.values()],target_wave_tags_established=0,
                first_unresolved_source_tracker_ordinal=328,first_unresolved_loop=691,verified_target_sync_records=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("manifest","old_receipt","original_map","stock_map","custom_map","current"):
        cli.add_argument(key,type=Path)
    print(json.dumps(generate(**vars(cli.parse_args())),indent=2))
