"""Reconstruct selected explicit attempts and invert the candidate stream to physical frames."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path

import audit_hero_snapshot_orders_98858 as hero
from audit_dragon_orders_98858 import periods
from audit_fractional_spell_orders_98858 import REFERENCES
from command_snapshot_owners import OwnerHistory
from encoders import encode_game_events
from initial_talent_tracker import history
from literal_inputs_98785 import SOURCE,SOURCE_GAME_SHA256,check,digest,native_row,pinned
from match_selections import at,timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode,iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames
from slam_altitude_98858 import BASE,INDEX
from unit_issues_98785 import identity
from well_resources_98785 import WELLS

DRAGON=("24227a65","d8e53192","4dc5914f","a5a1ea96")
SAMPLES={k:n for k,n in REFERENCES.items() if k[:8] in (*DRAGON,
                                                         "efae33cc","d7f881b8","61eb4dbe","dfd8454e")}
CASTERS={261:"HeroBarbarian",387:"HeroKaelthas",89:"VehicleDragon"}
MODES={(261,2097408):(261,1048832),(572,2097408):(387,1048832),(572,256):(387,256),(274,256):(89,256)}
ELEVATION={"HeroFaerieDragon":4096,"HeroTyrande":0}


def read(path,key):
    old=key==SOURCE
    p=load_protocol(41810) if old else target_protocol()
    pinned(path,635140 if old else SAMPLES[key],key)
    with closing(MPQArchive(path)) as arc:
        head=p.decode_replay_header(arc.header["user_data_header"]["content"])
        v=head["m_version"]
        check([v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"]]==[41810 if old else 98858]*3
              and (old or head["m_ngdpRootKey"]["m_data"].hex()==ROOT),"Replay build")
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        game=read_member(arc,"replay.game.events")
    setup=history(tr)[0]
    users={u:v[1] for u,v in setup.items()}
    sides={users[s["m_userId"]]:s["m_teamId"] for s in slots if s.get("m_hero") and s["m_userId"] in users}
    active=periods(tr,setup) if old or key[:8] in DRAGON else {}
    return p,tr,game,users,sides,active


def primary(r):
    a=r.get("m_abil")
    return (a and a["m_abilCmdIndex"]==0 and a["m_abilCmdData"] is None
            and all(r.get(f) is None for f in ("m_unitGroup","m_vector","m_otherUnit")))


def current(pair):
    key,path=pair
    p,tr,game,users,sides,active=read(path,key)
    states,owners=timeline(tr),OwnerHistory(tr)
    banks=defaultdict(list)
    modes,labels,joint=Counter(),Counter(),Counter()
    for r,prev,frame in iter_frames(p,game):
        k,t,u=r["_eventid"],r["_gameloop"],r["_userid"]["m_userId"]
        if k in (25,29,101,102):
            banks[u]=None
        if k==28 and r["m_controlGroupId"]==10:
            try:
                banks[u]=hero.selection(banks[u],r["m_delta"])
            except (KeyError,ValueError):
                banks[u]=None
        if k!=27 or not primary(r) or "TargetUnit" not in r["m_data"]:
            continue
        target=r["m_data"]["TargetUnit"]
        obj=identity(t,target["m_tag"],states,owners,22)
        if not obj or not hero.snapshot_agrees(target,obj[2]):
            continue
        check(native_encode([native_row(r,prev,p)])==frame,"Current frame differs")
        name=obj[1]
        labels[name,target["m_snapshotUnitLink"]]+=1
        n=r["m_abil"]["m_abilLink"]
        if (n not in CASTERS or not banks[u] or len(banks[u])!=1 or obj[2][0] not in sides
                or sides[users[u]]==sides[obj[2][0]]):
            continue
        tag=divmod(banks[u][0],1<<22)
        actor=at(states.get(tag,()),t)
        if not actor or actor[0]>=t or actor[1:]!=(CASTERS[n],users[u],True):
            continue
        if n==89:
            start,end,pilot=active.get(tag,(0,0,None))
            if not (start<t<end and pilot==u):
                continue
        modes[n,r["m_cmdFlags"]]+=1
        if name in ELEVATION:
            joint[n,r["m_cmdFlags"],name]+=1
    return modes,labels,joint


def witnesses(results):
    modes,labels,joint=[sum(data,Counter()) for data in zip(*results)]
    typed={}
    for name in ELEVATION:
        n,={link for typ,link in labels if typ==name}
        check({typ for typ,link in labels if link==n}=={name},"Shared current type")
        typed[name]=n,labels[name,n]
    check(all(modes[mode]>0 for mode in MODES.values()),"Missing current selected caster mode")
    return typed,{f"{n}/{f}":modes[n,f] for n,f in set(MODES.values())}, {
        f"{n}/{f}/{name}":joint[n,f,name] for n,f in set(MODES.values()) for name in ELEVATION}


def source_set(a,typed):
    p,tr,game,users,sides,active=read(a.source,SOURCE)
    check(digest(game)==SOURCE_GAME_SHA256,"Source member")
    pinned(a.wells,2240899,WELLS)
    with closing(MPQArchive(a.wells)) as archive:
        grid=read_member(archive,"t3SyncHeightMap")
    states=timeline(tr)
    predicted=hero.independent_histories(hero.lobby_predictions(a.source,41810),tr,hero.source_curve(a.curve),19521)
    live=hero.life_test(a.intervals,predicted,states,OwnerHistory(tr))
    base=pinned(a.parent/"game-inputs.private.bin",*BASE)
    prior=json.loads(pinned(a.parent/"ordinals.private.json",*INDEX))
    parent={i:r for (i,t,k),r in zip(prior,target_protocol().decode_replay_game_events(base),strict=True)
            if (t,k)==(r["_gameloop"],r["_eventid"])}
    check(len(parent)==26099,"Parent")
    taken={(r["_userid"]["m_userId"],r["m_sequence"]) for r in parent.values() if r["_eventid"] in (27,103,104,105)}
    banks,anchors=defaultdict(list),{}
    pos,instances=defaultdict(set),defaultdict(list)
    high=Counter()
    possible=[]
    for i,(r,prev,frame) in enumerate(iter_frames(p,game)):
        t,k,u=r["_gameloop"],r["_eventid"],r["_userid"]["m_userId"]
        if k in (25,29,101,102):
            banks[u]=None
        if k==28 and r["m_controlGroupId"]==10:
            banks[u],anchors[u]=hero.selection(banks[u],r["m_delta"]),i
        if k not in (27,103,104,105):
            continue
        seq=r.get("m_sequence")
        if seq:
            instances[u,seq].append(i)
        before=high[u]
        high[u]=max(before,seq or 0)
        snap=r["m_target"] if k==105 else r["m_data"].get("TargetUnit") if k==27 else None
        if not snap:
            continue
        xyz=tuple(snap["m_snapshotPoint"][c] for c in "xyz")
        pos[snap["m_tag"],t].add(xyz)
        if (k!=27 or i in parent or not primary(r) or not seq or seq<=before or (u,seq) in taken
                or not banks[u] or len(banks[u])!=1 or anchors[u] not in parent):
            continue
        mapping=MODES.get((r["m_abil"]["m_abilLink"],r["m_cmdFlags"]))
        if mapping is None:
            continue
        actor=banks[u][0]
        anchor=parent[anchors[u]]
        if (anchor["_eventid"]!=28 or anchor["_userid"]!=r["_userid"] or anchor["m_controlGroupId"]!=10
                or anchor["m_delta"]["m_addUnitTags"]!=[hero.expanded(actor)]):
            continue
        role,flags=mapping
        if role==89:
            start,end,pilot=active.get(divmod(actor,1<<18),(0,0,None))
            if not (start<t<end and pilot==u and start<anchor["_gameloop"]<=t):
                continue
        else:
            caster=live(actor,t,users[u])
            if not caster or caster[0]!=CASTERS[role]:
                continue
        target=live(snap["m_tag"],t,snap["m_snapshotControlPlayerId"])
        if not target or target[0] not in ELEVATION:
            continue
        name,pair=target
        if (not hero.snapshot_agrees(snap,pair) or sides[users[u]]==sides[pair[0]]
                or not hero.height_agrees(grid,xyz,name,ELEVATION[name])):
            continue
        possible.append((i,strip(r),prev,frame,role,flags,name,xyz))
    expected=[]
    for i,r,prev,frame,role,flags,name,xyz in possible:
        t,u=r["_gameloop"],r["_userid"]["m_userId"]
        old=r["m_data"]["TargetUnit"]
        if pos[old["m_tag"],t]!={xyz} or instances[u,r["m_sequence"]]!=[i]:
            continue
        target=dict(old,m_tag=hero.expanded(old["m_tag"]),m_snapshotUnitLink=typed[name][0])
        converted=dict(r,m_abil=dict(r["m_abil"],m_abilLink=role),m_cmdFlags=flags,
                       m_data={"TargetUnit":target},m_vector=None)
        expected.append((i,r,prev,frame,converted))
    check(len(expected)==14,"Unexpected independent scope")
    return p,expected


def compare(p,expected,wire,index):
    ledger=[[i,r["_gameloop"],27] for i,r,_,_,_ in expected]
    check(json.loads(index)==ledger,"Changed ordinal ledger")
    target=target_protocol()
    rows=list(target.decode_replay_game_events(wire))
    check(len(rows)==len(expected),"Row count")
    prior=0
    native=[]
    for (_,src,prev,frame,converted),row in zip(expected,rows,strict=True):
        check(strip(row)==converted,"Altered order")
        native.append(native_row(row,prior,target))
        prior=row["_gameloop"]
        snap=row["m_data"]["TargetUnit"]
        slot,generation=divmod(snap["m_tag"],1<<22)
        check(generation<(1<<18),"Legacy generation width")
        old=dict(snap,m_tag=(slot<<18)|generation,m_snapshotUnitLink=src["m_data"]["TargetUnit"]["m_snapshotUnitLink"])
        restored=dict(strip(row),m_data={"TargetUnit":old},m_cmdFlags=src["m_cmdFlags"],m_abil=src["m_abil"])
        del restored["m_vector"]
        check(encode_game_events([dict(restored,_gameloop=prior-prev)],p)==frame,"Source frame inverse")
    check(native_encode(native)==wire and [item.event for item in iter_game_events(wire)]==native,"Wire mismatch")


def audit(a):
    files={digest(f.read_bytes()):f for f in a.references}
    check(set(files)==set(SAMPLES) and len(files)==len(a.references)==8,"Reference sample")
    with ProcessPoolExecutor(a.workers) as pool:
        typed,modes,joint=witnesses(pool.map(current,files.items()))
    p,expected=source_set(a,typed)
    wire=(a.branch/"game-inputs.private.bin").read_bytes()
    index=(a.branch/"ordinals.private.json").read_bytes()
    compare(p,expected,wire,index)
    rejected=[]
    def reject(name,body,ledger):
        try:
            compare(p,expected,body,ledger)
        except ValueError:
            rejected.append(name)
        else:
            raise ValueError("Accepted mutation "+name)
    reject("omitted ordinal",wire,json.dumps(json.loads(index)[1:]))
    for field in ("m_sequence","m_cmdFlags","m_abilLink","m_tag","m_snapshotUnitLink","z","m_timer"):
        rows=deepcopy([e[4] for e in expected])
        row=next(row for row in rows if row["m_abil"]["m_abilLink"]==89)
        snap=row["m_data"]["TargetUnit"]
        obj=row if field in row else row["m_abil"] if field=="m_abilLink" else snap["m_snapshotPoint"] if field=="z" else snap
        obj[field]+=1
        reject(field,encode_game_events(rows,target_protocol()),index)
    return dict(rows=len(expected),source_frames_restored=len(expected),recordings=len(files),
                typed_targets=typed,selected_modes=modes,joint_counts=joint,rejected=rejected,
                wire_sha256=digest(wire),ledger_sha256=digest(index),playback_verified=False)


if __name__=="__main__":
    cli=ArgumentParser()
    for name in ("source","wells","curve","intervals","parent","branch","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("references",nargs="+",type=Path)
    cli.add_argument("--workers",type=int,default=3)
    args=cli.parse_args()
    result=audit(args)
    with args.output.open("xb") as f:
        f.write((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    print(result)
