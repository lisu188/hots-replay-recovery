"""Derive the two command translations from the pinned parent and corroborate live structures."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path

import audit_hero_snapshot_orders_98858 as hero
from audit_kael_bomb_targets_98858 import physical
from audit_slam_altitude_98858 import compare,primary
from command_authored_xy import fixed
from command_snapshot_owners import OwnerHistory
from encoders import encode_game_events
from fixed_attacks_98858 import BASE,INDEX,DRAGON,SAMPLES
from literal_inputs_98785 import DRAGON_PACKAGE,SOURCE,SOURCE_GAME_SHA256,check,digest,native_row,pinned
from map_startup_identity import parse_objects
from match_selections import at,timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from well_resources_98785 import WELLS

TYPES={"TownCannonTowerL2":("HeroKaelthas",572),"TownGateL215BRUL":("HeroGreymane",31),
       "TownWallRadial4L2":("HeroGreymane",31)}


def snapshot(grid,objects,history,s,t,bits):
    idx,gen=divmod(s["m_tag"],1<<bits)
    events=history[idx]
    if gen!=1 or not events:
        return None
    r=events[0]
    if (r["_eventid"]!=1 or r["_gameloop"]!=0 or r["m_unitTagRecycle"]!=1
            or any(x["_gameloop"]<=t for x in events[1:])):
        return None
    name=r["m_unitTypeName"].decode()
    owner=r["m_controlPlayerId"]
    if (name not in TYPES or owner not in (11,12) or r["m_upkeepPlayerId"]!=owner
            or not hero.snapshot_agrees(s,(owner,owner))):
        return None
    x,y,z=(s["m_snapshotPoint"][c] for c in "xyz")
    if (x//4096,y//4096)!=(r["m_x"],r["m_y"]):
        return None
    if objects is not None:
        obj=objects[idx]
        if (obj.unit_type,fixed(obj.x),fixed(obj.y))!=(name,x,y) or hero.height(grid,x,y)!=z:
            return None
    return name,owner


def scan(path,key,package,a=None,base=None):
    old=key==SOURCE
    bits=18 if old else 22
    p=load_protocol(41810) if old else target_protocol()
    pinned(path,635140 if old else SAMPLES[key],key)
    raw,tr,_,_,head=physical(path,p)
    v=head["m_version"]
    check([v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"]]==[41810 if old else 98858]*3
          and (digest(raw)==SOURCE_GAME_SHA256 if old else head["m_ngdpRootKey"]["m_data"].hex()==ROOT),
          "Wrong recording")
    with closing(MPQArchive(path)) as arc:
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        if key==DRAGON:
            check(p.decode_replay_details(read_member(arc,"replay.details"))["m_cacheHandles"][-1][8:].hex()
                  ==DRAGON_PACKAGE,"Wrong control map")
    grid=objects=None
    if old or key==DRAGON:
        pinned(package,2240899 if old else 2228175,WELLS if old else DRAGON_PACKAGE)
        with closing(MPQArchive(package)) as arc:
            grid=read_member(arc,"t3SyncHeightMap")
            objects=parse_objects(read_member(arc,"Objects"))
    users={e["m_userId"]:e["m_playerId"] for e in tr if e["_eventid"]==9}
    sides={s["m_userId"]:s["m_teamId"] for s in slots if s.get("m_hero") and s["m_userId"] in users}
    actors={s["m_userId"]:"Hero"+s["m_hero"].decode() for s in slots if s.get("m_hero")
            and s["m_control"]==2 and not s["m_observe"]}
    states=timeline(tr)
    histories=defaultdict(list)
    for r in tr:
        if r["_eventid"] in (1,2,3,4,6,12):
            histories[r["m_unitTagIndex"]].append(r)
    if old:
        predicted=hero.independent_histories(hero.lobby_predictions(path,41810),tr,hero.source_curve(a.curve),19521)
        live=hero.life_test(a.intervals,predicted,states,OwnerHistory(tr))
    counts,aliases,modes,refs=Counter(),Counter(),Counter(),Counter()
    banks,anchors=defaultdict(list),{}
    points=defaultdict(set)
    maximum=Counter()
    possible=[]
    cursor=prior=0
    for i,raw_row in enumerate(p.decode_replay_game_events(raw)):
        n,tail=divmod(raw_row["_bits"],8)
        check(n and not tail,"Original boundary")
        prev,frame=prior,raw[cursor:cursor+n]
        cursor+=n
        t=prior=raw_row["_gameloop"]
        u,k=raw_row["_userid"]["m_userId"],raw_row["_eventid"]
        if k in (25,29,101,102):
            banks[u]=None
        if k==28 and raw_row["m_controlGroupId"]==10:
            try:
                banks[u]=hero.selection(banks[u],raw_row["m_delta"])
            except (KeyError,ValueError):
                banks[u]=None
            anchors[u]=i
        if k not in (27,103,104,105):
            continue
        seq=raw_row.get("m_sequence") or 0
        high=maximum[u]
        maximum[u]=max(high,seq)
        refs[u,seq]+=1
        s=raw_row["m_target"] if k==105 else raw_row["m_data"].get("TargetUnit") if k==27 else None
        if not s:
            continue
        points[s["m_tag"],t].add(tuple(s["m_snapshotPoint"][c] for c in "xyz"))
        if k!=27 or not primary(raw_row) or not seq:
            continue
        link=raw_row["m_abil"]["m_abilLink"]
        flags=raw_row["m_cmdFlags"]
        if old:
            if link not in (31,572):
                continue
            if i in base:
                orig=base[i]
                if (orig["_eventid"]==27 and primary(orig) and orig["_userid"]==raw_row["_userid"]
                        and orig["m_sequence"]==seq and "TargetUnit" in orig["m_data"]):
                    aliases[link,flags,orig["m_abil"]["m_abilLink"],orig["m_cmdFlags"]]+=1
                continue
        elif (link,flags) not in ((26,256),(387,256),(387,1048832)):
            continue
        if u not in actors or not banks[u] or len(banks[u])!=1:
            continue
        actor=banks[u][0]
        actor_state=at(states.get(divmod(actor,1<<bits),()),t)
        if not actor_state or actor_state[0]>=t or actor_state[1:]!=(actors[u],users[u],True):
            continue
        if not old and actors[u]=="HeroGreymane" and link==26:
            check(native_encode([native_row(raw_row,prev,p)])==frame,"Greymane reference frame")
            modes[actors[u],link,flags]+=1
        target=snapshot(grid,objects,histories,s,t,bits)
        if not target or sides[u]==target[1]-11:
            continue
        name=target[0]
        caster,legacy=TYPES[name]
        r=strip(raw_row)
        if old:
            if link!=legacy or actors[u]!=caster:
                continue
            anchor=base[anchors[u]]
            check(seq>high and anchor["_eventid"]==28 and anchor["_userid"]==r["_userid"]
                  and anchor["m_delta"]["m_addUnitTags"]==[hero.expanded(actor)]
                  and live(actor,t,users[u])[0]==caster,"Source selection or key")
            possible.append((i,r,prev,frame,name))
        else:
            if caster=="HeroKaelthas" and actors[u]!=caster:
                continue
            if caster=="HeroGreymane" and key!=DRAGON:
                continue
            check(native_encode([native_row(r,prev,p)])==frame,"Reference frame")
            counts[name,link,flags,s["m_snapshotUnitLink"]]+=1
    check(cursor==len(raw),"Frame tail")
    if not old:
        return counts,modes
    for _,r,_,_,_ in possible:
        s=r["m_data"]["TargetUnit"]
        check(refs[r["_userid"]["m_userId"],r["m_sequence"]]==1
              and len(points[s["m_tag"],r["_gameloop"]])==1,"Duplicate source key or position conflict")
    return p,aliases,possible


def current(job):
    return scan(*job)


def audit(a):
    files={digest(f.read_bytes()):f for f in a.controls}
    check(set(files)==set(SAMPLES) and len(a.controls)==4,"Reference set")
    with ProcessPoolExecutor(a.workers) as pool:
        results=pool.map(current,[(f,h,a.stock) for h,f in files.items()])
        counts,modes=[sum(values,Counter()) for values in zip(*results)]
    wire=pinned(a.parent/"game-inputs.private.bin",*BASE)
    index=json.loads(pinned(a.parent/"ordinals.private.json",*INDEX))
    parent={i:r for (i,t,k),r in zip(index,target_protocol().decode_replay_game_events(wire),strict=True)
            if (t,k)==(r["_gameloop"],r["_eventid"])}
    check(len(parent)==26517,"Base coverage")
    p,translations,rows=scan(a.source,SOURCE,a.wells,a,parent)
    check(len(rows)==11,"Independent population")
    expected=[]
    evidence={}
    for i,r,prev,frame,name in rows:
        key=r["m_abil"]["m_abilLink"],r["m_cmdFlags"]
        (l,f),={(n,m) for src,v,n,m in translations if (src,v)==key}
        unit,={v for typ,n,m,v in counts if (typ,n,m)==(name,l,f)}
        check(l!=26 or modes["HeroGreymane",26,f]>0,"Actor mode")
        evidence[f"{name}/{l}/{f}"]=dict(unit=unit,typed=counts[name,l,f,unit],parent=translations[*key,l,f])
        old=r["m_data"]["TargetUnit"]
        target=dict(old,m_tag=hero.expanded(old["m_tag"]),m_snapshotUnitLink=unit)
        event=dict(r,m_data={"TargetUnit":target},m_cmdFlags=f,m_vector=None,m_abil=dict(r["m_abil"],m_abilLink=l))
        expected.append((i,r,prev,frame,event))
    wire=(a.branch/"game-inputs.private.bin").read_bytes()
    ledger=(a.branch/"ordinals.private.json").read_bytes()
    compare(p,expected,wire,ledger)
    rejected=[]
    def reject(name,body,idx):
        try:
            compare(p,expected,body,idx)
        except ValueError:
            rejected.append(name)
        else:
            raise ValueError("Accepted damaged input")
    reject("omitted order",wire,json.dumps(json.loads(ledger)[:-1]))
    for field in ("m_abilLink","m_abilCmdIndex","m_sequence","m_cmdFlags","m_timer","m_tag","m_snapshotUnitLink","z"):
        events=deepcopy([e[4] for e in expected])
        r=events[0]
        snap=r["m_data"]["TargetUnit"]
        item=r if field in r else r["m_abil"] if field in r["m_abil"] else snap["m_snapshotPoint"] if field=="z" else snap
        item[field]+=1
        reject(field,encode_game_events(events,target_protocol()),ledger)
    return dict(rows=len(expected),source_frames_restored=len(expected),rejected=rejected,controls=evidence,
                wire_sha256=digest(wire),ledger_sha256=digest(ledger),playback_verified=False)


if __name__=="__main__":
    cli=ArgumentParser()
    for name in ("source","wells","curve","intervals","stock","parent","branch","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("controls",nargs=4,type=Path)
    cli.add_argument("--workers",type=int,default=2)
    args=cli.parse_args()
    result=audit(args)
    with args.output.open("xb") as f:
        f.write((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    print(result)
