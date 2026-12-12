"""Project physical Dragon Knight inputs without projecting vehicle state or upkeep."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from anchored_closes_98858 import read_parent
from brightwing_support_98858 import EXTRA
from common_attack_orders_98858 import resolve
from command_snapshot_owners import OwnerHistory, OWNER_FIELDS
from encoders import encode_tracker_events
from fractional_slam_98858 import report_file
from global_point_order_98785 import ABIL, UNIT
from initial_talent_tracker import history
from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned
from match_selections import at, timeline, remove_items
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical, iter_frames
from slam_inputs_98858 import emit
from target_clicks_98858 import CONTROL_RECEIPT
from unit_issues_98785 import identity
from unit_updates_98858 import geometry
from well_resources_98785 import WELLS

BASE = (259379,"f42ee07e6a0ce03d8c8294e3d123a153f1cb2f95bb289c88ceca8d4c5c7de717")
LEDGER = (417485,"c267f83bc10a818cf780118971e679c6fa0cc2c1df66ad9f257661b052b2d316")
MAPS = {41810:"e0a58745837b3b5351015c933560dbffb178d747009d2d57b4153ef425cf7250",
        98858:"f557190f8aaab160789272ce086b8b69d6a8037b152de150332603dae3dc098f"}
CASES = {SOURCE:635140,
    "24227a6540853e7b2ec21a1b5bcf22708fb4d8aeeb0f0d5ed87ef2a03454e27a":1510004,
    "d8e531923e8e9c91773085c1dcda6ef404a81503a21ce1d41032d591b3ab942e":1273855}
PUNT, FIRE = "VehicleDragonPunt","VehicleDragonFireBreath"
NEW = {274:89,286:98}


def catalog(directory,wells):
    root=directory/"mods/heroesdata.stormmod/base.stormdata/gamedata"
    units=ET.fromstring(pinned(root/"unitdata.xml",188555,UNIT))
    defs=ET.fromstring(pinned(root/"abildata.xml",55071,ABIL))
    order=[x.get("id") for x in defs if x.get("id") and x.tag.startswith("CAbil")]
    check(order.index(FIRE)-order.index(PUNT)==98-89,"Ability spacing differs")
    vehicle=units.find("CUnit[@id='VehicleDragon']")
    for slot,name,face,effect in (("Ability1",FIRE,"DragonKnightFireBreath","DragonFireBreathSet"),
                                   ("Ability2",PUNT,"DragonKnightBullRush","DragonKnightBullRushCastPersistent")):
        path=f"CardLayouts/LayoutButtons[@Slot='{slot}'][@Face='{face}'][@AbilCmd='{name},Execute']"
        ability=defs.find(f"CAbilEffectTarget[@id='{name}']")
        check(vehicle.find(f"AbilArray[@Link='{name}']") is not None and vehicle.find(path) is not None
              and ability.find("Effect").get("value")==effect,"Different command card or effect")
    check(defs.find(f"CAbilEffectTarget[@id='{PUNT}']/TargetFilters").get("value")==
          "Heroic,Visible;Self,Player,Ally,Minion,Missile,Stasis,Dead,Hidden,Invulnerable,Summoned",
          "Punt target filter")
    pinned(wells,2240899,WELLS)
    with closing(MPQArchive(wells)) as archive:
        for path in read_member(archive,"(listfile)").decode().splitlines():
            if path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml"):
                for node in ET.fromstring(read_member(archive,path)):
                    if node.get("id") in (PUNT,FIRE,"VehicleDragon"):
                        check(not node.tag.startswith("CAbil") and node.find("CardLayouts") is None
                              and node.find("AbilArray") is None,"Local card override")


def activation(tr,raw,p,teams,old):
    times={}
    tags=set()
    changes=[]
    offset=prev=0
    for e in tr:
        t,k=e["_gameloop"],e["_eventid"]
        tag=e.get("m_unitTagIndex"),e.get("m_unitTagRecycle")
        verify=False
        if e.get("m_eventName")==b"DragonKnightActivated":
            team,=[x["m_value"] for x in e["m_fixedData"] if x["m_key"]==b"TeamID"]
            check(t not in times and team in (4096,8192),"Unexpected activation stat")
            times[t]=team//4096-1
            verify=True
        if k==1 and e["m_unitTypeName"]==b"VehicleDragon":
            check(e["m_controlPlayerId"]==0 and tag not in tags,"Vehicle not born neutral")
            tags.add(tag)
        if tag in tags and k in (1,2,3):
            verify=True
            if k==3 and e["m_controlPlayerId"] in teams:
                changes.append((t,tag,e["m_controlPlayerId"],e["m_upkeepPlayerId"]))
        n,rem=divmod(e["_bits"],8)
        check(n>0 and not rem,"Tracker alignment")
        if verify:
            check(encode_tracker_events([dict(strip(e),_gameloop=t-prev)],p)==raw[offset:offset+n],
                  "Tracker witness differs")
        prev,offset=t,offset+n
    check(offset==len(raw) and len(changes)==len(times)==len(tags)==4
          and {tag for _,tag,_,_ in changes}==tags and {t for t,_,_,_ in changes}==set(times),
          "Unmatched activation")
    result={}
    for t,tag,owner,upkeep in changes:
        check(teams[owner]==times[t] and upkeep==(owner if old else 11+times[t]),"Activation team or upkeep")
        result[tag]=(t,owner)
    return result


def observe(pair):
    key,path=pair
    old=key==SOURCE
    build,bits=(41810,18) if old else (98858,22)
    p=load_protocol(41810) if old else target_protocol()
    pinned(path,CASES[key],key)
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
    tr=list(p.decode_replay_tracker_events(tracker))
    setup=history(tr)[0]
    teams={setup[s["m_userId"]][1]:s["m_teamId"] for s in slots if s.get("m_hero") and s["m_userId"] in setup}
    activated=activation(tr,tracker,p,teams,old)
    pilots={u:value[1] for u,value in setup.items() if value[1] in {v[1] for v in activated.values()}}
    states,owners=timeline(tr),OwnerHistory(tr)
    selected=defaultdict(set)
    shapes=Counter()
    records=[]
    used=set()
    ids=set(NEW) if old else set(NEW.values())
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        t,u,k=r["_gameloop"],r["_userid"]["m_userId"],r["_eventid"]
        if u in pilots and k in (28,29):
            check(k==28 and r["m_controlGroupId"]==10 and encode_physical(p,r,prev)==frame,
                  "Unverified pilot selection")
            d=r["m_delta"]
            selected[u]=set(remove_items(sorted(selected[u]),d["m_removeMask"]))|set(d["m_addUnitTags"])
        if k!=27 or not r["m_abil"]:
            continue
        n=r["m_abil"]["m_abilLink"]
        tag=divmod(next(iter(selected[u]),0),1<<bits)
        state=at(states.get(tag,()),t)
        controlling=(u in pilots and len(selected[u])==1 and state and state[0]<t and
                     state[1:]==("VehicleDragon",pilots[u],True) and activated.get(tag)==(state[0],pilots[u]))
        if n not in ids:
            continue
        check(controlling and r["m_abil"]==dict(m_abilLink=n,m_abilCmdIndex=0,m_abilCmdData=None)
              and all(r.get(f) is None for f in ("m_unitGroup","m_vector","m_otherUnit"))
              and type(r["m_sequence"]) is int and 1<=r["m_sequence"]<=2**32
              and encode_physical(p,r,prev)==frame,"Wrong dragon actor or payload")
        shape="TargetPoint" if n in (286,98) else "TargetUnit"
        check(set(r["m_data"])=={shape},"Unexpected target form")
        obj=None
        if shape=="TargetUnit":
            snap=r["m_data"][shape]
            obj=identity(t,snap["m_tag"],states,owners,bits)
            check(obj and obj[1].startswith("Hero") and tuple(snap[c] for c in OWNER_FIELDS)==obj[2]
                  and teams[obj[2][0]]!=teams[pilots[u]] and (snap["m_targetUnitFlags"],snap["m_timer"])==(111,0),
                  "Unknown opposing hero")
        if not old:
            check(native_encode([native_row(r,prev,p)])==frame,"Current frame differs")
        else:
            records.append((i,strip(r),obj))
        shapes[n,r["m_cmdFlags"]]+=1
        used.add(tag)
    return key,shapes,records,len(used)


def generate(a):
    catalog(a.global_catalogs,a.wells)
    parent=read_parent(a.parent,BASE,LEDGER,target_protocol())
    files={digest(f.read_bytes()):f for f in [a.source,*a.references]}
    check(set(files)==set(CASES) and len(files)==1+len(a.references)
          and digest(a.source.read_bytes())==SOURCE,"Wrong cohort")
    with ProcessPoolExecutor(a.workers) as pool:
        future=[pool.submit(observe,(k,files[k])) for k in CASES]
        binding,geo=geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
        evidence={k:(counts,rows,used) for k,counts,rows,used in [f.result() for f in future]}
    old,orders,_=evidence[SOURCE]
    check(old=={(274,256):12,(286,256):22} and all(v[2]==4 for v in evidence.values()),
          "Changed Dragon Knight cohort")
    good,bad=Counter(),Counter()
    for c in [*report_file(a.clicks,CONTROL_RECEIPT)["controls"],report_file(a.extra,EXTRA)["control"]]:
        good.update(c["exact_ordinary_lives"])
        bad.update(c["different_ordinary_lives"])
    types=report_file(a.issues,"171396339df7890662bf3292140911dd2129b742baf80f877f96cdfe99b2aa54")["confirmed_source_snapshot_types"]
    witnesses=Counter()
    for row in parent.values():
        if row["_eventid"]==27 and row["m_abil"] and "TargetUnit" in row["m_data"]:
            snap=row["m_data"]["TargetUnit"]
            tag=divmod(snap["m_tag"],1<<22)
            if tag in geo[7] and (snap["m_targetUnitFlags"],snap["m_timer"])==(111,0):
                name=geo[7][tag][0]
                witnesses[name,snap["m_snapshotUnitLink"]]+=1
    translated=[]
    roles,excluded=Counter(),Counter()
    for i,r,obj in orders:
        flags,={delete_zero_bit(r["m_cmdFlags"],b) for b in range(9,15)}
        n=NEW[r["m_abil"]["m_abilLink"]]
        check(i not in parent and flags==256 and all(v[0][n,flags]>0 for k,v in evidence.items() if k!=SOURCE),
              "Existing ordinal or unknown mode")
        payload=r["m_data"]
        if obj:
            snapshot=resolve(r,obj,geo,witnesses,good,bad)
            name=obj[1]
            if (snapshot is None or name not in types or types[name]["matched_implicit_issues"]<=0
                    or types[name]["type_link"]!=snapshot["m_snapshotUnitLink"]):
                excluded[name]+=1
                continue
            payload={"TargetUnit":snapshot}
            roles[name]+=1
        else:
            roles["point"]+=1
        translated.append((i,dict(r,m_abil=dict(r["m_abil"],m_abilLink=n),m_cmdFlags=flags,m_data=payload,m_vector=None)))
    check(roles["point"]==22 and roles.total()==len(translated),"Point issue accounting")
    report=dict(source=SOURCE,baseline=len(parent),map_sha256=binding["map_sha256"],roles=roles,
                evidence={k:dict(active_dragons=v,counts={f"{n}/{f}":c for (n,f),c in m.items()})
                          for k,(m,_,v) in evidence.items()},
                excluded=excluded,vehicle_state_projected=False,cast_execution_verified=False,
                synchronization_verified=False,playback_verified=False,**emit(translated,a.output))
    (a.output/"receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(roles,excluded,report["game_sha256"])


if __name__=="__main__":
    parser=ArgumentParser()
    for name in ("source","gate","wells","curve","catalogs","clicks","extra","global_catalogs","issues","parent","output"):
        parser.add_argument(name,type=Path)
    parser.add_argument("references",nargs="+",type=Path)
    parser.add_argument("--workers",type=int,default=3)
    generate(parser.parse_args())
