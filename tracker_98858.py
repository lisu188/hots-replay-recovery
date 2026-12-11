"""Re-encode the conditional TEN tracker prefix and test allocation shortcuts on 98858 Dragon Shire."""
import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from build_gate_order_map import definition
from encoders import encode_tracker_events
from footman_domain_98785 import controls as first_footman, template, witness
from literal_inputs_98785 import check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import BUILD, ROOT, EXPECTED
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from unit_generation_evidence import BLOCKER_TYPES
from verify_historical_wave_clock import HOOK, function
from verify_signed_tracker import frames
from wave_birth_shapes_98785 import FINAL_MAP, info, shape
from wave_tracker_98785 import START, TIMER
from well_resources_98785 import WELLS

PARENT = "acfb5db557417be9a3ed71ae9b409ff49dd899906ede889b0cfac2604ae2bfad"
ANCHOR = "d17a9e8cd0d540ed03d91b2d50f6aeb8a7efaf04f7ca7a6aead465c1a642a9d6"
PREFIX = "5561ee2827766bf6be4793adf2df06e8c4fa4b40ed45523debe6bf95c20f43b6"


def map_inputs(ordered,wells):
    pinned(ordered,2220850,FINAL_MAP)
    pinned(wells,2240899,WELLS)
    with closing(MPQArchive(ordered)) as a, closing(MPQArchive(wells)) as b:
        same = {}
        for key in ("MapInfo","Objects","Regions"):
            raw = read_member(a,key)
            check(raw==read_member(b,key),"Historical wave geometry changed")
            same[key] = digest(raw)
        scripts=[read_member(arc,"MapScript.galaxy").decode("ascii").replace("\r\n","\n") for arc in (a,b)]
        for fn,ret in (("gf_RemoveGateBlockersInOrder","void"),("gf_HistoricalMinionSpawnMinion","void"),
                       ("gt_HistoricalMinionWave_Func","bool"),(HOOK,"bool")):
            parts=[definition(s,ret,fn) for s in scripts]
            check(parts[0] == parts[1],"Historical wave function changed")
            same[fn] = digest(parts[0].encode())
        check("Wait(4.9375, c_timeGame);" in function(scripts[1],HOOK),"Wave delay changed")
        route = "\n".join("    "+s for s in (f"TriggerEnable({START}, false);",
                           f'{START} = TriggerCreate("{HOOK}");', f"TriggerAddEventTimer({START}, {TIMER});"))
        check(all(s.count(route)==1 for s in scripts),"Wave timer registration changed")
        same["wave_timer_registration"]=digest(route.encode())
        for arc in (a,b):
            units=ET.fromstring(read_member(arc,r"Base.StormData\GameData\UnitData.xml"))
            check(not any(n.get("id") in {*(s.decode() for s in BLOCKER_TYPES),"PATHINGBLOCKER","FootmanMinion"}
                          for n in units),"Map introduces a blocker or soldier definition")
    return same


