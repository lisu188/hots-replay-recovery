"""Verify live Brightwing type links and measure recorded Z against each replay's own grid."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import md5
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from brightwing_support_98858 import OLD_REF, PATCH
from command_authored_xy import get_target
from command_descriptor_history_98858 import descriptor
from initial_talent_tracker import history
from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned
from match_selections import groups
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import LEGACY, MODERN
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames
from slam_height_controls_98858 import heights
from sonya_spear_98785 import HISTORICAL
from unit_issues_98785 import identity, OwnerHistory, timeline, OWNER_FIELDS, terrain
from well_resources_98785 import WELLS

INDEX="d8774f6488b50ce60ac2648ab84adace098b42f03f4f9d8248c47cdb0ae8afe5"
MEMBER="mods/heroesdata.stormmod/base.stormdata/gamedata/heroes/brightwingdata/brightwingdata.xml"
XML="0331a785983525abcbd58d95159ce4b12d8652c8a7294967e1231b30f5053064"
MAP41810="e0a58745837b3b5351015c933560dbffb178d747009d2d57b4153ef425cf7250"
OTHER="e2739ed1dce4f26eb3a4682f8688b9654e33d005e06053d056ae0e445891aed3"
MAP98858="f557190f8aaab160789272ce086b8b69d6a8037b152de150332603dae3dc098f"
HERO="HeroFaerieDragon"
SIZES={SOURCE:635140,OLD_REF:725485,**PATCH}


def catalog(roster,manifest,xml):
    old,=[h for h in json.loads(pinned(roster,417280,HISTORICAL)) if h["id"]=="FaerieDragon"]
    check(old["name"]=="Brightwing" and old["attributeid"]=="Faer"
          and "FaerieDragonPhaseShiftFlight" in {x["id"] for x in old["abilities"]["FaerieDragon"]},
          "Wrong historical hero")
    rows=pinned(manifest,835023,INDEX).decode().splitlines()
    entry,=[s.split("\t") for s in rows if s.startswith(MEMBER+"\t")]
    raw=pinned(xml,218336,XML)
    check(entry[1:]==[md5(raw).hexdigest(),str(len(raw))],"Different 98858 content key")
    root=ET.fromstring(raw)
    unit,=root.findall(f"CUnit[@id='{HERO}']")
    check(unit.get("parent")=="StormHeroMountedCustom" and unit.find("Height").get("value")=="1"
          and unit.find("AbilArray[@Link='BrightwingPhaseShift']") is not None,"Unit height or card")
    mover=root.find("CMoverMissile[@id='FaerieDragonFlight']")
    check(mover.find("PathMode").get("value")=="Flying" and unit.find("Mover") is None,
          "Different mover evidence")
    return dict(historical_roster=HISTORICAL,historical_height_verified=False,current_manifest=INDEX,
                current_xml=XML,content_key=entry[1],unit=HERO,height=1,direct_flight_mover=False)


def plane(path,length,sha):
    pinned(path,length,sha)
    with closing(MPQArchive(path)) as arc:
        for name in read_member(arc,"(listfile)").decode().splitlines():
            if name.lower().startswith("base.stormdata\\gamedata\\") and name.lower().endswith(".xml"):
                for node in ET.fromstring(read_member(arc,name)):
                    if node.tag=="CUnit" and node.get("id")==HERO:
                        check(node.find("Height") is None and node.find("Mover") is None,
                              "Map-local elevation override")
    return terrain(path)


def observe(job):
    key,path,world=job
    old=key in (SOURCE,OLD_REF)
    p=load_protocol(41810) if old else target_protocol()
    build,bits=(41810,18) if old else (98858,22)
    pinned(path,SIZES[key],key)
    with closing(MPQArchive(path)) as arc:
        head=p.decode_replay_header(arc.header["user_data_header"]["content"])
        v=head["m_version"]
        check([v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"]]==[build]*3
              and (old or head["m_ngdpRootKey"]["m_data"].hex()==ROOT),"Wrong client")
        details=p.decode_replay_details(read_member(arc,"replay.details"))
        package=details["m_cacheHandles"][-1][8:].hex()
        check(package==({SOURCE:MAP41810,OLD_REF:OTHER}.get(key,MAP98858)),"Wrong map handle")
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        raw=read_member(arc,"replay.game.events")
    setup,heroes,_=history(tr)
    uid,=[s["m_userId"] for s in slots if s.get("m_hero")==b"FaerieDragon" and s["m_control"]==2
          and not s["m_observe"]]
    owner=setup[uid][1]
    check(heroes[owner][1]==HERO,"Unexpected pilot")
    states,owners=timeline(tr),OwnerHistory(tr)
    selections,targets=defaultdict(set),defaultdict(set)
    counts,matched,misses=Counter(),Counter(),Counter()
    for r,prev,frame in iter_frames(p,raw):
        t,k=r["_gameloop"],r["_eventid"]
        verify=False
        if k==28:
            for group,word in groups(r["m_delta"]):
                obj=identity(t,word,states,owners,bits)
                if not obj:
                    continue
                name=obj[1]
                selections[group["m_unitLink"]].add(name)
                if name==HERO:
                    check(obj[2][0]==owner and r["_userid"]["m_userId"]==uid and r["m_controlGroupId"]==10,
                          "Wrong selection owner")
                    counts["selection"]+=1
                    verify=True
        snap=get_target(r)
        if snap:
            obj=identity(t,snap["m_tag"],states,owners,bits)
            if not obj or obj[2]!=tuple(snap[c] for c in OWNER_FIELDS):
                continue
            targets[snap["m_snapshotUnitLink"]].add(obj[1])
            if obj[1]!=HERO:
                continue
            check(obj[2][0]==owner,"Wrong target owner")
            verify=True
            if (snap["m_targetUnitFlags"],snap["m_timer"])!=(111,0):
                name="other_snapshot"
            elif k==105:
                name="update"
            elif k==27 and descriptor(r)==(LEGACY if old else MODERN):
                name="ordinary"
            else:
                name="explicit" if k==27 and r["m_abil"] else "other_issue"
            counts[name]+=1
            if world is not None:
                x,y,z=[snap["m_snapshotPoint"][c] for c in "xyz"]
                delta=z-heights(world,x,y)[0]
                if delta==4096:
                    matched[name]+=1
                elif name=="ordinary":
                    misses[delta]+=1
        if verify:
            check(encode_physical(p,r,prev)==frame and (old or native_encode([native_row(r,prev,p)])==frame),
                  "Physical frame mismatch")
    link,={n for n,names in targets.items() if HERO in names}
    check({n for n,names in selections.items() if HERO in names}=={link}
          and selections[link]==targets[link]=={HERO},"Selection or target alias")
    return dict(build=build,map_sha256=package,game_sha256=digest(raw),link=link,observed=counts,
                grid_sha256=digest(world.raw) if world is not None else None,
                plus_4096=matched if world is not None else None,
                other_ordinary_offsets=misses if world is not None else None)


def measure(ten,historical,original,wells,stock,roster,manifest,xml,controls):
    info=catalog(roster,manifest,xml)
    original_grid=plane(original,2129774,MAP41810)
    revised_grid=plane(wells,2240899,WELLS)
    check(original_grid.raw==revised_grid.raw,"Historical terrain changed")
    current=plane(stock,2228175,MAP98858)
    paths={digest(path.read_bytes()):path for path in controls}
    check(set(paths)==set(PATCH) and len(controls)==2,"Wrong reference pair")
    result={}
    for key,path in {SOURCE:ten,OLD_REF:historical,**paths}.items():
        world=original_grid if key==SOURCE else None if key==OLD_REF else current
        result[key]=observe((key,path,world))
    old={result[k]["link"] for k in (SOURCE,OLD_REF)}
    new={result[k]["link"] for k in PATCH}
    check(old=={64} and new=={470} and all(result[k]["plus_4096"]["ordinary"]>0 for k in [SOURCE,*PATCH]),
          "Unexpected link or offset")
    return dict(catalog=info,root=ROOT,revised_map=WELLS,equal_legacy_height_bytes=True,
                controls=result,snapshot_rule_proven=False,playback_verified=False)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("ten","historical","original","wells","stock","roster","manifest","xml","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("controls",type=Path,nargs=2)
    args=vars(cli.parse_args())
    output=args.pop("output")
    data=measure(**args)
    with output.open("xb") as f:
        f.write((json.dumps(data,indent=2,sort_keys=True)+"\n").encode())
    for k,v in data["controls"].items():
        print(k[:8],v["link"],v["observed"],v["plus_4096"])
