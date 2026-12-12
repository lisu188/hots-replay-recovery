"""Ordinary Greymane orders on the shared, non-continuous point/unit command."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from anchored_closes_98858 import read_parent
from command_snapshot_owners import OwnerHistory, OWNER_FIELDS
from fractional_slam_98858 import report_file
from global_point_order_98785 import CORE, ABIL, UNIT, AI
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
from slam_height_controls_98858 import heights
from slam_inputs_98858 import emit
from target_clicks_98858 import CONTROL_RECEIPT
from unit_issues_98785 import identity,pack
from unit_updates_98858 import geometry, json_report
from well_resources_98785 import WELLS

BASE = (255507,"a454b297e4a933a8cc2d8e3e48b3a0a80f5bfd24267b13e739cfd93772cb0ab5")
LEDGER = (415000,"4aa44e1fe33dae530b2acac3631f0034ef48e9357c7d625a123d34596d4ed21c")
MIXED = "24227a6540853e7b2ec21a1b5bcf22708fb4d8aeeb0f0d5ed87ef2a03454e27a"
ORDINARY = "d8e531923e8e9c91773085c1dcda6ef404a81503a21ce1d41032d591b3ab942e"
CASES = {SOURCE:635140,MIXED:1510004,ORDINARY:1273855,
         "2b50eb34c9c090401330c699a3a89662bcc24eaab3e10c33a95dd56e04936172":1195277,
         "aa1bbeb5ac8c30a77434b701faefe3d54882cb888b533e6282934ab334cd7ca9":1083065,
         "61eb4dbe95e4593a77f722e479c6bc015f6d0ec625b2329c088e1f559e4e996a":1498480}


def catalog(directory,library,wells):
    root=directory/"mods"
    core=ET.fromstring(pinned(root/"core.stormmod/base.stormdata/gamedata/abildata.xml",15260,CORE))
    data=root/"heroesdata.stormmod/base.stormdata/gamedata"
    heroes=ET.fromstring(pinned(data/"abildata.xml",55071,ABIL))
    units=ET.fromstring(pinned(data/"unitdata.xml",188555,UNIT))
    ai=pinned(library,163461,AI).decode("utf-8-sig")
    for role,ability,index in [("Move","move",0),("AcquireMove","move",3),("Attack","attack",0)]:
        check(f'libAIAI_gv_aI{role}Abil = AbilityCommand("{ability}", {index});' in ai,"AI index")
    check([node.get("id") for node in core if node.get("id")][-3:]==["stop","HoldFire","move"],
          "Core order declarations")
    buttons=units.findall("CUnit[@id='StormHeroMounted']/CardLayouts/LayoutButtons")
    check({"attack,Execute","move,AcquireMove"}<={b.get("AbilCmd") for b in buttons if b.get("Slot")=="Attack"},
          "Mounted hero card")
    for cls,name,button in [("CAbilMove","move","Move"),("CAbilAttack","attack","Execute")]:
        generic=core.find(f"{cls}[@default='1']/CmdButtonArray[@index='{button}']")
        shared=heroes.find(f"{cls}[@id='{name}']")
        continuous=generic.find("Flags[@index='Continuous'][@value='1']") is not None
        update=shared.find("Flags[@index='UpdateTarget'][@value='1']") is not None
        check(continuous==update==(name=="move"), "Continuous or target update behavior")
    check(heroes.find("CAbilAttack[@id='attack']/SupportedFilters").get("value")=="-;Player,Ally",
          "Attack filter")
    pinned(wells,2240899,WELLS)
    with closing(MPQArchive(wells)) as arc:
        for path in read_member(arc,"(listfile)").decode().splitlines():
            if path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml"):
                for node in ET.fromstring(read_member(arc,path)):
                    check(not (node.tag.startswith("CAbil") and node.get("id") in ("move","attack")),
                          "Adapted map overrides command")


def observe(pair):
    key,path=pair
    old=key==SOURCE
    build,bits=(41810,18) if old else (98858,22)
    p=load_protocol(41810) if old else target_protocol()
    pinned(path,CASES[key],key)
    with closing(MPQArchive(path)) as arc:
        h=p.decode_replay_header(arc.header["user_data_header"]["content"])
        v=h["m_version"]
        check([v["m_build"],v["m_baseBuild"],h["m_dataBuildNum"]]==[build]*3 and
              (old or h["m_ngdpRootKey"]["m_data"].hex()==ROOT),"Wrong client")
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        body=read_member(arc,"replay.game.events")
    setup=history(tr)[0]
    side={setup[s["m_userId"]][1]:s["m_teamId"] for s in slots if s.get("m_hero") and s["m_userId"] in setup}
    side.update({11:0,12:1})
    actors={s["m_userId"]:setup[s["m_userId"]][1] for s in slots if s.get("m_hero")==b"Greymane"
            and s["m_control"]==2 and not s["m_observe"]}
    states,owners=timeline(tr),OwnerHistory(tr)
    sel=defaultdict(set)
    shapes,seen,typed,counts=Counter(),Counter(),Counter(),Counter()
    prior,tracked={},{}
    rows=[]
    for i,(r,prev,frame) in enumerate(iter_frames(p,body)):
        t,u,k=r["_gameloop"],r["_userid"]["m_userId"],r["_eventid"]
        if u in actors and k in (28,29):
            check(k==28 and r["m_controlGroupId"]==10,"Selection bank")
            delta=r["m_delta"]
            sel[u]=set(remove_items(sorted(sel[u]),delta["m_removeMask"]))|set(delta["m_addUnitTags"])
        if k==103 and r["m_state"] and prior.get(u)==31:
            check(old and r["m_state"]==1,"Unexpected nonzero manager state")
            counts["old_state1"]+=1
        if not old and k in (104,105) and (u,r["m_sequence"]) in tracked:
            n=tracked[u,r["m_sequence"]]
            check(n==24 and k==104 and encode_physical(p,r,prev)==frame,"Different update class")
            counts["point_updates_24"]+=1
            if u in actors:
                counts["greymane_updates_24"]+=1
        if k!=27:
            continue
        n=prior[u]=(r["m_abil"] or {}).get("m_abilLink")
        seq=r["m_sequence"]
        if not old and seq:
            seen[u,seq]+=1
        if n not in ((31,) if old else (24,26)):
            continue
        kind,=r["m_data"]
        flags=r["m_cmdFlags"]
        check(r["m_abil"]==dict(m_abilLink=n,m_abilCmdIndex=0,m_abilCmdData=None)
              and all(r.get(f) is None for f in ("m_unitGroup","m_vector","m_otherUnit"))
              and kind in ("TargetPoint","TargetUnit") and type(seq) is int and seq>0
              and encode_physical(p,r,prev)==frame,"Issue shape")
        if not old:
            check(native_encode([native_row(r,prev,p)])==frame,"Native issue")
            tracked[u,seq]=n
        if n==24:
            check(kind=="TargetPoint" and flags & (1<<19),"Move shape")
        else:
            check(not flags & (1<<(20 if old else 19)), "Unexpected continuous bit")
        counts[f"{n}/{kind}"]+=1
        obj=None
        if kind=="TargetUnit":
            snap=r["m_data"][kind]
            obj=identity(t,snap["m_tag"],states,owners,bits)
            if obj:
                pair=tuple(snap[c] for c in OWNER_FIELDS)
                if obj[2]!=pair or pair[0] not in side:
                    obj=None
                else:
                    check(side[pair[0]]!=side[setup[u][1]],"Allied unit")
                    if flags==256 and (snap["m_targetUnitFlags"],snap["m_timer"])==(111,0):
                        typed[obj[1],snap["m_snapshotUnitLink"]]+=1
        if u not in actors:
            continue
        word=next(iter(sel[u]),0)
        state=at(states.get(divmod(word,1<<bits),()),t)
        if len(sel[u])!=1 or not state or state[0]>=t or state[1:]!=("HeroGreymane",actors[u],True):
            counts["greymane_caster_boundary"]+=1
            continue
        shapes[n,kind,flags]+=1
        if old:
            rows.append((i,strip(r),obj))
    check(old or all(seen[k]==1 for k in tracked),"Repeated issue key")
    return key,counts,shapes,typed,rows


def resolve(row,obj,geo,witnesses,good,bad,*,brightwing=False):
    if not obj:
        return None
    tag,name,pair=obj
    owners,peers,labels,reverse,selections,fixed,ends,heroes,cut,plane=geo
    t,u=row["_gameloop"],row["_userid"]["m_userId"]
    src=row["m_data"]["TargetUnit"]
    current={link for n,link in witnesses if n==name}
    if not 0<t<cut or len(current)!=1:
        return None
    new,=current
    old=src["m_snapshotUnitLink"]
    if {n for n,link in witnesses if link==new}!={name} or reverse[old]!={name} or labels[name]!={old}:
        return None
    if tag in fixed:
        target,xyz,owner=fixed[tag]
        if (target,owner)!=(name,pair) or t>=ends.get(tag,cut+1):
            return None
    elif tag in heroes:
        target,owner,pred,physical=heroes[tag]
        life=at(pred,t)
        if ((target,owner)!=(name,pair) or not life or not life[1] or life[0]>=t or life!=at(physical,t)
                or not good[name] or bad[name] or selections[name]!={old}):
            return None
        xyz=tuple(src["m_snapshotPoint"][k] for k in "xyz")
        other={v for uid,points in peers[tag,t].items() if uid!=u for v in points}
        x,y,z=xyz
        if other and other!={xyz} or not(0<=x<(plane.width-1)*4096 and 0<=y<(plane.height-1)*4096):
            return None
        if brightwing and name!="HeroFaerieDragon":
            return None
        if heights(plane,x,y)[0]+(4096 if brightwing else 0)!=z:
            return None
    else:
        return None
    live,status=owners.lookup(src["m_tag"],t,18)
    expected=dict(m_targetUnitFlags=111,m_timer=0,m_tag=pack(*tag,18),m_snapshotUnitLink=old,
                  **dict(zip(OWNER_FIELDS,pair)),m_snapshotPoint=dict(zip("xyz",xyz)))
    if live!=pair or status not in ("alive","revived") or expected!=src:
        return None
    return dict(src,m_tag=pack(*tag,22),m_snapshotUnitLink=new)


def generate(a):
    catalog(a.global_catalogs,a.ai,a.wells)
    parent=read_parent(a.parent,BASE,LEDGER,target_protocol())
    files={digest(f.read_bytes()):f for f in [a.source,*a.references]}
    check(set(files)==set(CASES) and len(files)==1+len(a.references)
          and digest(a.source.read_bytes())==SOURCE,"Wrong cohort")
    with ProcessPoolExecutor(a.workers) as pool:
        future=[pool.submit(observe,(k,files[k])) for k in CASES]
        binding,geo=geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
        evidence={k:(counts,modes,typed,rows) for k,counts,modes,typed,rows in [f.result() for f in future]}
    counts,old,_,orders=evidence[SOURCE]
    counts24,dual,_,_=evidence[MIXED]
    ordinary=evidence[ORDINARY][1]
    check(old=={(31,"TargetPoint",256):121,(31,"TargetUnit",256):94} and counts["old_state1"]==428
          and counts24["greymane_updates_24"]==12321 and dual[24,"TargetPoint",0x180100]==1613
          and dual[26,"TargetPoint",0x100100]==426 and dual[26,"TargetUnit",0x100100]==374
          and ordinary[26,"TargetPoint",256]==440 and ordinary[26,"TargetUnit",256]==362,
          "Class or mode witness changed")
    native=sum((entry[2] for key,entry in evidence.items() if key!=SOURCE),Counter())
    good,bad=Counter(),Counter()
    for c in report_file(a.clicks,CONTROL_RECEIPT)["controls"]:
        good.update(c["exact_ordinary_lives"])
        bad.update(c["different_ordinary_lives"])
    translated=[]
    roles=Counter()
    for i,r,obj in orders:
        shape,=r["m_data"]
        flags,={delete_zero_bit(r["m_cmdFlags"],b) for b in range(9,15)}
        check(i not in parent and flags==256 and ordinary[26,shape,flags]>0,"Existing ordinal or unknown mode")
        payload=r["m_data"]
        if shape=="TargetUnit":
            snapshot=resolve(r,obj,geo,native,good,bad)
            if snapshot is None:
                continue
            payload={"TargetUnit":snapshot}
            roles[obj[1]]+=1
        else:
            roles["point"]+=1
        event=dict(r,m_abil=dict(r["m_abil"],m_abilLink=26),m_cmdFlags=flags,m_data=payload,m_vector=None)
        translated.append((i,event))
    check(roles["point"]==121 and roles.total()==len(translated),"Point issue accounting")
    report=dict(source=SOURCE,baseline=len(parent),map_sha256=binding["map_sha256"],roles=roles,
                evidence={k:dict(counts=c,selected_greymane={f"{n}/{kind}/{f}":v for (n,kind,f),v in m.items()})
                          for k,(c,m,_,_) in evidence.items()},
                withheld=253-len(translated),attack_execution_verified=False,
                synchronization_verified=False,playback_verified=False,**emit(translated,a.output))
    (a.output/"receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(roles,report["game_sha256"])


if __name__=="__main__":
    parser=ArgumentParser()
    for name in ("source","gate","wells","curve","catalogs","clicks","global_catalogs","ai","parent","output"):
        parser.add_argument(name,type=Path)
    parser.add_argument("references",nargs="+",type=Path)
    parser.add_argument("--workers",type=int,default=3)
    generate(parser.parse_args())