def native(path, identity, p, wanted_kinds):
    with closing(MPQArchive(path)) as arc:
        head=p.decode_replay_header(arc.header["user_data_header"]["content"])
        check(head["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Wrong native root")
        wire=read_member(arc,"replay.tracker.events")
    result=first_footman((path,identity,BUILD,EXPECTED[identity]))
    counts=Counter()
    births=Counter()
    ranges={}
    for r,prev,off,n in frames(wire,p):
        kind=r["_eventid"]
        if kind in wanted_kinds:
            check(encode_tracker_events([{**r,"_gameloop":r["_gameloop"]-prev}],p)==wire[off:off+n],
                  "Physical native tracker frame differs")
            counts[kind]+=1
        if kind==1:
            name=r["m_unitTypeName"].decode()
            if name=="FootmanMinion" or "ghoul" in name.lower():
                slot,g=r["m_unitTagIndex"],r["m_unitTagRecycle"]
                check(shape(r["_gameloop"]-prev,*info(r)).fill(slot,g)==wire[off:off+n],"Independent birth differs")
                births[name]+=1
                ranges.setdefault(name,{"min_slot":slot,"max_slot":slot,"min_generation":g,"max_generation":g})
                box=ranges[name]
                box.update(min_slot=min(box["min_slot"],slot),max_slot=max(box["max_slot"],slot),
                           min_generation=min(box["min_generation"],g),max_generation=max(box["max_generation"],g))
    result.update(matched_native_tracker_types=dict(sorted(counts.items())),matched_births=births,tag_ranges=ranges)
    return result


def generate(source,parent,anchor,ordered,wells,replays):
    p=target_protocol()
    pinned(source,635140,SOURCE)
    geometry=map_inputs(ordered,wells)
    old=load_protocol(41810)
    with closing(MPQArchive(source)) as arc:
        original=frames(read_member(arc,"replay.tracker.events"),old)
    parent_data=pinned(parent,18753,PARENT)
    tail=pinned(anchor,466,ANCHOR)
    primary=frames(parent_data,p)
    check(len(primary)==338 and primary[-1][0]["_gameloop"]==610,"Different inherited opening")
    initial=[r for r,*_ in primary]
    original_rows=[r for r,*_ in original[317:328]]
    check(original_rows[0]["_gameloop"]==682 and all(r["_gameloop"]==690 for r in original_rows[1:]),
          "Different source schedule")
    suffix=[dict(r,_gameloop=r["_gameloop"]+610) for r,*_ in frames(tail,p)]
    check(original_rows==suffix,"Original award or roster upgrades differ from candidate projection")
    wells_in_source={(r["m_unitTagIndex"],r["m_unitTagRecycle"]) for r,*_ in original if r["_eventid"]==1
                    and r["_gameloop"]==0 and r["m_unitTypeName"] in (b"TownMoonwellL2",b"TownMoonwellL3")}
    first_well_loss=min(r["_gameloop"] for r,*_ in original if r["_eventid"]==2
                        and (r["m_unitTagIndex"],r["m_unitTagRecycle"]) in wells_in_source)
    check(len(wells_in_source)==12 and first_well_loss>691,"Unexpected early well death")
    wire=encode_tracker_events(initial+original_rows,p)
    check(wire==parent_data+tail and digest(wire)==PREFIX,"Tracker prefix reconstruction differs")
    rows=[r for r,*_ in frames(wire,p)]
    check(len(rows)==349 and rows[-1]["_gameloop"]==690,"Incomplete conditional tracker")
    source_template=template(source)
    first=original[328][0]
    check(info(first)==(b"FootmanMinion",12,12,191,100),"Different first soldier")
    births={r["m_unitTagIndex"] for r in rows if r["_eventid"] in (1,6)}
    blockers={r["m_unitTagIndex"] for r in rows if r.get("m_unitTypeName") in BLOCKER_TYPES}
    retired={r["m_unitTagIndex"] for r in rows if r["_eventid"]==2}
    check(births==set(range(182)) and retired==blockers and len(blockers)==54,"Different conditional occupancy")
    possibilities=[]
    for i in sorted(blockers|{182}):
        generation=1 if i==182 else 2
        witness(blockers,i,182,generation)
        possibilities.append(source_template.fill(i,generation))
    check(len(set(possibilities))==55 and {len(v) for v in possibilities}=={45},"Incomplete counterexamples")
    wanted=Counter(r["_eventid"] for r in rows)
    cases={}
    for path in replays:
        h=digest(path.read_bytes())
        check(h in EXPECTED and h not in cases,"Unknown or repeated control")
        cases[h]=native(path,h,p,set(wanted))
    check(cases.keys()==EXPECTED.keys(),"Incomplete Dragon Shire cohort")
    seen={k for case in cases.values() for k in case["matched_native_tracker_types"]}
    check(set(wanted)==seen,"Missing physical native tracker type")
    report=dict(build=BUILD,root=ROOT,source_sha256=SOURCE,map_sha256=WELLS,map_checks=geometry,
                conditional_records=len(rows),conditional_bytes=len(wire),conditional_sha256=digest(wire),
                last_loop=690,conditional_counts=wanted,parent_338_sha256=PARENT,
                source_suffix_ordinals=[317,327],source_suffix_sha256=ANCHOR,source_first_well_death=first_well_loss,
                source_first_soldier_ordinal=328,first_soldier_loop=691,first_soldier_fixed_payload=["FootmanMinion",12,12,191,100],
                source_first_tag=[first["m_unitTagIndex"],first["m_unitTagRecycle"]],
                conditional_alive_opening_slots=len(births)-len(retired),conditional_removed_blockers=len(retired),
                alternative_frames_with_no_hidden_allocations=len(possibilities),conditional_next_frame_prefix_bytes=len(source_template.prefix),
                prior_startup_model_build=98348,target_first_tag=None,verified_target_sync_records=0,
                controls=[cases[h] for h in sorted(cases)])
    return wire,report


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ("source","parent","anchor","ordered","wells"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("replays",nargs=5,type=Path)
    cli.add_argument("--private-output",type=Path,required=True)
    cli.add_argument("--report",type=Path,required=True)
    a=cli.parse_args()
    wire,report=generate(a.source,a.parent,a.anchor,a.ordered,a.wells,a.replays)
    with a.private_output.open("xb") as f:
        f.write(wire)
    a.report.write_bytes((json.dumps(report,indent=2)+"\n").encode())
