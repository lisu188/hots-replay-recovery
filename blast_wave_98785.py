"""Verify the Blast map's wave inputs and solve a conditional unit-pool ordering test."""

import argparse
from collections import defaultdict
from contextlib import closing
from functools import lru_cache
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from dragon_lane_roles import tag
from first_wave_98785 import analyze_recording
from literal_inputs_98785 import DRAGON, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from unit_generation_evidence import BLOCKER_TYPES
from unit_slot_pool import UnitSlotPool
from verify_signed_tracker import frames
from wave_birth_shapes_98785 import FINAL_MAP, FIRST, info, shape
from wave_tracker_98785 import tracker


BLAST = "7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79"
PARTIAL = "d61bdc39dcd255614372eec841a8ad19ac6b4924e3bab8be5e5b35ba30268fc5"
TEMPLATES = "305a61bde95c441fb3f58ec5be50fd98a2e08126fe67b2662bbf48b5151e6999"
TALENT = "GreymaneGilneanCocktailConcentratedBlast"
GAME = "Base.StormData\\GameData\\"


def minimum_batches(slots):
    """Partition distinct visible slots into the fewest noncrossing decreasing blocks."""
    check(len(slots) == len(set(slots)), "A gate blocker's first generation can retire only once")

    @lru_cache(None)
    def solve(i, end):
        if i == end:
            return ()
        best = ((i,),) + solve(i + 1, end)
        # If k is the next pop from i's batch, all intervening pops come from
        # younger batches that finish before k. The suffix may then resume i's batch.
        for k in range(i + 1, end):
            if slots[k] < slots[i]:
                middle, suffix = solve(i + 1, k), solve(k, end)
                candidate = ((i,) + suffix[0],) + middle + suffix[1:]
                if len(candidate) < len(best):
                    best = candidate
        return best

    return solve(0, len(slots))


def replay_plan(slots, blocks):
    if not slots:
        return
    pool = UnitSlotPool()
    initial = [pool.allocate() for _ in range(max(slots) + 1)]
    first = {block[0]: block for block in blocks}
    for ordinal, slot in enumerate(slots):
        if ordinal in first:
            batch = [slots[j] for j in first[ordinal]]
            check(batch == sorted(batch, reverse=True), "Invalid stable reverse-order batch")
            for index in batch:
                pool.retire(initial[index])
            pool.drain()
        check(pool.allocate() == (slot, 2), "Witness fails the published pool model")


def ordering(path, fingerprint, build):
    wave, removed, earlier, meta = analyze_recording(path, fingerprint, build)
    blockers = dict(removed)
    initial = [s for s,g in earlier if s in blockers]
    check(initial == sorted(blockers) and all(blockers[s] == 1 for s in initial),
          "Blockers were not recorded in ascending initial slot order")
    reused = [(i, s, meta["wave_start"] + delay) for i, (_,delay,_,(s,g)) in enumerate(wave)
              if s in blockers and g == 2]
    slots = [s for i,s,loop in reused]
    blocks = minimum_batches(slots)
    replay_plan(slots, blocks)
    runs = 1 + sum(a < b for a,b in zip(slots, slots[1:]))
    result = dict(recorded_wave_units=len(wave), first_birth=list(wave[0][3]),
                  gate_reuses=len(slots), precompleted_descending_batches_minimum=runs,
                  interleaved_descending_batches_minimum=len(blocks),
                  complete_abstract_pool_witness_verified=True,
                  visible_wave_ordinals_for_each_witness_batch=[[reused[j][0] for j in b] for b in blocks])
    if build == 98785:
        start = meta["wave_start"]
        check([r[3] for r in wave[:6]] == [(i,1) for i in range(184,190)] and
              all(r[1] == 0 for r in wave[:6]) and [r[0] for r in reused] == list(range(6,42)),
              "Unexpected transition after six clean slots")
        window = reused[-1][2] - start + 1
        check(len(blocks) > window, "Single descending batch per loop still feasible")
        result.update(last_clean_loop=start, last_gate_reuse_loop=reused[-1][2],
                      inclusive_post_clean_loop_labels=window, single_post_clean_batch_per_loop_fits=False)
    return result


def map_inputs(parent, child):
    pinned(parent,2220850,FINAL_MAP)
    pinned(child,2226033,BLAST)
    def read(path):
        with closing(MPQArchive(path)) as arc:
            names=arc.read_file("(listfile)").decode("ascii").splitlines()
            check(len(names)==len(set(names))==73,"Different map directory")
            return {k:read_member(arc,k) for k in names}
    old, new = read(parent), read(child)
    changed = {
        GAME+"ButtonData.xml": {("CButton",TALENT+"Talent")},
        GAME+"TalentData.xml": {("CTalent",TALENT)},
        GAME+"ValidatorData.xml": {("CValidatorPlayerTalent","TEN41810GreymaneOwnsConcentratedBlast"),
                                   ("CValidatorCombine","TEN41810GreymaneConcentratedBlastActive")},
        GAME+"EffectData.xml": {("CEffectDamage","GreymaneGilneanCocktail"+s) for s in ("Damage","SpreadDamage")},
        GAME+"HeroData.xml": {("CHero","Greymane")},
    }
    labels = r"enUS.StormData\LocalizedData\GameStrings.txt"
    check(old.keys()==new.keys() and {k for k in old if old[k]!=new[k]}==set(changed)|{labels},
          "Unlisted changed map member")
    def records(data):
        groups=defaultdict(list)
        for node in ET.fromstring(data):
            node.tail=None
            groups[(node.tag,node.get("id"))].append(ET.tostring(node))
        return groups
    for name, admitted in changed.items():
        a,b = records(old[name]), records(new[name])
        check({k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}==admitted,"Unlisted catalog change")
    wave_members = ["DocumentHeader","DocumentInfo","MapInfo","Objects","Regions","MapScript.galaxy",
                    GAME+"UnitData.xml","t3SyncHeightMap"]
    return dict(parent_sha256=FINAL_MAP, candidate_sha256=BLAST, equal_content_members=67,
                equal_wave_input_sha256={k:digest(new[k]) for k in wave_members})


