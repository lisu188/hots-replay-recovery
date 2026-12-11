"""Rebuild source-bound TEN clicks with target map, roster, lifetime and physical type witnesses."""
import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

from build_gate_order_map import definition
from click_controls_98858 import BUILD, ROOT, LIBS, catalog_files
from dragon_startup_births import MECHANICS_SHA, predict
from dragon_vehicle_cycles import timer_evidence
from encoders import encode_game_events as named_encode
from hero_camera_lifetimes import timers
from hero_revive_wire import GATE_MAP, source_curve
from literal_inputs_98785 import check, digest, native_row, pinned
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_unit_tags import components
from signed_game_input_map import MODEL_ROUTINES
from unit_click_inputs import ID, generate as historical_clicks
from well_resources_98785 import WELLS

CONTROL_RECEIPT="00d262b81b1e6c29a851f4ba999d10cc4fdec63aed5f0635bef9794498dafd03"
WELL_TYPES={"TownMoonwellL2","TownMoonwellL3"}


def map_binding(gate,wells,mechanics,curve,stock_curve):
    pinned(gate,2149576,GATE_MAP)
    pinned(wells,2240899,WELLS)
    lib=mechanics.read_bytes()
    check(digest(lib)==MECHANICS_SHA,"Different MapMechanics")
    previous=None
    before_model=None
    tables=[]
    for path in (gate,wells):
        with closing(MPQArchive(path)) as arc:
            data={n:read_member(arc,n) for n in ("Objects","Regions","MapInfo","MapScript.galaxy")}
            units=ET.fromstring(read_member(arc,r"Base.StormData\GameData\UnitData.xml"))
        nodes={(n.tag,n.get("id")):n for n in units}
        check(len(nodes)==len(units),"Duplicate local table key")
        tables.append(nodes)
        script=data["MapScript.galaxy"].decode("utf-8-sig").replace("\r\n","\n")
        fields={n:data[n] for n in ("Objects","Regions","MapInfo")}
        fields.update({name:definition(script,kind,name).encode() for kind,name in MODEL_ROUTINES})
        table,_=predict(data["Objects"],data["Regions"],data["MapScript.galaxy"],lib)
        if previous is not None:
            check(previous==fields and table==before_model,"Opening placement, order or life routines differ")
        else:
            previous,before_model=fields,table
        init=definition(script,"bool","gt_InitializeMap_Func")
        install='libCore_gt_DataDeathTimes = TriggerCreate("gt_HistoricalRespawnTimes_Func");'
        start='TriggerExecute(libCore_gt_InitializeStormMod, true, true);'
        check(init.count(install)==init.count(start)==1 and init.index(install)<init.index(start)
              and init.count("libCore_gt_DataDeathTimes =")==1,"Respawn initialization differs")
    before,after=tables
    changed={k for k in before.keys()|after.keys() if k not in before or k not in after
             or ET.tostring(before[k]).strip()!=ET.tostring(after[k]).strip()}
    check(changed=={("CUnit",name) for name in WELL_TYPES},"Unexpected UnitData changes")
    for name in WELL_TYPES:
        changes=[(v.tag,v.attrib) for v in after["CUnit",name]]
        check(changes==[("FlagArray",{"index":"Invulnerable","value":"0"}),
                        ("BehaviorArray",{"index":"3","removed":"1"}),("BehaviorArray",{"index":"4","removed":"1"})],
              "Unexpected well override")
    callback=previous["gt_HistoricalRespawnTimes_Func"].decode()
    edits=re.findall(r"libCore_gv_bALDeathTimes\[(\d+)\] = (\d+)\.0;",callback)
    expected={level:seconds for level,seconds in source_curve(curve).items() if stock_curve[level]!=seconds}
    check(len(edits)==len(expected) and {int(k):int(v) for k,v in edits}==expected and
          "bool result = libCore_gt_DataDeathTimes_Func(testConds, runActions);" in callback and
          "if (result && runActions)" in callback and "return result;" in callback,"Different historical respawn curve")
    check(len(before_model)==172,"Different initial object count")
    return dict(map_sha256=WELLS,predicted_placements=len(before_model),map_and_routine_hashes={k:digest(v) for k,v in previous.items()},
                changed_unit_types=sorted(WELL_TYPES))


