"""Identify the opposing-unit trait separately from the heal, basic order and vehicle."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from hashlib import md5
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from brightwing_altitude_98858 import INDEX
from initial_talent_tracker import history
from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames
from sonya_spear_98785 import HISTORICAL
from unit_issues_98785 import identity, OwnerHistory, OWNER_FIELDS
from well_resources_98785 import WELLS

OLD={SOURCE:635140,
     "7efa1c335816eebe802747ae4b16252ed22fcd8387b09d24b115b2917542b52a":850813,
     "d417680d70137bed99a536aae8724b4f48491d986e1a6a7de0b10209d5401a68":408747}
CURRENT={"d7f881b8a8970faa9db1564af454470bf960e08a0f5739c32b4e6c19722b743c":933681,
         "ad75b0a30e029c9b3c25a9bb3f89ac2a2ed6a9144ea0c5e3587475fc68ae2868":1319576,
         "9d03b55bd84716edaf1238230fa9fc55c09ab22ae25e3dc31c3901d1ff35d754":864863}
XML="13782a68b8966eb57122e1b30a776cac7dae514b7d39011061b4fdfd783a7bc0"
MEMBER="mods/heroesdata.stormmod/base.stormdata/gamedata/heroes/tyrandedata/tyrandedata.xml"
ACTOR="HeroTyrande"
MARK="TyrandeHuntersMark"
HEAL="TyrandeLightofElune"


def catalog(roster,manifest,xml,wells):
    old,=[h for h in json.loads(pinned(roster,417280,HISTORICAL)) if h["id"]=="Tyrande"]
    abilities={a["id"]:a for a in old["abilities"]["Tyrande"]}
    check(set(abilities)=={MARK,HEAL,"TyrandeLunarFlare","TyrandeSentinelShot","TyrandeShadowstalk",
                           "TyrandeStarfall"} and "an enemy Vulnerable" in abilities[MARK]["description"]
          and "on an ally" in abilities[HEAL]["description"],"Historical role")
    rows=pinned(manifest,835023,INDEX).decode().splitlines()
    entry,=[s.split("\t") for s in rows if s.startswith(MEMBER+"\t")]
    raw=pinned(xml,145936,XML)
    check(entry[1:]==[md5(raw).hexdigest(),str(len(raw))],"Different 98858 content key")
    root=ET.fromstring(raw)
    unit,=root.findall(f"CUnit[@id='{ACTOR}']")
    ordered=[x.get("id") for x in root if x.tag.startswith("CAbil") and x.get("id")]
    check((ordered.index("TyrandeElunesChosen")-ordered.index(MARK),ordered.index(HEAL)-ordered.index(MARK))
          ==(669-668,674-668),"Different ability spacing")
    for name,slot in ((MARK,"Trait"),(HEAL,"Ability1")):
        path=f"CardLayouts/LayoutButtons[@Slot='{slot}'][@AbilCmd='{name},Execute']"
        check(unit.find(path) is not None and unit.find(f"AbilArray[@Link='{name}']") is not None,"Card")
    for name,exclusion in ((MARK,"Ally"),(HEAL,"Enemy"),("TyrandeElunesChosen","Enemy")):
        ability=root.find(f"CAbilEffectTarget[@id='{name}']")
        check(exclusion in ability.find("TargetFilters").get("value").split(";")[1].split(","),"Target side")
    pinned(wells,2240899,WELLS)
    with closing(MPQArchive(wells)) as archive:
        for path in read_member(archive,"(listfile)").decode().splitlines():
            if path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml"):
                for node in ET.fromstring(read_member(archive,path)):
                    if node.get("id") in (MARK,HEAL,ACTOR):
                        check(not node.tag.startswith("CAbil") and node.find("CardLayouts") is None
                              and node.find("AbilArray") is None,"Local card override")


def read(key,path):
    old=key in OLD
    build=41810 if old else 98858
    p=load_protocol(build) if old else target_protocol()
    pinned(path,(OLD if old else CURRENT)[key],key)
    with closing(MPQArchive(path)) as arc:
        head=p.decode_replay_header(arc.header["user_data_header"]["content"])
        v=head["m_version"]
        check([v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"]]==[build]*3
              and (old or head["m_ngdpRootKey"]["m_data"].hex()==ROOT),"Wrong client")
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        game=read_member(arc,"replay.game.events")
    setup,heroes,_=history(tr)
    users={u:v[1] for u,v in setup.items()}
    sides={users[s["m_userId"]]:s["m_teamId"] for s in slots if s.get("m_hero") and s["m_userId"] in users}
    casters={s["m_userId"] for s in slots if s.get("m_hero")==b"Tyrande" and s["m_control"]==2 and not s["m_observe"]}
    check(casters and all(heroes[users[u]][1]==ACTOR for u in casters),"Lobby actor")
    return p,tr,game,users,sides,casters


def measure(pair):
    key,path=pair
    p,tr,game,users,sides,casters=read(key,path)
    old=key in OLD
    mark,heal,bits=(115,351,18) if old else (668,674,22)
    states,owners=timeline(tr),OwnerHistory(tr)
    banks=defaultdict(set)
    last={}
    heroes=history(tr)[1]
    totals,roles,modes=Counter(),Counter(),Counter()
    for r,prev,frame in iter_frames(p,game):
        k,t,u=r["_eventid"],r["_gameloop"],r["_userid"]["m_userId"]
        if k in (25,28,29,101,102):
            last[u]=r
        if u in casters and k in (25,29,101,102):
            banks[u]=None
        if u in casters and k==28 and r["m_controlGroupId"]==10:
            d=r["m_delta"]
            if banks[u] is not None or d["m_removeMask"]=={"ZeroIndices":[]}:
                banks[u]=set(remove_items(sorted(banks[u] or ()),d["m_removeMask"]))|set(d["m_addUnitTags"])
        if k!=27 or not r["m_abil"]:
            continue
        ab=r["m_abil"]
        n=ab["m_abilLink"]
        if n==mark:
            check("TargetUnit" in r["m_data"],"Different target form on mark link")
            if u not in casters:
                # Exclude non-primary actors even when they have copied Tyrande.
                prior=last[u]
                check(old and heroes[users[u]][1]=="HeroAbathur" and prior["_eventid"]==28
                      and prior["m_controlGroupId"]==10 and prior["m_delta"]["m_removeMask"]=={"ZeroIndices":[]},
                      "Unexplained out-of-roster issuer")
                word,=prior["m_delta"]["m_addUnitTags"]
                selected=at(states[divmod(word,1<<bits)],t)
                check(selected[0]<t and selected[1:]==(ACTOR,users[u],True)
                      and encode_physical(p,r,prev)==frame,"Different alternate actor")
                totals["excluded_abathur_with_selected_tyrande"]+=1
                continue
            totals["physical"]+=1
        if u not in casters or "TargetUnit" not in r["m_data"]:
            continue
        actor=divmod(next(iter(banks[u] or ()),0),1<<bits)
        current=at(states.get(actor,()),t)
        if not (banks[u] and len(banks[u])==1 and current and current[0]<t and current[1:]==(ACTOR,users[u],True)):
            if n==mark:
                totals["unselected"]+=1
            continue
        if ab["m_abilCmdIndex"]!=0 or ab["m_abilCmdData"] is not None:
            continue
        if n==mark:
            check(r["m_sequence"] and all(r.get(f) is None for f in ("m_unitGroup","m_vector","m_otherUnit")),
                  "Other mark shape")
            totals["selected"]+=1
        check(encode_physical(p,r,prev)==frame and (old or native_encode([native_row(r,prev,p)])==frame),
              "Physical role witness")
        snap=r["m_data"]["TargetUnit"]
        obj=identity(t,snap["m_tag"],states,owners,bits)
        if not obj or obj[2]!=tuple(snap[c] for c in OWNER_FIELDS) or obj[2][0] not in sides:
            if n==mark:
                totals["unchecked_side"]+=1
            continue
        name=obj[1]
        enemy=sides[users[u]]!=sides[obj[2][0]]
        side="enemy" if enemy else "ally"
        roles[f"{n}/{side}"]+=1
        if n==mark:
            check(enemy,"Friendly mark target")
            totals["opposing"]+=1
            if name.startswith("Hero") and (snap["m_targetUnitFlags"],snap["m_timer"])==(111,0):
                modes[str(r["m_cmdFlags"])]+=1
    check(totals["selected"]==totals["physical"] and roles[f"{mark}/enemy"]>0
          and roles[f"{heal}/ally"]>0 and not roles[f"{heal}/enemy"],"Unexpected Tyrande assignment")
    return key,dict(build=41810 if old else 98858,game=digest(game),counts=totals,roles=roles,hero_modes=modes)


def controls(a):
    catalog(a.roster,a.manifest,a.xml,a.wells)
    files={digest(f.read_bytes()):f for f in a.references}
    check(set(files)==set(OLD)|set(CURRENT) and len(a.references)==6,"Wrong reference set")
    with ProcessPoolExecutor(a.workers) as pool:
        rows=dict(pool.map(measure,files.items()))
    check(len({x["game"] for x in rows.values()})==6 and all(rows[k]["hero_modes"]["256"] for k in OLD)
          and any(rows[k]["hero_modes"]["256"] for k in CURRENT),"Unsupported exact mode")
    return dict(source=SOURCE,historical_roster=HISTORICAL,current_xml=XML,current_manifest=INDEX,
                current_root=ROOT,local_map=WELLS,cases=rows,ability_execution_verified=False)


if __name__=="__main__":
    cli=ArgumentParser()
    for arg in ("roster","manifest","xml","wells","output"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("references",nargs="+",type=Path)
    cli.add_argument("--workers",type=int,default=3)
    args=cli.parse_args()
    report=controls(args)
    with args.output.open("xb") as f:
        f.write((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    for k,v in report["cases"].items():
        print(k[:8],v["counts"],v["roles"],v["hero_modes"])
