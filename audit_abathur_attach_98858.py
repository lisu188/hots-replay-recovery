"""Reconstruct selected attachments backward from Symbiote births and recover both links."""
from argparse import ArgumentParser
from bisect import bisect_right
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path

import audit_hero_snapshot_orders_98858 as hero
from audit_slam_altitude_98858 import compare, current, primary, SAMPLES
from audit_tyrande_mark_98858 import open_case
from command_snapshot_owners import OwnerHistory
from encoders import encode_game_events, encode_tracker_events
from literal_inputs_98785 import SOURCE,SOURCE_GAME_SHA256,check,digest,native_row,pinned
from match_selections import at,timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from repair_r8_command_sequences import iter_frames
from well_resources_98785 import WELLS

BASE=(275786,"fc6f2dfdcab956d3a68a589ec5a65edeadb9d606ce80b480dab956f80aac5f21")
INDEX=(436479,"1e3476b8fc00c5839c8bb16922499a7094810a7c71dcb864c66e9620871bb209")
REFERENCE="ad75b0a30e029c9b3c25a9bb3f89ac2a2ed6a9144ea0c5e3587475fc68ae2868"
EXTRA={h:n for h,n in SAMPLES.items() if h[:8] in ("efae33cc","61eb4dbe","d8e53192","d7f881b8")}