def generate(source,gate,wells,curve,catalogs,control_receipt,output):
    check(not output.exists(),"Use a fresh output directory")
    files=catalog_files(catalogs)
    lib=files[LIBS+"/mapmechanicslib.galaxy"]
    stock_curve=timers(files[LIBS+"/heroeslib.galaxy"],files[LIBS+"/gamelib.galaxy"])
    timer_evidence(lib,files[LIBS+"/mapmechanicslib_h.galaxy"])
    binding=map_binding(gate,wells,lib,curve,stock_curve)
    control=json.loads(control_receipt.read_bytes())
    check(digest(control_receipt.read_bytes())==CONTROL_RECEIPT and (control["build"],control["root"])==(BUILD,ROOT),
          "Different native witness cohort")
    cases=control["controls"]
    check(sum(r["ordinary_hero_predictions_matched"]==10 and r["postzero_births_through_82"]==10 and
              not r["retirements_through_82"] for r in cases)>=2,"No repeated unperturbed native roster")
    check(sum(r.get("stock_dragon_placement_births",{}).get("ordered_exact_frames",0)==170 for r in cases)==5,
          "Insufficient physical placement controls")
    lives,conflicts=Counter(),Counter()
    for r in cases:
        lives.update(r["exact_ordinary_lives"])
        conflicts.update(r["different_ordinary_lives"])
    declared=set()
    for name,path in files.items():
        if name.endswith(".xml") and "/heroesmapmods/" not in name:
            declared.update(n.get("id") for n in ET.fromstring(path.read_bytes()).findall("CUnit"))
    candidates,_,old=historical_clicks(source,gate,lib,curve)
    with closing(MPQArchive(source)) as arc:
        changes=timeline(load_protocol(41810).decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    projected={}
    accepted,dropped=Counter(),Counter()
    for i,r in candidates.items():
        tick=r["_gameloop"]
        state=at(changes[components(r["m_unitTag"],22)],tick)
        check(state and state[0]<tick and state[3] and r["_eventid"]==ID,"Unbound source lifetime")
        name=state[1]
        check(name in declared,"No current declaration")
        if not control["prior_live_by_type"].get(name) or (name.startswith("Hero") and (not lives[name] or conflicts[name])):
            dropped[name]+=1
            continue
        accepted[name]+=1
        projected[i]=r
    check(dict(accepted+dropped)==old["accepted_types"] and len(candidates)==1702,"Different source candidates")
    p=target_protocol()
    events=list(projected.values())
    native=[native_row(r,events[i-1]["_gameloop"] if i else 0,p) for i,r in enumerate(events)]
    wire=named_encode(events,p)
    check(wire==native_encode(native) and [frame.event for frame in iter_game_events(wire)]==native and
          [strip(r) for r in p.decode_replay_game_events(wire)]==[strip(r) for r in events],"Different encoded clicks")
    ledger=json.dumps([[i,r["_gameloop"],r["_eventid"]] for i,r in projected.items()],separators=(",",":")).encode()
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(ledger)
        stage.rename(output)
    return dict(build=BUILD,root=ROOT,source_sha256=SOURCE,map=binding,physical_evidence_sha256=CONTROL_RECEIPT,
                source_clicks=old["source"]["frames"],source_candidates=len(candidates),
                projected_inputs=len(projected),retained_by_unit=dict(sorted(accepted.items())),
                withheld_candidates_by_unit=dict(sorted(dropped.items())),wire_bytes=len(wire),wire_sha256=digest(wire),
                ledger_sha256=digest(ledger),source_cutoff=old["cutoff"],target_sync_verified=0,
                conditional_assumptions=["TEN opening allocation","TEN player deaths and historically modeled respawn timing",
                                         "TEN object lifetimes, ownership and first Dragon Knight activation"])


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("source","gate","wells","curve","catalogs","controls","output"):
        cli.add_argument(key,type=Path)
    cli.add_argument("--report",type=Path,required=True)
    a=cli.parse_args()
    receipt=generate(a.source,a.gate,a.wells,a.curve,a.catalogs,a.controls,a.output)
    a.report.write_bytes((json.dumps(receipt,indent=2)+"\n").encode())
