"""Verify Sonya's unit-targeted Seismic Slam orders and independently bound target snapshots."""

import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from literal_inputs_98785 import CURRENT, ROOT_KEY, check, digest, native_row, pinned
from encoders import encode_game_events
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames
from sonya_spear_98785 import NATIVE, MAP, SLAM, catalog
from unit_issues_98785 import (CONTROLS, GATE_MAP, HEROES, MODEL_ROUTINES, OWNER_FIELDS, SOURCE, allowed,
    OwnerHistory, building_geometry, components, definition, delete_zero_bit, gather, hero_geometry,
    history, identity, lifetime_ends, pack, parse_objects, source_curve, terrain, town_lifetimes)

REFS="fb50ae9f26a006cce989a85264df9bb6aee2a34162d4e0f7ad9f2c2bd74404d8"


def observe(path, h, size, build):
    p=load_protocol(41810) if build==41810 else target_protocol()
    pinned(path,size,h)
    with closing(MPQArchive(path)) as arc:
        header=p.decode_replay_header(arc.header["user_data_header"]["content"])
        check(header["m_version"]["m_build"]==header["m_version"]["m_baseBuild"]==header["m_dataBuildNum"]==build and
              (build!=CURRENT or header["m_ngdpRootKey"]["m_data"].hex()==ROOT_KEY),"Replay identity differs")
        raw=read_member(arc,"replay.game.events")
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        lobby=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    setup,heroes,_=history(tr)
    active={u:party for u,(_,party) in setup.items() if heroes.get(party,(None,None))[1]=="HeroBarbarian"}
    sides={i:s["m_teamId"] for i,s in enumerate(lobby,1) if s["m_control"]==2 and not s["m_observe"]}|{11:0,12:1}
    states=timeline(tr); owners=OwnerHistory(tr)
    held=defaultdict(set); by_type=Counter(); other=Counter(); rejected=Counter()
    gen_deaths=defaultdict(list)
    for r in tr:
        if r["_eventid"]==2:
            gen_deaths[r["m_unitTagIndex"],r["m_unitTagRecycle"]].append((r["_gameloop"],r["m_killerPlayerId"],r["m_killerUnitTagIndex"],r["m_killerUnitTagRecycle"]))
    accepted={}; credit=[]; inputs=defaultdict(list); flags=Counter(); other_abilities=Counter()
    shift=18 if build==41810 else 22
    want=261 if build!=98348 else 263
    for i,(r,prev,physical) in enumerate(iter_frames(p,raw)):
        u=r["_userid"]["m_userId"]; tick=r["_gameloop"]; eid=r["_eventid"]
        if u in active and eid==29:
            raise ValueError("Unmodeled control-group event for Sonya")
        if u in active and eid==28:
            check(r["m_controlGroupId"]==10,"Different selection bank")
            d=r["m_delta"]; held[u]=set(remove_items(sorted(held[u]),d["m_removeMask"]))|set(d["m_addUnitTags"])
        if eid in (27,28,29,104,105):inputs[u].append((tick,i))
        if eid!=27 or not r["m_abil"]:continue
        ab=r["m_abil"]; shape,=r["m_data"]
        if ab["m_abilLink"]!=want:
            if u in active and shape=="TargetUnit":other_abilities[ab["m_abilLink"]]+=1
            continue
        if u not in active:
            other[(heroes.get(setup.get(u,(0,0))[1],(0,"unknown"))[1],shape)]+=1
            continue
        check(shape=="TargetUnit" and ab["m_abilCmdIndex"]==0 and ab["m_abilCmdData"] is None and
              all(r.get(k) is None for k in ("m_vector","m_otherUnit","m_unitGroup")) and r["m_sequence"] is not None,
              "Unexpected Slam input")
        check(encode_physical(p,r,prev)==physical,"Source frame does not reproduce")
        if build!=41810:check(native_encode([native_row(r,prev,p)])==physical,"Native frame does not reproduce")
        snap=r["m_data"]["TargetUnit"]; flags[r["m_cmdFlags"],snap["m_targetUnitFlags"],snap["m_timer"]]+=1
        actor=next(iter(held[u]),0)
        actor_key=components(actor,shift)
        live=at(states.get(actor_key,()),tick)
        if len(held[u])!=1 or not live or live[0]>=tick or live[1:]!=("HeroBarbarian",active[u],True):
            rejected["selected_actor"]+=1;continue
        dest=identity(tick,snap["m_tag"],states,owners,shift)
        if not dest or dest[2]!=tuple(snap[k] for k in OWNER_FIELDS):
            rejected["target_lifetime_or_owner"]+=1;continue
        key,name,(control,upkeep)=dest
        if sides.get(control)==sides[active[u]]:
            rejected["own_or_allied_target"]+=1;continue
        by_type[name]+=1; accepted[i]=(name,actor_key,active[u])
        for death,player,idx,gen in gen_deaths[key]:
            if (player,idx,gen)==(active[u],*actor_key) and tick<=death<=tick+16:credit.append((i,tick,u,death))
    kills=0
    for i,tick,u,death in credit:
        following=bisect_left(inputs[u],(tick,i+1))
        if following==len(inputs[u]) or inputs[u][following][0]>death:kills+=1
    return accepted,dict(build=build,replay_sha256=h,sonyas_count=len(active),target_types=dict(sorted(by_type.items())),
                         direct_generation_kill_within_16_without_intervening_input=kills,
                         rejected=dict(rejected),other_heroes={str(k):v for k,v in sorted(other.items())},
                         other_primary_sonya_typed_unit_links=dict(other_abilities),
                         signatures={str(k):v for k,v in sorted(flags.items())})


