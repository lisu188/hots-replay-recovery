"""Audit the writer's faction/radius conditions and state actually observed at the six TEN town deaths."""
from argparse import ArgumentParser
from collections import defaultdict
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from command_authored_xy import get_target
from literal_inputs_98785 import check,pinned
from match_selections import at,timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from anub_orders_98858 import CASES,SOURCE


def verify_scripts(game,core,adapted):
    a,b=game.read_bytes(),core.read_bytes()
    check(sha256(a).hexdigest()=="a6384749fbe8f676cbd6ccb9ec1aeac004815d37a8e1c2f8f9f8f176b2bfca09" and
          sha256(b).hexdigest()=="21d0147e00969baddb9e32e9d6bda3adc3bcb5c28f56fa52b4f4ba98e5cde891","wrong 98858 scripts")
    for expr in ("const int libCore_gv_bALMaxPlayers = 10;","const fixed libCore_gv_bALHeroKillXPRadius = 20.0;",
                 "const int libCore_gv_cOMPUTER_TeamOrder = 11;","const int libCore_gv_cOMPUTER_TeamChaos = 12;"):
        check(b.count(expr.encode())==1,"unexpected constants")
    s=a.decode("utf-8-sig").split("bool libGame_gt_TownStructureDies_Func (",1)[1]
    block=s[s.index("if ((UnitGetOwner(lv_dyingStructureUnit)"):s.index('StatEventSend(StatEventLastCreated());')].strip()
    for expr in ("UnitGetOwner(lv_dyingStructureUnit) == libCore_gv_cOMPUTER_TeamOrder",
                 "lv_killingFaction = libGame_ge_Faction_Chaos","lv_killingFaction = libGame_ge_Faction_Order",
                 "lv_structureType == libGame_ge_TownStructureTypes_TownHall",'StatEventCreate("TownStructureDeath")',
                 "lv_itPlayer = 1;","libGame_gv_players[lv_itPlayer].lv_faction == lv_killingFaction",
                 'StatEventAddDataInt(StatEventLastCreated(), "KillingPlayer", lv_itPlayer);'):
        check(expr in block,"different current kill-list selection")
    check(s.count("const int auto81D7249A_ae = libCore_gv_bALMaxPlayers;")>=1 and
          all(f'DistanceBetweenPoints(UnitGetPosition(libGame_gv_players[lv_itPlayer].{field}), UnitGetPosition(lv_dyingStructureUnit)) <= libCore_gv_bALHeroKillXPRadius' in block for field in ("lv_heroUnit","lv_activeVehicle")) and
          "UnitIsAlive" not in block,"wrong radius condition")
    check('TriggerAddEventUnitDied(libGame_gt_TownStructureDies, null);' in s and
          'libGame_gt_TownStructureDies_Init();' in s,"death trigger registration missing")
    pinned(adapted,2240899,"3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e")
    with closing(MPQArchive(adapted)) as archive:
        script=read_member(archive,"MapScript.galaxy")
        check(sha256(script).hexdigest()=="aba0c84432c32cb565e02011deb2265f1a380930859f51ec45d2fe3fbd4073ff"
              and b'include "TriggerLibs/GameLib"' in script and b'include "TriggerLibs/HeroesLib"' in script and
              script.count(b'TownStructureDies')==script.count(b'libGame_gt_TownStructureDies_Init();')==1 and
              not any(word in script for word in (b'TownStructureDeath',b'bALHeroKillXPRadius')),
              "adapted map changes town-death registration or kill radius")


