"""Rebuild sparse game ping inputs for TEN on the physical ordered historical Dragon Shire map."""

import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from build_gate_order_map import definition
from dragon_startup_births import predict
from encoders import encode_game_events as named_encode
from hero_camera_lifetimes import core_horizon, independent_histories, lobby_predictions, recorded_histories, reference_timers
from hero_revive_wire import GATE_MAP
from literal_inputs_98785 import CONTROLS as BASE_CONTROLS, CURRENT, check, digest, read_case
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events
from opening_birth_wire import FIELDS, model, target_protocol
from opening_inputs_98785 import MORE
from ping_cue_controls_98785 import shape
from predict_camp_captures import CONTROLS, SOURCE
from primary_hero_pings import fields, select_primary_pings
from convert_historical_pings import native_frame
from project_rank_targets import lifetime_ends
from protocol_loader import load_protocol
from repair_unit_tags import components, pack
from signed_game_input_map import MODEL_ROUTINES

ORDERED = "377ea28789362dc80c1a03023927321cc72934909170a1992a1d7c02111674d1"
UI = "b4de4a0a747098ea0537bef604cb751664f56e410e16659c5d363ee9c103b132"
OLD_SPARSE = "508fe29ab13ab7857790a571f897d1530f1147e5bddc570c26eb8a38adee01d3"
EXPECTED_REFS = set(BASE_CONTROLS) | set(MORE) | {
    "9d043256a861b99564b0ae5bd80da495a1141144d2f0b2c698bd194f403abce1",
    "b00e19355789b907882858a13b8fcf980f859088e5a07ed6f84c9ce0051def18",
    "23a579ac18ca28ef7db51ea7eaa54da0aec0259391bed59de99d90134025b5cb",
    "4b7533cf38861a0990586a1dfcbf03d87a5473cd4d05d7eb956021e0000e4f7d",
}


def bind_maps(gate,ordered,mechanics,ui,candidate_key=ORDERED):
    maps = {}
    for path, key in [(gate,GATE_MAP),(ordered,candidate_key)]:
        check(digest(path.read_bytes())==key,"Unexpected layout")
        with closing(MPQArchive(path)) as arc:
            parts={k:read_member(arc,k) for k in ("Objects","Regions","MapInfo","t3SyncHeightMap","MapScript.galaxy")}
        script=parts.pop("MapScript.galaxy")
        table,_=predict(parts["Objects"],parts["Regions"],script,mechanics.read_bytes())
        text=script.decode("utf-8-sig").replace("\r\n","\n")
        parts.update({sym:definition(text,kind,sym).encode() for kind,sym in MODEL_ROUTINES})
        install='libCore_gt_DataDeathTimes = TriggerCreate("gt_HistoricalRespawnTimes_Func");'
        init=definition(text,"bool","gt_InitializeMap_Func")
        check(init.count(install)==1 and init.count("libCore_gt_DataDeathTimes =")==1 and
              init.index(install)<init.index("TriggerExecute(libCore_gt_InitializeStormMod, true, true);"),
              "Historical death-time handler not installed at expected point")
        maps[key]=(parts,table)
    check(maps[GATE_MAP]==maps[candidate_key] and len(table)==172,"Physical opening or coordinate inputs diverge")
    ui_raw=ui.read_bytes()
    check(digest(ui_raw)==UI,"Unexpected current UI library")
    ui_text=ui_raw.decode("utf-8-sig").replace("\r\n","\n")
    listener=definition(ui_text,"bool","libUIUI_gt_PingListenForPlayerPing_Func")
    check(digest(listener.encode())=="9807785d0d0091c081d877afbc9c4d5b1ffe9f7c3338ba99eced2356e0ae2dae" and
          all(call in listener for call in ("EventPingUnit()","EventPingPoint()","EventPingOption()","EventPingedMinimap()"))
          and "TriggerAddEventPing(libUIUI_gt_PingListenForPlayerPing, c_playerAny);" in ui_text,
          "Current user ping listener differs")
    return {k:digest(v) for k,v in parts.items()}


