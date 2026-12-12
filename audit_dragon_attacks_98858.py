"""Audit Dragon orders from physical ownership intervals, selection histories and reference signals."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path

import audit_hero_snapshot_orders_98858 as hero
from audit_kael_bomb_targets_98858 import physical
from command_authored_xy import fixed
from command_snapshot_owners import OwnerHistory
from dragon_attacks_98858 import BASE,INDEX,CONTROLS
from encoders import encode_game_events
from literal_inputs_98785 import SOURCE,SOURCE_GAME_SHA256,DRAGON_PACKAGE,check,digest,native_row,pinned
from map_startup_identity import parse_objects
from match_selections import at,timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode,iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames
from well_resources_98785 import WELLS


def inspect(job):
    key,path,package=job
    old=key==SOURCE
    bits=18 if old else 22
    p=load_protocol(41810) if old else target_protocol()
    pinned(path,635140 if old else CONTROLS[key],key)
    pinned(package,2240899 if old else 2228175,WELLS if old else DRAGON_PACKAGE)
    game,tr,_,_,header=physical(path,p)
    v=header["m_version"]
    check([v["m_build"],v["m_baseBuild"],header["m_dataBuildNum"]]==[41810 if old else 98858]*3
          and (digest(game)==SOURCE_GAME_SHA256 if old else header["m_ngdpRootKey"]["m_data"].hex()==ROOT),
          "Unexpected recording")
    with closing(MPQArchive(path)) as arc:
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    users={r["m_userId"]:r["m_playerId"] for r in tr if r["_eventid"]==9}
    sides={r["m_playerId"]:slots[r["m_slotId"]]["m_teamId"] for r in tr if r["_eventid"]==9}
    with closing(MPQArchive(package)) as arc:
        objects=parse_objects(read_member(arc,"Objects"))
        grid=read_member(arc,"t3SyncHeightMap")
    statue,=[(i,1) for i,obj in enumerate(objects) if obj.unit_type=="VehicleDragon"]
    states=timeline(tr)
    check(states[statue][0]==(0,"VehicleDragon",0,True),"Opening statue")
    activated={r["_gameloop"] for r in tr if r.get("m_eventName")==b"DragonKnightActivated"}
    periods={}
    for r in tr:
        t=r["_gameloop"]
        if r["_eventid"]!=3 or t not in activated or r["m_controlPlayerId"] not in sides:
            continue
        tag=(r["m_unitTagIndex"],r["m_unitTagRecycle"])
        owner=r["m_controlPlayerId"]
        changes=states[tag]
        if changes[0][1]!="VehicleDragon":
            continue
        end=next((x[0] for x in changes if x[0]>t),tr[-1]["_gameloop"])
        check(tag not in periods and at(changes,t)==(t,"VehicleDragon",owner,True)
              and r["m_upkeepPlayerId"]==(owner if old else 11+sides[owner]),"Pilot change")
        periods[tag]=(t,end,owner)
    check(set(x[0] for x in periods.values())==activated,"Missing activation")
    begin,end,pilot=periods[statue]
    bank,anchors=defaultdict(list),{}
    typed=Counter()
    shapes=defaultdict(set)
    keys,highest=Counter(),Counter()
    positions=defaultdict(set)
    rows=[]
    for i,(r,prev,frame) in enumerate(iter_frames(p,game)):
        t,k,u=r["_gameloop"],r["_eventid"],r["_userid"]["m_userId"]
        if k in (25,29,101,102):
            bank[u]=None
        if k==28 and r["m_controlGroupId"]==10:
            try:
                bank[u]=hero.selection(bank[u],r["m_delta"])
            except (ValueError,KeyError):
                bank[u]=None
            anchors[u]=i
        if k not in (27,103,104,105):
            continue
        seq=r.get("m_sequence") or 0
        high=highest[u]
        highest[u]=max(high,seq)
        keys[u,seq]+=1
        snap=r["m_target"] if k==105 else r["m_data"].get("TargetUnit") if k==27 else None
        if snap:
            positions[snap["m_tag"],t].add(tuple(snap["m_snapshotPoint"][c] for c in "xyz"))
        if k!=27:
            continue
        actor=bank[u][0] if bank[u] and len(bank[u])==1 else None
        start,finish,owner=periods.get(divmod(actor or 0,1<<bits),(0,0,None))
        driving=bool(start<t<finish and users[u]==owner)
        received=bool(snap and divmod(snap["m_tag"],1<<bits)==statue and begin<t<end)
        if not (received or driving):
            continue
        n=(r["m_abil"] or {}).get("m_abilLink")
        flags=r["m_cmdFlags"]
        if not old:
            check(native_encode([native_row(r,prev,p)])==frame,"Current frame")
        if driving and n is not None:
            shapes[n].update(r["m_data"])
            if flags==256:
                typed[n,next(iter(r["m_data"]))]+=1
        if received:
            pair=(pilot,pilot if old else 11+sides[pilot])
            check(hero.snapshot_agrees(snap,pair),"Pilot and upkeep in snapshot")
            typed["opening",snap["m_snapshotUnitLink"]]+=1
            if (not old and sides[users[u]]!=sides[pilot] and
                    hero.height(grid,snap["m_snapshotPoint"]["x"],snap["m_snapshotPoint"]["y"])==snap["m_snapshotPoint"]["z"]):
                typed["enemy",flags]+=1
        if old and actor and seq>high:
            rows.append((i,strip(r),prev,frame,actor,anchors[u],driving,received))
    dual,=[link for link,forms in shapes.items() if forms=={"TargetUnit","TargetPoint"}]
    unit,={link for category,link in typed if category=="opening"}
    if old:
        return dual,unit,rows,(tr,users,sides,states,pilot,positions,keys,grid,objects)
    return dual,unit,typed


def rebuild(a):
    files={digest(f.read_bytes()):f for f in a.controls}
    check(set(files)==set(CONTROLS) and len(a.controls)==3,"References")
    with ProcessPoolExecutor(a.workers) as pool:
        results=list(pool.map(inspect,[(k,f,a.stock) for k,f in files.items()]))
    (target,unit),={(n,v) for n,v,_ in results}
    totals=sum((c for _,_,c in results),Counter())
    check(all(totals[k] for k in ((target,"TargetUnit"),(target,"TargetPoint"),("enemy",256),("enemy",0x80108))),
          "Current witness")
    source,old_unit,rows,context=inspect((SOURCE,a.source,a.wells))
    tr,users,sides,states,pilot,positions,keys,grid,objects=context
    predicted=hero.independent_histories(hero.lobby_predictions(a.source,41810),tr,hero.source_curve(a.curve),19521)
    live=hero.life_test(a.intervals,predicted,states,OwnerHistory(tr))
    base=pinned(a.parent/"game-inputs.private.bin",*BASE)
    index=json.loads(pinned(a.parent/"ordinals.private.json",*INDEX))
    occupied={i:r for (i,t,k),r in zip(index,target_protocol().decode_replay_game_events(base),strict=True)
              if (t,k)==(r["_gameloop"],r["_eventid"])}
    check(len(occupied)==26639,"Base coverage")
    used={(r["_userid"]["m_userId"],r["m_sequence"]) for r in occupied.values() if r["_eventid"] in (27,103,104,105)}
    typed=defaultdict(set)
    for r in occupied.values():
        if r["_eventid"]!=27 or "TargetUnit" not in r["m_data"]:
            continue
        s=r["m_data"]["TargetUnit"]
        tag=divmod(s["m_tag"],1<<22)
        if tag in states:
            typed[states[tag][0][1]].add(s["m_snapshotUnitLink"])
    expected=[]
    for i,r,prev,frame,actor,anchor,driver,received in rows:
        t,u=r["_gameloop"],r["_userid"]["m_userId"]
        key=u,r["m_sequence"]
        n=(r["m_abil"] or {}).get("m_abilLink")
        if (i in occupied or key in used or keys[key]!=1 or n not in ((572,None) if received else (source,None))):
            continue
        snap=r["m_data"].get("TargetUnit")
        if not snap and n!=source:
            continue
        check(all(r.get(k) is None for k in ("m_unitGroup","m_vector","m_otherUnit"))
              and r["m_cmdFlags"]==(256 if n else 0x100108)
              and (not n or r["m_abil"]==dict(m_abilLink=n,m_abilCmdIndex=0,m_abilCmdData=None)),"Issue form")
        payload=r["m_data"]
        if snap:
            tag=divmod(snap["m_tag"],1<<18)
            xyz=tuple(snap["m_snapshotPoint"][c] for c in "xyz")
            if positions[snap["m_tag"],t]!={xyz} or hero.height(grid,*xyz[:2])!=xyz[2]:
                continue
            if received:
                caster=live(actor,t,users[u])
                check(anchor in occupied and occupied[anchor]["m_delta"]["m_addUnitTags"]==[hero.expanded(actor)]
                      and caster and (not n or caster[0]=="HeroKaelthas") and sides[users[u]]!=sides[pilot]
                      and snap["m_snapshotUnitLink"]==old_unit,"Source caster or Dragon")
                updated=dict(snap,m_snapshotUnitLink=unit,m_snapshotUpkeepPlayerId=11+sides[pilot])
            else:
                state=at(states.get(tag,()),t)
                if not state or not state[3] or state[1] not in ("HeroBarbarian","HeroKaelthas","TownTownHallL2"):
                    continue
                name=state[1]
                if name.startswith("Hero"):
                    obj=live(snap["m_tag"],t,snap["m_snapshotControlPlayerId"])
                    check(obj and obj[0]==name and hero.snapshot_agrees(snap,obj[1]) and
                          sides[obj[1][0]]!=sides[users[u]],"Hero target")
                else:
                    obj=objects[tag[0]]
                    owner=state[2]
                    check(tag[1]==1 and state[0]==0 and (obj.unit_type,fixed(obj.x),fixed(obj.y))==(name,*xyz[:2])
                          and hero.snapshot_agrees(snap,(owner,owner)) and owner==12-sides[users[u]],"Fort")
                label,=typed[name]
                updated=dict(snap,m_snapshotUnitLink=label)
            payload={"TargetUnit":dict(updated,m_tag=hero.expanded(snap["m_tag"]))}
        ab=dict(r["m_abil"],m_abilLink=387 if received else target) if n else None
        converted=dict(r,m_abil=ab,m_data=payload,m_vector=None,m_cmdFlags=256 if n else 0x80108)
        expected.append((i,r,prev,frame,converted))
    check(len(expected)==17,"Independent scope")
    return expected,dict(ability=[source,target],opening_link=[old_unit,unit],pilot=pilot,upkeep=11+sides[pilot])


def compare(rows,wire,index):
    p=target_protocol()
    old=load_protocol(41810)
    check(json.loads(index)==[[i,r["_gameloop"],27] for i,r,*_ in rows],"Ordinal ledger")
    native=[]
    prev=0
    for (_,src,before,frame,want),r in zip(rows,p.decode_replay_game_events(wire),strict=True):
        check(strip(r)==want,"Changed input")
        native.append(native_row(r,prev,p))
        prev=r["_gameloop"]
        payload=r["m_data"]
        if "TargetUnit" in payload:
            s=payload["TargetUnit"]
            old_s=src["m_data"]["TargetUnit"]
            tag,generation=divmod(s["m_tag"],1<<22)
            check(generation<(1<<18),"Generation overflow")
            payload={"TargetUnit":dict(s,m_tag=(tag<<18)|generation,m_snapshotUnitLink=old_s["m_snapshotUnitLink"],
                                       m_snapshotUpkeepPlayerId=old_s["m_snapshotUpkeepPlayerId"])}
        original=dict(strip(r),_gameloop=prev-before,m_cmdFlags=src["m_cmdFlags"],m_abil=src["m_abil"],m_data=payload)
        del original["m_vector"]
        check(encode_game_events([original],old)==frame,"Source frame")
    check(native_encode(native)==wire and [item.event for item in iter_game_events(wire)]==native,"Native codec")


def audit(a):
    rows,summary=rebuild(a)
    wire=(a.branch/"game-inputs.private.bin").read_bytes()
    ledger=(a.branch/"ordinals.private.json").read_bytes()
    compare(rows,wire,ledger)
    rejected=[]
    for key in ("m_sequence","m_cmdFlags","m_abilLink","m_tag","m_snapshotUnitLink","m_snapshotControlPlayerId",
                "m_snapshotUpkeepPlayerId","z","pointX","ordinal"):
        events=deepcopy([e[4] for e in rows])
        snap=next(e["m_data"]["TargetUnit"] for e in events if e["m_data"].get("TargetUnit",{}).get("m_snapshotUnitLink")==29)
        if key in events[0]:
            events[0][key]+=1
        elif key=="m_abilLink":
            next(e["m_abil"] for e in events if e["m_abil"])[key]+=1
        elif key=="z":
            snap["m_snapshotPoint"]["z"]+=1
        elif key=="pointX":
            next(e["m_data"]["TargetPoint"] for e in events if "TargetPoint" in e["m_data"])["x"]+=1
        elif key=="m_snapshotUpkeepPlayerId":
            snap[key]=snap["m_snapshotControlPlayerId"]
        elif key!="ordinal":
            snap[key]+=1
        body=encode_game_events(events,target_protocol())
        index=json.dumps(json.loads(ledger)[:-1]) if key=="ordinal" else ledger
        try:
            compare(rows,body,index)
        except ValueError:
            rejected.append(key)
        else:
            raise ValueError("Accepted mutation")
    return dict(rows=len(rows),restored=len(rows),rejected=rejected,wire_sha256=digest(wire),ledger_sha256=digest(ledger),
                playback_verified=False,**summary)


if __name__=="__main__":
    cli=ArgumentParser()
    for arg in ("source","wells","curve","intervals","stock","parent","branch","output"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("controls",nargs=3,type=Path)
    cli.add_argument("--workers",type=int,default=2)
    a=cli.parse_args()
    result=audit(a)
    with a.output.open("xb") as f:
        f.write((json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
    print(result)