def inspect(path):
    key=sha256(path.read_bytes()).hexdigest();pinned(path,CASES[key],key)
    old=key==SOURCE
    p=load_protocol(41810) if old else target_protocol()
    with closing(MPQArchive(path)) as arc:
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        raw=read_member(arc,"replay.game.events")
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    setup={r["m_userId"]:r["m_playerId"] for r in tr if r["_eventid"]==9}
    team={setup[s["m_userId"]]:s["m_teamId"] for s in slots if s.get("m_hero") and s["m_control"]==2 and not s["m_observe"]}
    check(len(team)==10,"wrong physical roster")
    heroes={setup[s["m_userId"]]:"Hero"+s["m_hero"].decode() for s in slots if s.get("m_hero") and s["m_control"]==2 and not s["m_observe"]}
    towns,actors,vehicles,seen,source_xy={},set(),set(),[],{}
    records=[]
    states=timeline(tr)
    pos_ticks=[r["_gameloop"] for r in tr if r["_eventid"]==8]
    for r in tr:
        typ,t=r["_eventid"],r["_gameloop"]
        tag=r.get("m_unitTagIndex"),r.get("m_unitTagRecycle")
        if typ==1:
            name=r["m_unitTypeName"].decode()
            if name==heroes.get(r["m_controlPlayerId"]) and t<200:
                actors.add(tag)
            if name=="VehicleDragon":
                vehicles.add(tag)
            if name in ("TownTownHallL2","TownTownHallL3") and t==0:
                source_xy[r["m_x"],r["m_y"]]=tag,r["m_controlPlayerId"],name
        if r.get("m_eventName")==b"TownStructureInit":
            ix={v["m_key"]:v["m_value"] for v in r["m_intData"]}
            pt={v["m_key"]:v["m_value"] for v in r["m_fixedData"]}
            towns[ix[b"TownID"]]=(pt[b"PositionX"],pt[b"PositionY"]),ix[b"Team"]
        if r.get("m_eventName")==b"TownStructureDeath":
            seen.append(r)
    check(len(actors)==10,"ambiguous primary heroes")
    snaps=defaultdict(list)
    ticks={r["_gameloop"] for r in seen}
    shift=18 if old else 22
    for r in p.decode_replay_game_events(raw):
        t=r["_gameloop"]
        if t in ticks:
            snap=get_target(r)
            if snap and divmod(snap["m_tag"],1<<shift) in actors|vehicles:
                snaps[t].append(snap)
    for r in seen:
        t=r["_gameloop"]
        ix=r["m_intData"]
        town,=[v["m_value"] for v in ix if v["m_key"]==b"TownID"]
        candidates=[v["m_value"] for v in ix if v["m_key"]==b"KillingPlayer"]
        (x,y),faction=towns[town]
        hall,owner,name=source_xy[x//4096,y//4096]
        death,=[e for e in tr if e["_eventid"]==2 and e["_gameloop"]==t and (e["m_unitTagIndex"],e["m_unitTagRecycle"])==hall]
        enemy=1-(owner-11)
        check(owner in (11,12) and faction==owner-10 and sorted(set(candidates))==candidates and
              all(team[pl]==enemy for pl in candidates),"wrong owner, ordering or killer-side faction")
        if old:
            check(r["m_stringData"] is None and r["m_fixedData"] is None,"different historical shape")
        else:
            check(r["m_stringData"]==[{"m_key":b"UnitType","m_value":name.encode()}] and
                  [v["m_key"] for v in r["m_fixedData"]]==[b"GameTime"],"wrong native shape")
        pilots=[]
        for tag in vehicles:
            st=at(states.get(tag,()),t)
            if st and st[3] and st[2] in team and team[st[2]]==enemy:
                pilots.append(st[2])
        positions=[]
        for s in snaps[t]:
            tag=divmod(s["m_tag"],1<<shift);st=at(states.get(tag,()),t)
            if not st or st[0]>=t or not st[3] or st[2] not in team or s["m_snapshotControlPlayerId"]!=st[2]:
                continue
            point=s["m_snapshotPoint"]
            squared=(point["x"]-x)**2+(point["y"]-y)**2
            positions.append(dict(killing_faction=team[st[2]]==enemy,credited=st[2] in candidates,
                                  inside_recorded_radius=squared<=(20*4096)**2,source_distance=round(squared**0.5/4096,2)))
        boundary=sum(e["_gameloop"]==t and e["_eventid"] in (1,2,12) and
                     (e.get("m_unitTagIndex"),e.get("m_unitTagRecycle")) in actors for e in tr)
        records.append(dict(loop=t,town=town,credits=len(candidates),human_final_hit=death["m_killerPlayerId"] in team,
                            eligible_vehicle_pilots=len(pilots),credited_vehicle_pilots=len(set(pilots)&set(candidates)),
                            nearest_tracker_position_loops=min(abs(g-t) for g in pos_ticks),
                            same_loop_primary_hero_boundaries=boundary,command_target_snapshots=positions))
    return dict(replay_sha256=key,build=41810 if old else 98858,death_count=len(records),
                total_credits=sum(x["credits"] for x in records),records=records)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for item in ("game","core","adapted","original","report"):
        cli.add_argument(item,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    a=cli.parse_args()
    verify_scripts(a.game,a.core,a.adapted)
    original=inspect(a.original); controls=[inspect(p) for p in a.controls]
    check(original["replay_sha256"]==SOURCE and {r["replay_sha256"] for r in controls}==set(CASES)-{SOURCE}
          and len(controls)==2 and len(original["records"])==6,"wrong references")
    # Native cohort records remain aggregate. Preserve the six original evidence rows.
    for r in controls:
        r.pop("records")
    a.report.write_bytes((json.dumps(dict(current_kill_radius=20,source=original,controls=controls,
                                          target_player_lists_independently_reconstructed=0),indent=2)+"\n").encode())
