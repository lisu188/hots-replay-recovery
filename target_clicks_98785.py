"""Reconstruct source clicks on opening unit generations in the two 98785 TEN map candidates."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_gate_order_map import definition
from check_roster import model as roster_model
from dragon_startup_births import BIRTH, MECHANICS_SHA, predict
from dragon_vehicle_cycles import activation_owners, timer_evidence, vehicle_cycles
from encoders import encode_game_events as named_encode
from first_tier_inputs_98785 import ABATHUR, CATALOGS
from hero_camera_lifetimes import core_horizon, independent_histories, recorded_histories, timers
from hero_revive_wire import GATE_MAP, source_curve, team_slots
from literal_inputs_98785 import CONTROLS, CURRENT, DRAGON, DRAGON_PACKAGE, ROOT_KEY, check, digest, native_row, pinned, read_case
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import compare as compare_births, opening_observations, target_protocol
from opening_inputs_98785 import MORE
from point_sessions_98785 import MAPS, HEAD65, strip
from predict_camp_captures import SOURCE
from repair_unit_tags import components
from signed_game_input_map import MODEL_ROUTINES
from unit_click_inputs import ID, clicks, generate as historical_clicks

BASE="803a6d2ea8f66b8eaa2777aa9ccf4678abceaa61934da2e5064c4e31c3c79cab"
LEDGER="ac9bc72fba1ec46957c78e7364bcd9a35c8992fc0f085cb161a7a1a3bc9ccf1f"
SHARED="mods/heroesdata.stormmod/base.stormdata/gamedata/unitdata.xml"
STOCK_UNITS="mods/heroesmapmods/battlegroundmapmods/dragonshire.stormmod/base.stormdata/gamedata/unitdata.xml"
TABLES={SHARED:(188555,"e313828c13bf3b053abd3d58e5d78da72b111202977f0873617eefbfadc61bd5"),
        STOCK_UNITS:(1462,"871c23230d951d1fd7bf61e57b51cf0d3e0e275c85a00a3bcd794223d9cf4217")}
TEN_HEROES={"Hero"+h for h in ("Abathur","Anubarak","Barbarian","FaerieDragon","Greymane","Kaelthas","Nova","Tyrande")}


def definitions(shared,hero_dir,hero_manifest,types):
    rows={}
    for path,(size,h) in TABLES.items():
        root=ET.fromstring(pinned(shared/path,size,h))
        rows[path]=sorted(types & {n.get("id") for n in root.findall("CUnit")})
    for path,data in json.loads(pinned(hero_manifest,5119,CATALOGS)).items():
        if "/gamedata/heroes/" not in path:continue
        meta=data[str(CURRENT)]
        root=ET.fromstring(pinned(hero_dir/path,meta["bytes"],meta["sha256"]))
        rows[path]=sorted(types & {n.get("id") for n in root.findall("CUnit")})
    active={n for path,hits in rows.items() if path!=STOCK_UNITS for n in hits}
    check(active==types,"Missing current unit declaration in applicable shared or hero catalog")
    return dict(direct_declarations=rows,applicable_unit_types=len(active),
                stock_dragon_override_types=len(rows[STOCK_UNITS]))


def map_binding(gate,nest,cocktail,mechanics,curve,stock_curve):
    lib=mechanics.read_bytes()
    check(digest(lib)==MECHANICS_SHA,"Different current MapMechanics")
    members=("Objects","Regions","MapScript.galaxy","MapInfo",r"Base.StormData\GameData\UnitData.xml")
    parent_data=None
    before_model=None
    results={}
    historical=source_curve(curve)
    expected_edits={level:seconds for level,seconds in historical.items() if stock_curve[level]!=seconds}
    for path in (gate,nest,cocktail):
        size=path.stat().st_size
        h=digest(path.read_bytes())
        check((path==gate and h==GATE_MAP) or (path!=gate and MAPS.get(h)==size),"Unexpected map")
        with closing(MPQArchive(path)) as arc:
            data={n:read_member(arc,n) for n in members}
        script=data["MapScript.galaxy"].decode("utf-8-sig").replace("\r\n","\n")
        use={n:data[n] for n in members if n!="MapScript.galaxy"}
        use.update({symbol:definition(script,kind,symbol).encode() for kind,symbol in MODEL_ROUTINES})
        table,receipt=predict(data["Objects"],data["Regions"],data["MapScript.galaxy"],lib)
        if parent_data is None:parent_data,before_model=use,table
        check(use==parent_data and table==before_model and len(table)==172,"Different opening or respawn inputs")
        initializer=definition(script,"bool","gt_InitializeMap_Func")
        install='libCore_gt_DataDeathTimes = TriggerCreate("gt_HistoricalRespawnTimes_Func");'
        dispatch="TriggerExecute(libCore_gt_InitializeStormMod, true, true);"
        callback=use["gt_HistoricalRespawnTimes_Func"].decode()
        edits=re.findall(r"libCore_gv_bALDeathTimes\[(\d+)\] = (\d+)\.0;",callback)
        check(initializer.count(install)==initializer.count(dispatch)==1 and
              initializer.index(install)<initializer.index(dispatch) and
              initializer.count("libCore_gt_DataDeathTimes =")==1 and
              "bool result = libCore_gt_DataDeathTimes_Func(testConds, runActions);" in callback and
              "if (result && runActions)" in callback and "return result;" in callback and
              len(edits)==len(expected_edits) and {int(k):int(v) for k,v in edits}==expected_edits,
              "Different death-time override or initialization order")
        results[h]=dict(authored=receipt["authored"],scripted=receipt["scripted"])
    check(set(results)=={GATE_MAP,*MAPS},"Map set differs")
    return dict(maps=results,identical_inputs={k:digest(v) for k,v in parent_data.items()},mechanics_sha256=MECHANICS_SHA)


def current_case(args,build=CURRENT,additional_dragon_controls=()):
    path,h,size,stock,mechanics,stock_curve= args
    target=target_protocol()
    game,_,_,map_id=read_case(path,h,size,build,target)
    with closing(MPQArchive(path)) as arc:
        wire=arc.read_file("replay.tracker.events")
        slots=target.decode_replay_initdata(arc.read_file("replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        end=target.decode_replay_header(arc.header["user_data_header"]["content"])["m_elapsedGameLoops"]
    tracker=list(target.decode_replay_tracker_events(wire))
    states=timeline(tracker)
    clicks_by_type=Counter()
    status=Counter()
    words=Counter()
    numbytes=0
    for _,previous,r,frame in clicks(target,game):
        word=r["m_unitTag"]
        words[word]+=1
        tick=r["_gameloop"]
        st=at(states.get(components(word,22),()),tick)
        if st is None:status["untracked_at_click"]+=1
        elif st[0]==tick:status["transition"]+=1
        elif not st[3]:status["after_death"]+=1
        else:
            clicks_by_type[st[1]]+=1
            status["prior_live"]+=1
        check(native_encode([native_row(r,previous,target)])==frame,"Current enclosing click differs")
        numbytes+=len(frame)
    score={w:sum(n for v,n in words.items() if components(v,w) in states) for w in range(1,32)}
    best=[w for w,n in score.items() if n==max(score.values())]
    check(0 not in words and score[22]==words.total() and best==[22],"Current tag split is not uniquely witnessed")
    placed,opened,retired=opening_observations(wire,target)
    who={i:s["m_hero"] for i,s in enumerate(slots,1) if s.get("m_hero")}
    teams=[[i for i in who if slots[i-1]["m_teamId"]==t] for t in (0,1)]
    pred=roster_model(who,teams,len(placed))
    observed={tuple(r[v] for v in ("_gameloop","m_unitTagIndex","m_unitTagRecycle","m_controlPlayerId",
                                   "m_upkeepPlayerId","m_unitTypeName")) for r,*_ in opened}
    lives=recorded_histories(tracker)
    cutoff=core_horizon(tracker,end)
    life_ok=Counter()
    life_different=Counter()
    for (index,gen),(player,unit,life) in lives.items():
        if unit.decode() not in TEN_HEROES:continue
        proposal=[(life[0][0],index,gen,player,player,unit)]
        calc=independent_histories(proposal,tracker,stock_curve,cutoff)[index,gen][2]
        seen=[row for row in life if row[0]<=cutoff]
        (life_ok if calc==seen else life_different)[unit.decode()]+=1
    details=dict(sha256=h,bytes=size,clicks=words.total(),enclosing_click_bytes=numbytes,
                 tag_split=best[0],click_status=dict(status),opening_units=len(placed),postzero_births_through_82=len(opened),
                 retirements_through_82=len(retired),ordinary_hero_predictions=len(pred),
                 ordinary_hero_predictions_matched=sum(row in observed for row in pred),
                 exact_ordinary_lives=dict(life_ok),different_ordinary_lives=dict(life_different))
    if h==DRAGON or h in additional_dragon_controls:
        check(map_id==DRAGON_PACKAGE,"Native Dragon map differs")
        pinned(stock,2228175,DRAGON_PACKAGE)
        with closing(MPQArchive(stock)) as arc:
            parts=[read_member(arc,n) for n in ("Objects","Regions","MapScript.galaxy")]
        birth_rows,_=predict(*parts,mechanics.read_bytes())
        model_units=[dict(_eventid=1,_event=BIRTH,_gameloop=0,**v) for v in birth_rows]
        exact,_=compare_births(model_units,placed,wire,target)
        check(exact["predicted"]==exact["ordered_exact_frames"]==len(placed)==170,"Stock Dragon opening differs")
        dragon,=[r for r in model_units if r["m_unitTypeName"]==b"VehicleDragon"]
        by_player={p:(slot-1)//5+1 for p,slot in team_slots(path,target).items()}
        cycles=vehicle_cycles(tracker,(dragon["m_x"],dragon["m_y"]),by_player,end)
        check(cycles[0].tag==(dragon["m_unitTagIndex"],dragon["m_unitTagRecycle"]) and
              cycles[0].activated is not None and not activation_owners(cycles,tracker,build)["different"],
              "Placed stock Dragon or ownership transition differs")
        details["stock_dragon_placement_births"]=exact
        details["stock_dragon_activations"]=sum(c.activated is not None for c in cycles)
    return details,clicks_by_type


def join(baseline,rows,output):
    check(not output.exists(),"Choose a fresh destination")
    target=target_protocol()
    raw=pinned(baseline/"game-inputs.private.bin",166468,BASE)
    ledger=json.loads(pinned(baseline/"ordinals.private.json",310876,LEDGER))
    parent={}
    for (index,tick,kind),r in zip(ledger,target.decode_replay_game_events(raw),strict=True):
        check(index not in parent and [tick,kind]==[r["_gameloop"],r["_eventid"]] and kind!=ID,"Invalid click parent")
        parent[index]=strip(r)
    check(len(parent)==18907 and list(parent)==sorted(parent) and not parent.keys()&rows.keys(),"Unexpected overlap")
    merged={**parent,**{i:strip(r) for i,r in rows.items()}}
    order=sorted(merged)
    events=[merged[i] for i in order]
    packed=named_encode(events,target)
    native=[native_row(r,events[j-1]["_gameloop"] if j else 0,target) for j,r in enumerate(events)]
    check(native_encode(native)==packed and [f.event for f in iter_game_events(packed)]==native and
          [strip(r) for r in target.decode_replay_game_events(packed)]==events,"Target codecs differ")
    check(named_encode([merged[i] for i in order if i in parent],target)==raw and
          order[:33]==list(range(33)) and order[33]>33 and digest(packed[:701])==HEAD65,"Parent or opening changed")
    ledger_wire=json.dumps([[i,merged[i]["_gameloop"],merged[i]["_eventid"]] for i in order],
                           separators=(",",":")).encode()
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(packed)
        (stage/"ordinals.private.json").write_bytes(ledger_wire)
        stage.rename(output)
    return dict(parent_rows=len(parent),parent_sha256=BASE,overlap=0,new_clicks=len(rows),projected_inputs=len(order),
                omitted_inputs=104257-len(order),game_bytes=len(packed),game_sha256=digest(packed),
                ledger_bytes=len(ledger_wire),ledger_sha256=digest(ledger_wire),continuous_game_rows=33,continuous_loop=65)


def generate(source,gate,nest,cocktail,stock,library_dir,curve,shared,hero_dir,hero_manifest,
             baseline,controls,extra,output,jobs):
    check(not output.exists(),"Choose a fresh destination")
    mechanics=library_dir/"mapmechanicslib.galaxy"
    stock_curve=timers(library_dir/"heroeslib.galaxy",library_dir/"gamelib.galaxy")
    binding=map_binding(gate,nest,cocktail,mechanics,curve,stock_curve)
    native_vehicle_timer=timer_evidence(mechanics,library_dir/"mapmechanicslib_h.galaxy")
    selected,sparse,old=historical_clicks(source,gate,mechanics,curve)
    types=set(old["accepted_types"])
    catalogs=definitions(shared,hero_dir,hero_manifest,types)
    files=[(controls/(h+".StormReplay"),h,n) for h,n in sorted(CONTROLS.items())]
    files.extend((extra/(h+".private.StormReplay"),h,n) for h,n in sorted({**MORE,ABATHUR:971815}.items()))
    cases=[(*f,stock,mechanics,stock_curve) for f in files]
    if jobs==1:
        results=list(map(current_case,cases))
    else:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            results=list(pool.map(current_case,cases))
    refs=[r for r,_ in results]
    check(sum(r["postzero_births_through_82"]==10 and r["retirements_through_82"]==0 and
              r["ordinary_hero_predictions_matched"]==10 for r in refs)>=2,"No repeated unperturbed native opening")
    observed=sum((t for _,t in results),Counter())
    return dict(target_build=CURRENT,target_root_key=ROOT_KEY,source_sha256=SOURCE,map_inputs=binding,
                catalogs=catalogs,native_dragon_timer=native_vehicle_timer,controls=refs,
                physical_current_clicks=sum(r["clicks"] for r in refs),
                physical_current_click_bytes=sum(r["enclosing_click_bytes"] for r in refs),
                current_prior_live_clicks_by_projected_type={u:observed[u] for u in sorted(types)},
                source_clicks=old["source"]["frames"],source_projection=old["categories"],
                projected_by_type=old["accepted_types"],standalone_click_bytes=len(sparse),
                standalone_click_sha256=digest(sparse),game=join(baseline,selected,output),verified_target_sync_records=0,
                conditions=["target opening placement order and TEN's ordinary ten-hero allocation",
                            "historical player-death inputs and respawn timing for selected hero lives",
                            "same placement lifetime, ownership and first Dragon Knight activation"],
                live_target_simulation_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ("source","gate","nest","cocktail","stock","library_dir","curve","shared","hero_dir","hero_manifest",
              "baseline","controls","extra","output"):
        cli.add_argument(k,type=Path)
    cli.add_argument("--jobs",type=int,choices=(1,2,3,4),default=1)
    print(json.dumps(generate(**vars(cli.parse_args())),indent=2))
