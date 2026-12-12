"""Project Dragon Knight attack orders and commands targeting the active opening Dragon."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from anchored_closes_98858 import read_parent
from brightwing_attack_orders_98858 import TYPED
from click_controls_98858 import LIBS,catalog_files
from command_snapshot_owners import OWNER_FIELDS
from common_attack_orders_98858 import resolve
from dragon_cycles_98858 import opening
from dragon_orders_98858 import ABIL,CASES,MAPS,UNIT,catalog
from dragon_vehicle_cycles import activation_owners,vehicle_cycles
from encoders import encode_tracker_events
from fixed_attacks_98858 import BOMBS
from fractional_slam_98858 import report_file
from hero_snapshot_orders_98858 import living,mapped,references,selected_orders,unchanged_position
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE,SOURCE_GAME_SHA256,check,digest,native_row,pinned
from match_selections import at,remove_items,timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import EXPECTED,ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import FAMILY,history
from protocol_loader import load_protocol
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical,iter_frames
from slam_height_controls_98858 import heights
from slam_inputs_98858 import emit
from tyrande_mark_98858 import fresh_keys
from unit_issues_98785 import identity,terrain
from unit_updates_98858 import geometry, json_report
from verify_signed_tracker import frames
from well_resources_98785 import WELLS

BASE=(279675,"9cbbaf7d1114c20d37dbe1eefae943829331df8a19fd92c00793a4c53830fc04")
INDEX=(441104,"638e7ed74e1af17c33fea9087caf82478c7215e5a9994c0d252ce28e8c6eb67e")
CONTROLS={h:n for h,n in (CASES|EXPECTED).items() if h[:8] in ("4dc5914f","d8e53192")}
CONTROLS.update({h:s for h,(s,_) in TYPED.items() if h.startswith("3b8e4755")})
FORT="TownTownHallL2"
DRAGON="VehicleDragon"


def card(directory,wells):
    catalog(directory,wells)
    root=directory/"mods/heroesdata.stormmod/base.stormdata/gamedata"
    units=ET.fromstring(pinned(root/"unitdata.xml",188555,UNIT))
    defs=ET.fromstring(pinned(root/"abildata.xml",55071,ABIL))
    order=[x.get("id") for x in defs if x.get("id") and x.tag.startswith("CAbil")]
    base=units.find("CUnit[@id='StormVehicle']")
    check(units.find("CUnit[@id='VehicleDragon'][@parent='StormVehicle']") is not None
          and base.find("AbilArray[@Link='StormVehicleAttack']") is not None
          and base.find("CardLayouts/LayoutButtons[@Slot='Attack'][@AbilCmd='StormVehicleAttack,Execute']") is not None
          and defs.find("CAbilAttack[@id='StormVehicleAttack'][@parent='attack']") is not None
          and order.index("VehicleDragonPunt")-order.index("StormVehicleAttack")==89-71,
          "Vehicle command or spacing changed")
    with closing(MPQArchive(wells)) as arc:
        for path in read_member(arc,"(listfile)").decode().splitlines():
            if path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml"):
                for entry in ET.fromstring(read_member(arc,path)):
                    if entry.get("id") in ("StormVehicleAttack","StormVehicle"):
                        check(not entry.tag.startswith("CAbil") and entry.find("CardLayouts") is None,
                              "Vehicle attack override")


def load(path,key,start):
    old=key==SOURCE
    build=41810 if old else 98858
    pinned(path,635140 if old else CONTROLS[key],key)
    p=load_protocol(41810) if old else target_protocol()
    with closing(MPQArchive(path)) as arc:
        head=p.decode_replay_header(arc.header["user_data_header"]["content"])
        v=head["m_version"]
        details=p.decode_replay_details(read_member(arc,"replay.details"))
        check([v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"]]==[build]*3
              and details["m_cacheHandles"][-1][8:].hex()==MAPS[build]
              and (old or head["m_ngdpRootKey"]["m_data"].hex()==ROOT),"Wrong client or map")
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        raw=read_member(arc,"replay.game.events")
        tracker=read_member(arc,"replay.tracker.events")
    allframes=frames(tracker,p)
    tr=[r for r,*_ in allframes]
    users={r["m_userId"]:r["m_playerId"] for r in tr if r["_eventid"]==9}
    teams={users[s["m_userId"]]:s["m_teamId"]+1 for s in slots if s.get("m_hero") and s["m_userId"] in users}
    cycles=vehicle_cycles(tr,(start["m_x"],start["m_y"]),teams,head["m_elapsedGameLoops"])
    check(cycles[0].tag==(start["m_unitTagIndex"],start["m_unitTagRecycle"])
          and not activation_owners(cycles,tr,build)["different"],"Opening or transfer")
    table={c.tag:c for c in cycles}
    for r,prev,pos,n in allframes:
        pair=(r.get("m_unitTagIndex"),r.get("m_unitTagRecycle"))
        if (pair in table and r["_eventid"] in (1,2,3)) or r.get("m_eventName")==b"DragonKnightActivated":
            check(encode_tracker_events([dict(r,_gameloop=r["_gameloop"]-prev)],p)==tracker[pos:pos+n],
                  "Tracker witness")
    return p,raw,users,teams,timeline(tr),table,cycles[0]


def active(c,t,states):
    if not c or c.activated is None or t<=c.activated or not c.active_at(t):
        return False
    return at(states[c.tag],t)==(c.activated,DRAGON,c.pilot,True)


def mode(r,link,flags):
    ability=None if link is None else dict(m_abilLink=link,m_abilCmdIndex=0,m_abilCmdData=None)
    return (r["m_abil"]==ability and r["m_cmdFlags"]==flags and type(r["m_sequence"]) is int
            and r["m_sequence"]>0 and all(r.get(f) is None for f in ("m_unitGroup","m_vector","m_otherUnit")))


def vehicle_snapshot(s,c,bits):
    return ((s["m_targetUnitFlags"],s["m_timer"])==(111,0) and s["m_snapshotUnitLink"]==(67 if bits==18 else 29)
            and tuple(s[k] for k in OWNER_FIELDS)==(c.pilot,c.pilot if bits==18 else c.team+10)
            and divmod(s["m_tag"],1<<bits)==c.tag)


def control(job):
    key,path,start,stock=job
    p,raw,users,teams,states,table,first=load(path,key,start)
    plane=terrain(stock)
    banks=defaultdict(set)
    shapes=defaultdict(set)
    counts=Counter()
    for r,prev,frame in iter_frames(p,raw):
        t,k,u=r["_gameloop"],r["_eventid"],r["_userid"]["m_userId"]
        if k in (25,29,101,102):
            banks[u]=None
        if k==28 and r["m_controlGroupId"]==10:
            d=r["m_delta"]
            if banks[u] is not None or d["m_removeMask"]=={"ZeroIndices":[]}:
                try:
                    banks[u]=set(remove_items(sorted(banks[u] or ()),d["m_removeMask"]))|set(d["m_addUnitTags"])
                except ValueError:
                    banks[u]=None
        if k!=27:
            continue
        actor=divmod(next(iter(banks[u] or ()),0),1<<22)
        cycle=table.get(actor)
        pilot=bool(banks[u] and len(banks[u])==1 and active(cycle,t,states) and cycle.pilot==users[u])
        link=(r["m_abil"] or {}).get("m_abilLink")
        s=r["m_data"].get("TargetUnit")
        targeting=bool(s and divmod(s["m_tag"],1<<22)==first.tag and active(first,t,states))
        if not (pilot or targeting):
            continue
        check(native_encode([native_row(r,prev,p)])==encode_physical(p,r,prev)==frame,"Current order")
        if pilot and link:
            shapes[link].update(r["m_data"])
            if mode(r,71,256):
                counts["pilot_attack_"+next(iter(r["m_data"]))]+=1
        if pilot and s and mode(r,None,0x80108):
            counts["pilot_implicit"]+=1
        if targeting:
            check(vehicle_snapshot(s,first,22),"Control, upkeep or vehicle type")
            x,y,z=(s["m_snapshotPoint"][c] for c in "xyz")
            if teams[users[u]]!=first.team and heights(plane,x,y)[0]==z:
                if mode(r,None,0x80108):
                    counts["opposing_implicit"]+=1
                elif link and mode(r,link,256):
                    counts["opposing_explicit_256"]+=1
    check({n for n,forms in shapes.items() if forms=={"TargetUnit","TargetPoint"}}=={71},"Ambiguous vehicle attack")
    return key,dict(team=first.team,activation=first.activated,counts=counts)


def project(a):
    parent=read_parent(a.parent,BASE,INDEX,target_protocol())
    occupied={(r["_userid"]["m_userId"],r["m_sequence"]) for r in parent.values() if r["_eventid"] in FAMILY}
    card(a.global_catalogs,a.wells)
    lib=catalog_files(a.catalogs)[LIBS+"/mapmechanicslib.galaxy"].read_bytes()
    start=opening(a.wells,WELLS,2240899,lib)
    stock=opening(a.stock,MAPS[98858],2228175,lib)
    files={digest(f.read_bytes()):f for f in a.controls}
    check(set(files)==set(CONTROLS) and len(a.controls)==3,"Reference set")
    with ProcessPoolExecutor(a.workers) as pool:
        controls=dict(pool.map(control,[(h,f,stock,a.stock) for h,f in sorted(files.items())]))
    totals=sum((r["counts"] for r in controls.values()),Counter())
    check({r["team"] for r in controls.values() if r["counts"]["opposing_implicit"]}=={1,2}
          and all(totals[n] for n in ("pilot_attack_TargetPoint","pilot_attack_TargetUnit",
                                     "pilot_implicit","opposing_explicit_256")),"Unsupported modes")
    binding,geo=geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
    native,good,bad=references(a.observations,binding)
    label=json_report(a.observations/"fort-issues-98858.json",4365,
                      "4078f1048a5a383568bf53f1a2c7272e15e4e7a1e59c1fe232dc4a81671ce831")["label"]
    native.add((FORT,label))
    check(report_file(a.observations/"kael-bomb-targets-98858.json",BOMBS)["witnessed_living_bomb_flags"]["256"],
          "Living Bomb mode")
    p,raw,users,teams,states,table,first=load(a.source,SOURCE,start)
    _,_,_,_,conflicts=windows(a.source,a.intervals)
    check(digest(raw)==SOURCE_GAME_SHA256 and first.tag==(57,1),"Original stream or statue")
    histories,frames_by_id=history(p,raw)
    accepted,misses=Counter(),Counter()
    chosen=[]
    shapes=defaultdict(set)
    for u,items in histories.items():
        fresh=set(fresh_keys(items))
        for i,r,actor,anchor in selected_orders(items):
            link=(r["m_abil"] or {}).get("m_abilLink")
            t=r["_gameloop"]
            cycle=table.get(actor)
            pilot=active(cycle,t,states) and cycle.pilot==users[u]
            if pilot and link:
                shapes[link].update(r["m_data"])
            s=r["m_data"].get("TargetUnit")
            incoming=bool(s and divmod(s["m_tag"],1<<18)==first.tag)
            if i in parent or not (incoming or pilot and (link==198 or link is None and s)):
                continue
            prev,wire=frames_by_id[i]
            check(encode_physical(p,r,prev)==wire,"Original order frame")
            if i not in fresh or (u,r["m_sequence"]) in occupied:
                misses["key"]+=1
                continue
            check(mode(r,link,256 if link else 0x100108),"Unverified issue shape")
            payload=r["m_data"]
            if incoming:
                if not active(first,t,states):
                    misses["outside_active_first"]+=1
                    continue
                if link not in (None,572):
                    misses["unsupported_ability"]+=1
                    continue
                check(anchor in parent and mapped(actor,parent[anchor],u)
                      and living(actor,users[u],t,states,geo[7],conflicts)
                      and (not link or geo[7][actor][0]=="HeroKaelthas") and teams[users[u]]!=first.team
                      and vehicle_snapshot(s,first,18),"Incoming actor or target")
                x,y,z=(s["m_snapshotPoint"][c] for c in "xyz")
                if heights(geo[9],x,y)[0]!=z or not unchanged_position(geo[1][first.tag,t],s):
                    misses["target_xyz"]+=1
                    continue
                new=dict(s,m_tag=(first.tag[0]<<22)|first.tag[1],m_snapshotUnitLink=29,
                         m_snapshotUpkeepPlayerId=10+first.team)
                check(vehicle_snapshot(new,first,22),"New target fields")
                payload={"TargetUnit":new}
                role="incoming_bomb" if link else "incoming_implicit"
            else:
                check(cycle.activated<dict(items)[anchor]["_gameloop"]<=t,"Pilot selection")
                role="pilot_point"
                if s:
                    obj=identity(t,s["m_tag"],states,geo[0],18)
                    snap=resolve(r,obj,geo,native,good,bad)
                    if not snap or not unchanged_position(geo[1][obj[0],t],s):
                        misses["pilot_unresolved_target"]+=1
                        continue
                    tag,name,pair=obj
                    if tag in geo[7]:
                        check(living(tag,pair[0],t,states,geo[7],conflicts),"Target life")
                    else:
                        check(name==FORT and tag in geo[5],"Nonopening structure")
                    check((teams.get(pair[0]) or pair[0]-10)!=cycle.team,"Friendly target")
                    payload={"TargetUnit":snap}
                    role=("pilot_attack_" if link else "pilot_implicit_")+name
            flags,={delete_zero_bit(r["m_cmdFlags"],b) for b in range(9,15)}
            ability=dict(r["m_abil"],m_abilLink={198:71,572:387}[link]) if link else None
            event=dict(r,m_vector=None,m_abil=ability,m_cmdFlags=flags,m_data=payload)
            chosen.append((i,event))
            accepted[role]+=1
    check({n for n,forms in shapes.items() if forms=={"TargetUnit","TargetPoint"}}=={198},"Original dual role")
    check(len(chosen)==17,"Scope")
    report=dict(source=SOURCE,baseline=len(parent),build=98858,root=ROOT,map_sha256=binding["map_sha256"],
                controls=controls,orders=accepted,excluded=misses,first_activation=first.activated,
                first_death=first.died,first_pilot=first.pilot,first_upkeep=10+first.team,
                later_vehicle_allocation_verified=False,execution_verified=False,
                synchronization_verified=False,playback_verified=False,**emit(sorted(chosen),a.output))
    (a.output/"receipt.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    return report


if __name__=="__main__":
    cli=ArgumentParser()
    for name in ("source","gate","wells","curve","catalogs","observations","intervals",
                 "global_catalogs","stock","parent","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("controls",nargs=3,type=Path)
    cli.add_argument("--workers",type=int,default=2)
    print(json.dumps(project(cli.parse_args()),sort_keys=True))
