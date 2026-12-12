"""Translate the common primary empty-target order on a selected Greymane."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from anchored_closes_98858 import read_parent
from global_point_order_98785 import CORE,ABIL,UNIT
from greymane_orders_98858 import STOCK
from hero_snapshot_orders_98858 import living,mapped,selected_orders
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE,SOURCE_GAME_SHA256,check,digest,native_row,pinned
from match_selections import at,remove_items,timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import FAMILY,history
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical,iter_frames
from slam_inputs_98858 import emit
from tyrande_mark_98858 import fresh_keys
from unit_updates_98858 import geometry
from well_resources_98785 import WELLS

BASE=(280863,"5aa73848ec667d557767f07bee58c7d2b07a6d15bd27dcfbfe15a7133469f28d")
INDEX=(442408,"56807faa10491aec9aa320192076a2aac13ebb50237c9cad016a7a33775009ff")
OLD={"7efa1c335816eebe802747ae4b16252ed22fcd8387b09d24b115b2917542b52a":850813,
     "df78325ebf458d513d59bc5f25919561301dddb8ec6b03fe85b63918b703270f":455770}
CURRENT={"ba284ffc26a961d55723e67302a040b04c8d776bc81de4639538a58e64edfb36":907876,
         "753867de548a05be65a7c69f552e315689afe02ceb305aab9c9aad051b4fdf1c":1076260,
         "ba45a78b31631b1ef1e5ef6f318786e87c73a3feea8565e9231517f09847aa3d":1056436,
         "c0e162183032933ff84f7d900347a39778e7ec452ac2a886339d56fe1d02bfca":848442}
HERO="HeroGreymane"


def card(directory,genn,wells):
    root=directory/"mods"
    core=ET.fromstring(pinned(root/"core.stormmod/base.stormdata/gamedata/abildata.xml",15260,CORE))
    data=root/"heroesdata.stormmod/base.stormdata/gamedata"
    units=ET.fromstring(pinned(data/"unitdata.xml",188555,UNIT))
    defs=ET.fromstring(pinned(data/"abildata.xml",55071,ABIL))
    hero=ET.fromstring(pinned(genn,224724,STOCK)).find("CUnit[@id='HeroGreymane']")
    check(hero.get("parent")=="StormHeroMounted","Greymane inheritance")
    mounted=units.find("CUnit[@id='StormHeroMounted'][@parent='StormHero']")
    check(units.find("CUnit[@id='StormHero']/AbilArray[@Link='HoldFire']") is not None,"Hero ability")
    for slot,cmd in (("Stop","HoldFire,Stop"),("Hold","HoldFire,HoldFire"),("Dance","stop,Dance"),("Taunt","stop,Tease")):
        path=f"CardLayouts/LayoutButtons[@Slot='{slot}']"
        check(mounted.find(path+f"[@AbilCmd='{cmd}']") is not None and hero.find(path) is None,"Card conflict")
    check([x.get("id") for x in core if x.get("id")][-3:]==["stop","HoldFire","move"]
          and all(core.find(f"CAbilStop[@id='{n}']") is not None for n in ("stop","HoldFire"))
          and [x.get("index") for x in core.findall("CAbilStop[@default='1']/CmdButtonArray")][:2]==["Stop","HoldFire"],
          "Core command order")
    for name in ("stop","HoldFire"):
        check(defs.find(f"CAbilStop[@id='{name}']/SharedFlags[@index='AllowQuickCastCustomization'][@value='0']")
              is not None,"Shared flag")
    pinned(wells,2240899,WELLS)
    with closing(MPQArchive(wells)) as arc:
        for path in read_member(arc,"(listfile)").decode().splitlines():
            if path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml"):
                for node in ET.fromstring(read_member(arc,path)):
                    if node.get("id") in ("stop","HoldFire","StormHero","StormHeroMounted",HERO):
                        check(not node.tag.startswith("CAbil") and node.find("CardLayouts") is None
                              and not any(x.get("Link") in ("stop","HoldFire") for x in node.findall("AbilArray")),
                              "Map command override")


def exact(r):
    return (r["m_abil"]==dict(m_abilLink=23,m_abilCmdIndex=0,m_abilCmdData=None)
            and r["m_cmdFlags"]==256 and r["m_data"]=={"None":None}
            and type(r["m_sequence"]) is int and r["m_sequence"]>0
            and all(r.get(f) is None for f in ("m_unitGroup","m_vector","m_otherUnit")))


def scan(pair):
    key,path=pair
    old=key in OLD
    build,bits=(41810,18) if old else (98858,22)
    p=load_protocol(41810) if old else target_protocol()
    pinned(path,(OLD|CURRENT)[key],key)
    with closing(MPQArchive(path)) as arc:
        head=p.decode_replay_header(arc.header["user_data_header"]["content"])
        v=head["m_version"]
        check([v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"]]==[build]*3
              and (old or head["m_ngdpRootKey"]["m_data"].hex()==ROOT),"Wrong client")
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        raw=read_member(arc,"replay.game.events")
    users={r["m_userId"]:r["m_playerId"] for r in tr if r["_eventid"]==9}
    greymanes={s["m_userId"] for s in slots if s.get("m_hero")==b"Greymane" and s["m_control"]==2 and not s["m_observe"]}
    states=timeline(tr)
    banks=defaultdict(set)
    physical,selected,greymane=Counter(),Counter(),Counter()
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
        if k!=27 or not r["m_abil"] or r["m_abil"]["m_abilLink"] not in (22,23):
            continue
        link,index=r["m_abil"]["m_abilLink"],r["m_abil"]["m_abilCmdIndex"]
        check(r["m_data"]=={"None":None} and encode_physical(p,r,prev)==frame
              and (old or native_encode([native_row(r,prev,p)])==frame),"Physical control order")
        physical[f"{link}/{index}/{r['m_cmdFlags']}"]+=1
        if not banks[u] or len(banks[u])!=1:
            continue
        state=at(states.get(divmod(next(iter(banks[u])),1<<bits),()),t)
        if not state or state[0]>=t or state[2:]!=(users[u],True):
            continue
        if exact(r):
            selected[state[1]]+=1
        if u in greymanes and state[1]==HERO:
            greymane[f"{link}/{index}/{r['m_cmdFlags']}"]+=1
    return key,dict(physical=physical,selected_primary_256=selected,greymane=greymane)


def evidence(results):
    for group,expected in ((OLD,{(23,0),(23,3),(23,4)}),(CURRENT,{(23,0),(23,1),(22,3),(22,4)})):
        shapes={tuple(map(int,s.split("/")[:2])) for key in group for s in results[key]["physical"]}
        check(shapes==expected,"Command family split")
        check(sum(results[key]["greymane"]["23/0/256"] for key in group)>0,"Missing same-hero primary")
    check(any(results[key]["greymane"]["23/4/260"] for key in OLD)
          and any(results[key]["greymane"]["23/1/33554688"] for key in CURRENT),"Secondary actor indices")


def project(a):
    parent=read_parent(a.parent,BASE,INDEX,target_protocol())
    occupied={(r["_userid"]["m_userId"],r["m_sequence"]) for r in parent.values() if r["_eventid"] in FAMILY}
    card(a.global_catalogs,a.genn,a.wells)
    files={digest(f.read_bytes()):f for f in a.references}
    check(set(files)==set(OLD)|set(CURRENT) and len(a.references)==6,"Wrong references")
    with ProcessPoolExecutor(a.workers) as pool:
        results=dict(pool.map(scan,sorted(files.items())))
    evidence(results)
    binding,geo=geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
    p,raw,users,_,conflicts=windows(a.source,a.intervals)
    check(digest(raw)==SOURCE_GAME_SHA256,"Source member")
    with closing(MPQArchive(a.source)) as arc:
        states=timeline(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    histories,frames=history(p,raw)
    chosen=[]
    for u,items in histories.items():
        fresh=set(fresh_keys(items))
        for i,r,actor,anchor in selected_orders(items):
            if (r["m_abil"] or {}).get("m_abilLink") not in (22,23):
                continue
            check(exact(r) and i not in parent and i in fresh and (u,r["m_sequence"]) not in occupied,"Issue shape or key")
            check(anchor in parent and actor in geo[7] and geo[7][actor][0]==HERO and mapped(actor,parent[anchor],u)
                  and living(actor,users[u],r["_gameloop"],states,geo[7],conflicts),"Selection or life")
            prev,frame=frames[i]
            check(encode_physical(p,r,prev)==frame and {delete_zero_bit(r["m_cmdFlags"],b) for b in range(9,15)}=={256},
                  "Historical bytes or flags")
            chosen.append((i,dict(r,m_vector=None)))
    check(len(chosen)==13,"TEN scope")
    report=dict(source=SOURCE,baseline=len(parent),build=98858,root=ROOT,map_sha256=binding["map_sha256"],
                controls=results,ability_link=23,index=0,flags=256,actor=HERO,
                execution_verified=False,synchronization_verified=False,playback_verified=False,
                **emit(sorted(chosen),a.output))
    (a.output/"receipt.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    return report


if __name__=="__main__":
    cli=ArgumentParser()
    for name in ("source","gate","wells","curve","catalogs","intervals","global_catalogs","genn","parent","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("references",nargs=6,type=Path)
    cli.add_argument("--workers",type=int,default=2)
    print(json.dumps(project(cli.parse_args()),sort_keys=True))
