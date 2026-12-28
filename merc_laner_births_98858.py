"""Test masked mercenary births from earlier deaths, authored positions and beacon transfers."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from camp_owner_wire import STOCK
from legacy_camp_wave_model import MAP, birth_keys, map_slots, map_wave
from literal_inputs_98785 import SOURCE, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from well_resources_98785 import WELLS

COHORT="e7d7eb3123cc86b16b71c0b8e15b00742f2b36da2ede85f45ccd892238d1e459"
LIBRARY="d49dbde21198963f953efa16c8d8bb6b035d2d8bd8f0d41b5989fecbb4e35b1f"
GAME="a6384749fbe8f676cbd6ccb9ec1aeac004815d37a8e1c2f8f9f8f176b2bfca09"
BEACON=b"TownMercCampCaptureBeacon"
HELPER=b"MercCoweringDefenderOrientDummy"
GIANT="MercDefenderSiegeGiant"
SIEGE="MercLanerSiegeGiant"


def source_rules(legacy,stock,wells,mechanics):
    for path,size,sha in ((legacy,2129774,MAP),(stock,2228175,STOCK),(wells,2240899,WELLS)):
        pinned(path,size,sha)
    check(map_wave(legacy)==map_wave(stock)==map_wave(wells),"Different authored slots")
    with closing(MPQArchive(wells)) as arc:
        script=read_member(arc,"MapScript.galaxy").decode("ascii")
    check(script.count("libMapM_gf_JungleSpawnMercMinions(lp_camp, lp_owner, lp_hasMercLordTalent);")==1,
          "Different spawn route")
    src=pinned(mechanics,428149,LIBRARY).decode("utf-8-sig").replace("\r\n","\n")
    for group,flag,amount in (("SiegeGiants","true",2),("Knights","false",4)):
        header=f"lv_campType = (libMapM_ge_JungleCampDefenderTypes_{group});"
        check(src.count(header)==1,"Camp definition")
        section=src.split(header)[1].split("\n}")[0]
        check(f".lv_defendersCoweronDeath = {flag};" in section
              and f".lv_numberOfCreeps = {amount};" in section,"Changed cower settings")
    for group,names in (("SiegeGiants",[SIEGE]*2),("Ogres",["MercLanerMeleeKnight"]*3+["MercLanerRangedMage"])):
        header=f"lv_campType = (libMapM_ge_JungleCampMercTypes_{group});"
        check(src.count(header)==1,"Mercenary definition")
        section=src.split(header)[1].split("\n}")[0]
        check(f".lv_numberOfMinionsSpawned = {len(names)};" in section
              and all(f'.lv_spawnedMinionUnitTypes[{i}] = "{n}";' in section for i,n in enumerate(names,1)),
              "Spawned types differ")
    body=src.split("void libMapM_gf_JungleSpawnMercMinions (")[-1].split("\n}")[0]
    creates=[ln.strip() for ln in body.splitlines() if ln.strip().startswith("UnitCreate(")]
    check("lv_defenderDefendersCoweronDeath == true" in body and "UnitGroupRandomUnit(" in body
          and ".lv_defenderCoweringDeadUnitGroup, c_unitCountAlive)" in body
          and "UnitRemove(lv_spawnHelperUnit);" in body and len(creates)==3
          and "UnitGetPosition(lv_spawnHelperUnit)" in creates[0] and "lp_owner, lv_spawnPoint," in creates[1]
          and ".lv_mapDataDefenderSpawnPoints[lv_i]" in creates[2]
          and all("c_unitCreateIgnorePlacement" in s for s in creates),"Spawn positions differ")
    game=pinned(mechanics.with_name("gamelib.galaxy"),1179642,GAME).decode("utf-8-sig").replace("\r\n","\n")
    body=game.split("void libGame_gf_CreepDies (")[-1].split("\n}")[0]
    creates=[ln.strip() for ln in body.splitlines() if 'UnitCreate(1, "MercCoweringDefenderOrientDummy"' in ln]
    check(len(creates)==2 and "PointPathingPassable(UnitGetPosition(lp_creepUnit))" in body
          and "UnitGetPosition(lp_creepUnit)" in creates[0]
          and ".lv_mapDataDefenderSpawnPoints[lv_defenderUnitIndex]" in creates[1]
          and "UnitSetPosition(lp_creepUnit," in body
          and ".lv_defenderCoweringDeadUnitGroup, UnitLastCreated());" in body,"Cower helper path")
    return map_slots(legacy)


def tag(r):
    return r.get("m_unitTagIndex"),r.get("m_unitTagRecycle")


def pos(r):
    return r["m_x"],r["m_y"]


def masked(events):
    """No laner births or later helper removals enter the predictor."""
    tags=set()
    for e in events:
        k=e["_eventid"]
        if k==1 and e["m_unitTypeName"] in (BEACON,GIANT.encode()):
            tags.add(tag(e))
            yield e
        elif k in (2,3) and tag(e) in tags:
            yield e


def predict(events,camps,slots,*,death_positions=True):
    points={i:p for i,(_,p,_) in camps.items()}
    beacons=birth_keys(events,BEACON,points,initial=True)
    live={}
    fallen=defaultdict(list)
    result=Counter()
    captures=0
    for e in events:
        k,t,unit=e["_eventid"],e["_gameloop"],tag(e)
        if k==1 and e["m_unitTypeName"]==GIANT.encode():
            slot=(GIANT,*pos(e))
            check(slot in slots and unit not in live,"Unplaced defender")
            live[unit]=slots[slot]
        if k==2 and unit in live:
            cid=live.pop(unit)
            fallen[cid].append((t,pos(e)))
        if k!=3 or unit not in beacons or e["m_controlPlayerId"] not in (11,12):
            continue
        owner=e["m_controlPlayerId"]
        cid=beacons[unit]
        check(e["m_upkeepPlayerId"]==owner,"Split camp ownership")
        rows=[(n.replace("Defender","Laner"),x,y) for (n,x,y),c in slots.items() if cid==c]
        if camps[cid][0]=="SiegeGiants":
            deaths=fallen.pop(cid,[])
            check(len(deaths)==len(rows)==2 and all(u<=t for u,_ in deaths),"Incomplete giant defeats")
            if death_positions:
                rows=[(SIEGE,*xy) for _,xy in deaths]
        else:
            check(camps[cid][0]=="Knights" and len(rows)==4,"Unknown capture type")
        for name,x,y in rows:
            result[t+1,name,x,y,owner,owner]+=1
        captures+=1
    return result,captures


def observe(events):
    actual=Counter()
    helpers={}
    consumed=set()
    ready=Counter()
    ordered=0
    for i,e in enumerate(events):
        if e["_eventid"]!=1:
            continue
        name=e["m_unitTypeName"]
        if name==HELPER:
            check(tag(e) not in helpers,"Duplicate helper")
            helpers[tag(e)]=(e["_gameloop"],pos(e))
            continue
        if not name.startswith(b"MercLaner"):
            continue
        key=(e["_gameloop"],name.decode(),*pos(e),e["m_controlPlayerId"],e["m_upkeepPlayerId"])
        actual[key]+=1
        if name!=SIEGE.encode():
            continue
        following=events[i+1] if i+1<len(events) else None
        if not following or following["_eventid"]!=2 or tag(following) not in helpers:
            continue
        h=tag(following)
        stamp,spot=helpers[h]
        check(h not in consumed,"Repeated helper")
        if stamp<key[0] and following["_gameloop"]==key[0] and pos(following)==pos(e)==spot:
            ordered+=1
            consumed.add(h)
            ready[key]+=1
    return actual,ready,ordered


def measure(events,camps,slots):
    inputs=list(masked(events))
    check(not any(r.get("m_unitTypeName",b"").startswith(b"MercLaner") for r in inputs),"Leaked target")
    projection,captures=predict(inputs,camps,slots)
    naive,_=predict(inputs,camps,slots,death_positions=False)
    actual,helpers,ordered=observe(events)
    giants=Counter({k:v for k,v in actual.items() if k[1]==SIEGE})
    check(actual.keys() or not captures,"Missing births")
    def counts(a):
        return dict(matched=(a&actual).total(),extra=(a-actual).total(),missing=(actual-a).total())
    return dict(captures=captures,giants=giants.total(),other=actual.total()-giants.total(),
                predicted=counts(projection),fixed_only=counts(naive),
                matched_ordered_removals=ordered,exact_helpers=helpers==giants,
                different_types=sorted({k[1] for k in actual-naive}))

def one(path,build,sha,camps,slots):
    check(digest(path.read_bytes())==sha,"Different control")
    p=load_protocol(41810) if build==41810 else target_protocol()
    with closing(MPQArchive(path)) as arc:
        head=p.decode_replay_header(arc.header["user_data_header"]["content"])
        v=head["m_version"]
        check(v["m_build"]==v["m_baseBuild"]==head["m_dataBuildNum"]==build,"Different build")
        if build==98858:
            check(head["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Current root")
        info=p.decode_replay_details(read_member(arc,"replay.details"))
        check(info["m_cacheHandles"][-1][8:].hex()==(MAP if build==41810 else STOCK),"Dragon Shire only")
        data=read_member(arc,"replay.tracker.events")
    events=list(p.decode_replay_tracker_events(data))
    return dict(build=build,tracker=digest(data),**measure(events,camps,slots))


def run(paths,cohort,legacy,stock,wells,mechanics):
    files=json.loads(paths.read_bytes())
    population=json.loads(pinned(cohort,28957,COHORT))["cases"]
    checks={r["sha256"]:r["build"] for r in population}
    check(len(checks)==25 and SOURCE in checks and checks.keys()<=files.keys(),"Cohort mismatch")
    camps,slots=source_rules(legacy,stock,wells,mechanics)
    results={}
    for key,build in sorted(checks.items()):
        results[key]=one(Path(files[key]),build,key,camps,slots)
    check(len({r["tracker"] for r in results.values()})==25,"Duplicate tracker")
    totals=defaultdict(Counter)
    for result in results.values():
        group=totals[result["build"]]
        group["games"]+=1
        for field in ("captures","giants","other","matched_ordered_removals"):
            group[field]+=result[field]
        for field in ("predicted","fixed_only"):
            for name,count in result[field].items():
                group[field+"_"+name]+=count
    check(all(r["exact_helpers"] and r["predicted"]["missing"]==r["predicted"]["extra"]==0
              and set(r["different_types"])<={SIEGE} for r in results.values()),"Contradictory capture witness")
    return dict(legacy=MAP,wells=WELLS,stock=STOCK,library=LIBRARY,game_library=GAME,cohort=COHORT,cases=results,
                totals=dict(totals),slot_allocation_verified=False,random_choice_recovered=False,
                promoted_inputs=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("paths","cohort","legacy","stock","wells","mechanics","output"):
        cli.add_argument(name,type=Path)
    args=vars(cli.parse_args())
    out=args.pop("output")
    receipt=run(**args)
    with out.open("xb") as f:
        f.write((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
    print(receipt["totals"])