def witness(path,modern):
    p,tr,game,users,sides,_=open_case(path,REFERENCE if modern else SOURCE)
    bits=22 if modern else 18
    check(modern or digest(game)==SOURCE_GAME_SHA256,"Original game member")
    actor,=[r for r in tr if r["_eventid"]==1 and r["m_unitTypeName"]==b"HeroAbathur" and r["_gameloop"]<83]
    owner=actor["m_controlPlayerId"]
    user,=[u for u,v in users.items() if v==owner]
    cutoff=[r["_gameloop"] for r in tr if r.get("m_eventName")==b"TalentChosen"
            and any(c["m_value"]==b"AbathurSymbioteHivemind" for c in r["m_stringData"])
            and any(c["m_key"]==b"PlayerID" and c["m_value"]==owner for c in r["m_intData"])]
    check(cutoff==([16394] if modern else []),"Control cutoff")
    limit=cutoff[0] if cutoff else tr[-1]["_gameloop"]+1
    states=timeline(tr)
    owners=OwnerHistory(tr)
    actor_tag=(actor["m_unitTagIndex"]<<bits)|actor["m_unitTagRecycle"]
    births=defaultdict(list)
    with closing(MPQArchive(path)) as arc:
        raw=read_member(arc,"replay.tracker.events")
    begin=prior=0
    for r in tr:
        t=r["_gameloop"]
        length,pad=divmod(r["_bits"],8)
        check(length>0 and not pad,"Physical tracker length")
        if (t<limit and r["_eventid"]==1 and r["m_unitTypeName"]==b"AbathurSymbiote"
                and r["m_controlPlayerId"]==owner):
            check(r["m_upkeepPlayerId"]==owner and encode_tracker_events([dict(r,_gameloop=t-prior)],p)
                  ==raw[begin:begin+length],"Physical Symbiote birth")
            births[t].append(r)
        begin+=length
        prior=t
    check(begin==len(raw),"Tracker tail")
    pos=defaultdict(set)
    refs=defaultdict(list)
    commands=defaultdict(list)
    changes={}
    bank=[]
    high=0
    for i,(r,prev,frame) in enumerate(iter_frames(p,game)):
        t,k,u=r["_gameloop"],r["_eventid"],r["_userid"]["m_userId"]
        if t>=limit:
            continue
        if k in (27,105):
            s=r["m_target"] if k==105 else r["m_data"].get("TargetUnit")
            if s:
                pos[s["m_tag"],t].add(tuple(s["m_snapshotPoint"][c] for c in "xyz"))
        if u!=user:
            continue
        check(k not in (25,29,101,102),"Selection reset")
        if k==28:
            check(r["m_controlGroupId"]==10,"Other bank")
            bank=hero.selection(bank,r["m_delta"])
            changes[i]=(t,r["m_delta"])
        if k in (27,103,104,105):
            key=r.get("m_sequence") or 0
            refs[key].append(i)
            if k==27:
                commands[t].append((i,strip(r),prev,frame,bank==[actor_tag],key>high))
            high=max(high,key)
    changes_i=list(changes)
    opening=changes[changes_i[0]][1]
    check(opening["m_addUnitTags"]==[actor_tag],"Initial control")
    found=[]
    for born,records in births.items():
        t=born-1
        if len(records)!=1 or len(commands[t])!=1:
            continue
        i,r,prev,frame,singleton,fresh=commands[t][0]
        if not (singleton and fresh and refs[r["m_sequence"]]==[i] and primary(r)
                and "TargetUnit" in r["m_data"]):
            continue
        snap=r["m_data"]["TargetUnit"]
        target=at(states.get(divmod(snap["m_tag"],1<<bits),()),t)
        if not target or not target[1].startswith("Hero"):
            continue
        generation=records[0]
        value=(generation["m_unitTagIndex"]<<bits)|generation["m_unitTagRecycle"]
        when,delta=changes[changes_i[bisect_right(changes_i,i)]]
        check(when-born in (1,2) and delta["m_addUnitTags"]==[value],"Generation selection")
        caster=at(states[divmod(actor_tag,1<<bits)],t)
        current_pair,status=owners.lookup(snap["m_tag"],t,bits)
        check(caster and caster[0]<t and caster[1:]==("HeroAbathur",owner,True)
              and target[0]<t and target[3] and current_pair and current_pair[0]==target[2]
              and status in ("alive","revived") and sides[target[2]]==sides[owner] and target[2]!=owner
              and hero.snapshot_agrees(snap,current_pair),"Live allied hero")
        check((native_encode([native_row(r,prev,p)]) if modern else
               encode_game_events([dict(r,_gameloop=t-prev)],p))==frame,"Physical attachment")
        x,y,z=xyz=tuple(snap["m_snapshotPoint"][c] for c in "xyz")
        offset=(generation["m_x"]-x//4096,generation["m_y"]-y//4096)
        found.append((i,r,prev,frame,target[1],offset,pos[snap["m_tag"],t]=={xyz}))
    mode,={(r["m_abil"]["m_abilLink"],r["m_cmdFlags"]) for _,r,*_ in found}
    return mode,found,(p,tr,users,user,actor_tag,states,owners,changes_i[0])


def rebuild(a,typed):
    target,native,_=witness(a.reference,True)
    source,rows,(p,tr,users,user,actor,states,owners,opening)=witness(a.source,False)
    check(source[1]==target[1]==256 and len(rows)==32 and len(native)==25,"Birth cohorts")
    offsets={e[5] for e in native}
    check(all(e[5] in offsets for e in rows),"Absent signed cell offset")
    pinned(a.wells,2240899,WELLS)
    with closing(MPQArchive(a.wells)) as arc:
        grid=read_member(arc,"t3SyncHeightMap")
    predicted=hero.independent_histories(hero.lobby_predictions(a.source,41810),tr,hero.source_curve(a.curve),19521)
    live=hero.life_test(a.intervals,predicted,states,owners)
    base=pinned(a.parent/"game-inputs.private.bin",*BASE)
    index=json.loads(pinned(a.parent/"ordinals.private.json",*INDEX))
    occupied={i:r for (i,t,k),r in zip(index,target_protocol().decode_replay_game_events(base),strict=True)
              if (t,k)==(r["_gameloop"],r["_eventid"])}
    anchor=occupied[opening]
    check(len(occupied)==26365 and anchor["_userid"]["m_userId"]==user and anchor["_eventid"]==28
          and anchor["m_delta"]["m_addUnitTags"]==[hero.expanded(actor)],"Issuer selection in baseline")
    used={r["m_sequence"] for r in occupied.values()
          if r["_eventid"] in (27,103,104,105) and r["_userid"]["m_userId"]==user}
    expected=[]
    counts,heights=Counter(),Counter()
    for i,r,prev,frame,name,delta,consistent in rows:
        if i in occupied:
            continue
        check(r["m_sequence"] not in used and consistent,"Sequence collision or conflicting position")
        snap=r["m_data"]["TargetUnit"]
        check(live(actor,r["_gameloop"],users[user])[0]=="HeroAbathur","Projected Abathur lifetime")
        obj=live(snap["m_tag"],r["_gameloop"],snap["m_snapshotControlPlayerId"])
        check(obj and obj[0]==name and hero.snapshot_agrees(snap,obj[1]),"Target lifetime")
        xyz=tuple(snap["m_snapshotPoint"][c] for c in "xyz")
        if not hero.height_agrees(grid,xyz,name,0,heights):
            continue
        updated=dict(snap,m_snapshotUnitLink=typed[name][0],m_tag=hero.expanded(snap["m_tag"]))
        event=dict(r,m_vector=None,m_abil=dict(r["m_abil"],m_abilLink=target[0]),m_data={"TargetUnit":updated})
        expected.append((i,r,prev,frame,event))
        counts[name]+=1
    check(len(expected)==25,"Independent scope")
    joint=Counter(e[4] for e in native)
    info=dict(source_mode=source,target_mode=target,typed={n:typed[n] for n in counts},
              matching_control_attachments={n:joint[n] for n in counts},orders=counts,delta_z=heights)
    return p,expected,info


def audit(a):
    files={digest(f.read_bytes()):f for f in a.types}
    check(set(files)==set(EXTRA) and len(a.types)==4,"Reference set")
    with ProcessPoolExecutor(a.workers) as pool:
        evidence=sum((labels for _,labels,_ in pool.map(current,files.items())),Counter())
    typed={}
    for name in ("HeroTyrande","HeroGreymane","HeroKaelthas","HeroBarbarian"):
        n,={link for typ,link in evidence if typ==name}
        check({typ for typ,k in evidence if k==n}=={name},"Shared current type")
        typed[name]=(n,evidence[name,n])
    p,expected,info=rebuild(a,typed)
    wire=(a.branch/"game-inputs.private.bin").read_bytes()
    ledger=(a.branch/"ordinals.private.json").read_bytes()
    compare(p,expected,wire,ledger)
    rejected=[]
    def reject(name,body,index):
        try:
            compare(p,expected,body,index)
        except ValueError:
            rejected.append(name)
        else:
            raise ValueError("Accepted damaged input")
    reject("omitted order",wire,json.dumps(json.loads(ledger)[:-1]))
    for field in ("m_abilLink","m_abilCmdIndex","m_sequence","m_cmdFlags","m_timer","m_tag","m_snapshotUnitLink","z"):
        rows=deepcopy([e[4] for e in expected])
        row=rows[0]
        snap=row["m_data"]["TargetUnit"]
        obj=row if field in row else row["m_abil"] if field in row["m_abil"] else snap["m_snapshotPoint"] if field=="z" else snap
        obj[field]+=1
        reject(field,encode_game_events(rows,target_protocol()),ledger)
    return dict(rows=len(expected),source_frames_restored=len(expected),rejected=rejected,**info,
                wire_sha256=digest(wire),ledger_sha256=digest(ledger),playback_verified=False)


if __name__=="__main__":
    cli=ArgumentParser()
    for name in ("source","reference","wells","curve","intervals","parent","branch","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("types",nargs=4,type=Path)
    cli.add_argument("--workers",type=int,default=2)
    args=cli.parse_args()
    result=audit(args)
    with args.output.open("xb") as f:
        f.write((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    print(result)