def generate(source,gate,ordered,library_dir,old_references,controls,output,target_build=CURRENT,
             candidate_key=ORDERED,expected_refs=EXPECTED_REFS):
    mechanics=library_dir/"mapmechanicslib.galaxy"
    binding=bind_maps(gate,ordered,mechanics,library_dir/"uilib.galaxy",candidate_key)
    source_proto=load_protocol(41810)
    target=target_protocol()
    game,users,dims,_=read_case(source,SOURCE,source.stat().st_size,41810,source_proto)
    check(dims==(248,208) and len(users)==10,"Source map or users differ")
    with closing(MPQArchive(source)) as arc:
        tr=list(source_proto.decode_replay_tracker_events(arc.read_file("replay.tracker.events")))
        end=source_proto.decode_replay_header(arc.header["user_data_header"]["content"])["m_elapsedGameLoops"]
    placed,heroes,_=model(source,41810,source_proto,gate,mechanics)
    key=lambda e:(e["m_unitTagIndex"],e["m_unitTagRecycle"])
    starts={key(e):e for e in placed+heroes}
    old={key(e):e for e in tr if e["_eventid"]==1 and e["_gameloop"]<=82}
    check(starts.keys()==old.keys() and all(all(e[k]==old[p][k] for k in ("_gameloop",*FIELDS))
          for p,e in starts.items()),"Original tracker disagrees with opening allocation")
    timeline_by_tag=timeline(tr)
    placement_keys={key(e) for e in placed}
    ends=lifetime_ends(tr,placement_keys)
    cutoff=core_horizon(tr,end)
    # Each control is hashed and checked by reference_timers, independently of TEN.
    refs=[(old_references/f"cloud-candidate-{i}-41810.private.StormReplay",h) for i,h in enumerate(CONTROLS,3)]
    timers,_=reference_timers(refs)
    lives=independent_histories(lobby_predictions(source,41810),tr,timers,cutoff)
    actual=recorded_histories(tr)
    check(lives.keys()=={key(e) for e in heroes} and all(k in actual and h[:2]==actual[k][:2] and
          h[2]==[x for x in actual[k][2] if x[0]<=cutoff] for k,h in lives.items()),"Hero lives differ")
    supported=Counter()
    cohort=json.loads(controls.read_text(encoding="utf-8-sig"))
    refs_98785=[r for r in cohort if r["build"]==target_build]
    src,=[r for r in cohort if r["sha256"]==SOURCE and r["build"]==41810]
    check(src["message_pairs"]=={"unique_by_game_minus_message_loop":{"0":5,"1":28,"2":16},"unmatched":{}} and
          {r["sha256"] for r in refs_98785}==expected_refs and len(refs_98785)==len(expected_refs) and all(
          r["in_bounds"]==r["pings"] and r["seen_before_ping_by_shift"]["22"]==r["explicit"] for r in refs_98785),
          "Incomplete 98785 game-ping reference evidence")
    for case in refs_98785:
        supported.update(case["shape_counts"])
    source_pings=[(i,r) for i,r in enumerate(source_proto.decode_replay_game_events(game)) if r["_eventid"]==36]
    primary,phases=select_primary_pings([r for _,r in source_pings],lives,cutoff)
    selected={}
    claimed=Counter()
    withheld=Counter()
    frames=[]
    prev=0
    for n,(ordinal,e) in enumerate(source_pings):
        tick=e["_gameloop"]
        tag=e["m_unit"]
        pair=components(tag,18)
        p=e["m_point"]
        check(e["_userid"]["m_userId"] in users and all(0<=p[k]<v*4096 for k,v in zip(("x","y"),dims))
              and supported[shape(e)]>0,"Input outside 98785 observed form or historical geometry")
        if not tag:
            new_tag,kind=0,"no_explicit_unit"
        elif n in primary:
            new_tag,kind=primary[n],"opening_primary_hero"
        elif pair in placement_keys and 0<tick<ends.get(pair,float("inf")):
            state=at(timeline_by_tag[pair],tick)
            check(state is not None and state[0]<tick and state[3] and state[1]==starts[pair]["m_unitTypeName"].decode(),
                  "Placement lifetime differs")
            new_tag,kind=pack(*pair,22),"opening_placement"
        else:
            state=at(timeline_by_tag.get(pair,()),tick)
            withheld[state[1] if state else "unknown"]+=1
            continue
        claimed[kind]+=1
        selected[ordinal]=dict(e,m_unit=new_tag)
        frames.append(native_frame(e,new_tag,tick-prev))
        prev=tick
    rows=list(selected.values())
    raw=encode_game_events(frames)
    decoded=list(target.decode_replay_game_events(raw))
    expected=[fields(e,e["m_unit"]) for e in rows]
    check([fields(e,e["m_unit"]) for e in decoded]==expected and all(e["_eventid"]==36 for e in decoded) and
          sum(e["_bits"] for e in decoded)==len(raw)*8 and named_encode(rows,target)==raw and digest(raw)==OLD_SPARSE,
          "Current reader, encoders or independent earlier historical projection differ")
    ledger=json.dumps([[i,e["_gameloop"],36] for i,e in selected.items()],separators=(",",":")).encode()
    with TemporaryDirectory(dir=output.parent) as tmp:
        out=Path(tmp)/"stage"
        out.mkdir()
        (out/"game-inputs.private.bin").write_bytes(raw)
        (out/"ordinals.private.json").write_bytes(ledger)
        out.rename(output)
    return dict(build=target_build,source_sha256=SOURCE,ordered_map=candidate_key,gate_map=GATE_MAP,map_inputs=binding,
                ui_library_sha256=UI,timer_reference_sha256=list(CONTROLS),native_references=[r["sha256"] for r in refs_98785],
                source_pings=len(source_pings),projected=len(selected),categories=dict(claimed),hero_phases=dict(phases),
                withheld=dict(withheld),cue_rows_projected=0,sparse_bytes=len(raw),sparse_sha256=digest(raw),
                ledger_bytes=len(ledger),ledger_sha256=digest(ledger),live_target_simulation_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","gate","ordered","library_dir","old_references","controls","output"):
        cli.add_argument(name,type=Path)
    print(json.dumps(generate(**vars(cli.parse_args())),indent=2))