def build(source,historical,stock,units,package,gate,mechanics,curve,references,control,negatives,output):
    route=catalog(historical,stock,package)
    old_card=next(x for x in json.loads(historical.read_bytes()) if x["id"]=="Barbarian")["abilities"]["Barbarian"]
    old=next(x for x in old_card if x["id"]==SLAM)
    check((old["shortcut"],old["manaCost"],old["cooldown"])==("W",25,1),"Historical cost differs")
    xml=ET.fromstring(stock.read_bytes())
    ab=xml.find(f"CAbilEffectTarget[@id='{SLAM}']")
    check(ab.find("Cost/Vital[@index='Energy']").get("value")=="25" and ab.find("Cost/Cooldown").get("TimeUse")=="1"
          and ab.find("Range").get("value")=="2.25" and set(ab.find("TargetFilters").get("value").split(";")[1].split(","))==
          {"Player","Ally","Missile","Item","Stasis","Dead","Hidden","Invulnerable"},"Target cost or filter differs")
    ux=ET.fromstring(pinned(units,188555,"e313828c13bf3b053abd3d58e5d78da72b111202977f0873617eefbfadc61bd5"))
    well=ux.find("CUnit[@id='TownMoonwellL2']")
    check(well.find("FlagArray[@index='Invulnerable']").get("value")=="1" and
          all(well.find(f"BehaviorArray[@Link='{k}']") is not None for k in ("StructureInvulnerability","PermaInvulnerable")),
          "Fountain vulnerability differs")
    ref=json.loads(pinned(references,9911,REFS))
    check(digest(gate.read_bytes())==GATE_MAP,"Unknown historical layout")
    with closing(MPQArchive(gate)) as original, closing(MPQArchive(package)) as target:
        for n,h in ref["bindings"].items():
            check(digest(read_member(original,n))==digest(read_member(target,n))==h,"Placement or terrain override differs")
        scripts=[read_member(a,"MapScript.galaxy").decode() for a in (original,target)]
        for typ,symbol in MODEL_ROUTINES:
            check(definition(scripts[0],typ,symbol)==definition(scripts[1],typ,symbol),"Changed target lifetime model")
        check(SLAM.encode() not in read_member(target,"MapScript.galaxy"),"Map script changes Slam")
        for n in read_member(target,"(listfile)").decode().splitlines():
            if n.lower().startswith("base.stormdata\\gamedata\\") and n.lower().endswith(".xml"):
                check(not any(r.get("id") in {"TownMoonwellL2","TownTownHallL2","StormBaseTownStructure","PermaInvulnerable",
                          "StructureInvulnerability"} for r in ET.fromstring(read_member(target,n))),"Map overrides town behavior")
        names={pl.unit_type for pl in parse_objects(read_member(original,"Objects")) if allowed(pl.unit_type)}
    original_rows,src=observe(source,SOURCE,635140,41810)
    native_rows,native=observe(control,NATIVE,1339241,CURRENT)
    no=[]
    paths={digest(path.read_bytes()):path for path in negatives}
    check(len(paths)==len(negatives)==3 and paths.keys()==CONTROLS.keys(),"Wrong comparative controls")
    for h,size in sorted(CONTROLS.items()):
        _,r=observe(paths[h],h,size,CURRENT)
        check(r["sonyas_count"]==0 and not r["other_heroes"],"Slam candidate occurs on unrelated hero")
        no.append(r)
    check(src["signatures"]=={str((0x200100,111,0)):182} and native["signatures"]=={str((0x100100,111,0)):182}
          and not any(r["other_primary_sonya_typed_unit_links"] or r["other_heroes"] for r in (src,native))
          and all(r["direct_generation_kill_within_16_without_intervening_input"] for r in (src,native))
          and all(delete_zero_bit(0x200100,b)==0x100100 for b in range(9,15)),"Unexpected cross-build signature or role")
    p,tr,states,owners,all_rows,peers,old_links,old_reverse,selected,spells=gather(source,SOURCE,635140,41810)
    targets=ref["references"]
    fixed_points=building_geometry(source,41810,p,gate,mechanics,tr,names)
    ends=lifetime_ends(tr,fixed_points)
    heroes,cut=hero_geometry(source,41810,p,gate,mechanics,tr,source_curve(curve))
    town_lifetimes(fixed_points,tr,ends,cut)
    plane=terrain(gate)
    reject=Counter(); accepted=Counter(); projected=[]; ledger=[]
    all_names=set(native["target_types"])
    check("HeroKaelthas" in all_names and native["target_types"].get("TownTownHallL2",0)>0,"Missing native roles")
    for i,r,prev,physical,_ in all_rows:
        if i not in original_rows:continue
        snap=r["m_data"]["TargetUnit"];tick=r["_gameloop"];key=components(snap["m_tag"],18)
        if tick>cut:reject["after_core"]+=1;continue
        if key in fixed_points and 0<tick<ends.get(key,cut+1):
            name,xyz,owner=fixed_points[key];group="structure"
        elif key in heroes:
            name,owner,ind,ori=heroes[key];life=at(ind,tick)
            if not life or life!=at(ori,tick) or life[0]>=tick or not life[1]:
                reject["hero_lifetime"]+=1;continue
            other={pos for who,points in peers[key,tick].items() if who!=r["_userid"]["m_userId"] for pos in points}
            if len(other)!=1:reject["missing_peer_xyz"]+=1;continue
            xyz,=other;x,y,z=xyz
            if not 0<=x<(plane.width-1)*4096 or not 0<=y<(plane.height-1)*4096 or plane.sample(x,y)!=(z,0):
                reject["terrain"]+=1;continue
            group="hero"
        else:reject["no_modeled_target"]+=1;continue
        if name=="TownMoonwellL2":reject["native_permanent_invulnerable_target"]+=1;continue
        if group=="structure" and name not in all_names:
            reject["no_native_structure_type_witness"]+=1;continue
        own,reason=owners.lookup(snap["m_tag"],tick,18)
        check(original_rows[i][0]==name and own==owner and reason in ("alive","revived"),"Owner or target life disagreement")
        if name not in targets or len(old_links[name])!=1 or (group=="hero" and selected[name]!=old_links[name]):
            reject["unsupported_unit_type_link"]+=1;continue
        ol,=old_links[name]; aliases=old_reverse[ol]-{name}
        if aliases and not(name.startswith("TownCannonTower") and aliases=={"TownCannonTowerDead"}):
            reject["ambiguous_unit_type_link"]+=1;continue
        expected=dict(m_targetUnitFlags=111,m_timer=0,m_tag=pack(*key,18),m_snapshotUnitLink=ol,
                      **dict(zip(OWNER_FIELDS,owner)),m_snapshotPoint=dict(zip("xyz",xyz)))
        if snap!=expected:reject["independent_snapshot_disagrees"]+=1;continue
        check(len(physical)>0 and 1<=r["m_sequence"]<=2**32,"Unsupported sequence")
        dest={**expected,"m_tag":pack(*key,22),"m_snapshotUnitLink":targets[name]["link"]}
        projected.append({**strip(r),"m_data":{"TargetUnit":dest},"m_cmdFlags":0x100100,"m_vector":None})
        ledger.append([i,tick,27]);accepted[name]+=1
    check(len(original_rows)==sum(reject.values())+len(ledger),"Unclassified living targets")
    current=target_protocol();data=encode_game_events(projected,current)
    expected=[native_row(row,projected[j-1]["_gameloop"] if j else 0,current) for j,row in enumerate(projected)]
    check(native_encode(expected)==data and [q.event for q in iter_game_events(data)]==expected
          and [strip(q) for q in current.decode_replay_game_events(data)]==projected,"Recorded commands did not round-trip")
    ledger_data=json.dumps(ledger,separators=(",",":")).encode()
    check(not output.exists(),"Use a fresh output directory")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"casts";stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(data)
        (stage/"ordinals.private.json").write_bytes(ledger_data)
        stage.rename(output)
    return dict(target_build=CURRENT,map_sha256=MAP,route=route,source=src,modern=native,negative_controls=no,
                source_trackable_targets=len(original_rows),source_untrackable_targets=182-len(original_rows),
                source_remaining_by_first_failed_gate=dict(sorted(reject.items())),admitted=dict(sorted(accepted.items())),
                game_bytes=len(data),game_sha256=digest(data),ledger_bytes=len(ledger_data),ledger_sha256=digest(ledger_data),
                sparse_rows=len(ledger),simulation_acceptance_or_damage_proven=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","historical","stock","units","package","gate","mechanics","curve","references","control","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--negatives",nargs=3,required=True,type=Path)
    print(json.dumps(build(**vars(cli.parse_args())),indent=2))