def run(parent, child, source, control, model, prior):
    maps = map_inputs(parent,child)
    target=target_protocol()
    projection=json.loads(pinned(model,31365,FIRST))["field_projection"]
    partial=pinned(prior/"through-first-unknown.partial.private.bin",19229,PARTIAL)
    templates=json.loads(pinned(prior/"wave-templates.private.json",9111,TEMPLATES))
    old_events,raw,_=tracker(source,SOURCE,635140,41810,load_protocol(41810))
    pinned(control,1454835,DRAGON)
    expected=[]
    for r in projection:
        i, tick = r["source_ordinal"],r["loop"]
        event,prev,off,size=old_events[i]
        fields = (r["unit_type"].encode(),r["control_player"],r["upkeep_player"],r["x"],r["y"])
        check(event["_gameloop"]==tick and info(event)==fields, "Independent projection differs from source")
        s=shape(tick-prev,*fields)
        check(s.fill(*tag(event))==raw[off:off+size],"Original wire differs")
        expected.append(dict(ordinal=i,loop=tick,preceding_tracker_loop=prev,
                             prefix=s.prefix.hex(),between=s.between.hex(),suffix=s.suffix.hex()))
    check(len(expected)==42 and expected==templates, "Changed birth shapes")
    boundary=bytes.fromhex(expected[0]["prefix"])
    check(len(boundary)==10 and partial.endswith(boundary),"Wrong first missing field")
    prior_events=[e for e,*_ in frames(partial[:-len(boundary)],target)]
    check(len(prior_events)==349 and prior_events[-1]["_gameloop"]==690,"Different previous record boundary")
    born=[(tag(e),e["m_unitTypeName"]) for e in prior_events if e["_eventid"] in (1,6)]
    original=[(tag(e),e["m_unitTypeName"]) for e,*_ in old_events if e["_gameloop"]<=690 and e["_eventid"] in (1,6)]
    check([k for k,t in born]==[(i,1) for i in range(182)] and original==born+[((182,1),b"KaelthasArcaneBarrierItem")],
          "Candidate/source pre-wave allocations differ from recorded boundary")
    check([(e["_gameloop"],tag(e)) for e,*_ in old_events if e["_gameloop"]<=690 and
           e.get("m_unitTypeName")==b"KaelthasArcaneBarrierItem"]
          ==[(355,(182,1))], "Source item birth changed")
    blockers=[tag(e) for e in prior_events if e.get("m_unitTypeName") in BLOCKER_TYPES]
    deaths=[tag(e) for e in prior_events if e["_eventid"]==2 and e["_gameloop"]==610]
    check(len(blockers)==len(deaths)==54 and set(blockers)==set(deaths), "Different projected blocker state")
    rewards=[e["_gameloop"] for e,*_ in old_events if e.get("m_eventName")==b"TalentChosen" and
             any(k["m_value"]==TALENT.encode() for k in e["m_stringData"])]
    check(len(rewards)==2 and min(rewards)>699,"Blast reward near first wave")
    first=old_events[328][0]
    frame=shape(1,*info(first))
    target_case=frame.fill(182,1)
    end=frames(partial[:-10]+target_case,target)[-1][0]
    check(end["_gameloop"]==691 and tag(end)==(182,1) and info(end)==info(first),"Conditional decode failed")
    return dict(target_build=98785, map_inputs=maps, original_blast_reward_loops=rewards,
                unchanged_conditional_tracker=dict(full_records=349,partial_bytes=len(partial),sha256=digest(partial),
                    templates_bytes=9111,templates_sha256=TEMPLATES,regular_wave_templates=42),
                pre_wave=dict(projected_visible_births=len(born),source_visible_births=len(original),
                              removed_gate_blockers=len(blockers),source_only_item_loop=355,
                              clean_tag_if_only_projected_births_and_empty_ready=[182,1],
                              clean_tag_if_source_high_water_and_empty_ready=[183,1],
                              projected_clean_example_frame_sha256=digest(target_case)),
                source_retirement_hypothesis=ordering(source,SOURCE,41810),
                dragon_98785_retirement_hypothesis=ordering(control,DRAGON,98785),
                new_complete_tracker_frames=0, verified_target_first_footman_tag=None)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("parent","child","source","control","model","prior"):
        parser.add_argument(arg,type=Path)
    print(json.dumps(run(**vars(parser.parse_args())),indent=2))
