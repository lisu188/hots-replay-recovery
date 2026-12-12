"""Derive Tyrande's opposing role without assuming the candidate ability links."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path

import audit_hero_snapshot_orders_98858 as hero
from audit_fractional_spell_orders_98858 import REFERENCES
from audit_slam_altitude_98858 import compare,primary
from encoders import encode_game_events
from initial_talent_tracker import history
from literal_inputs_98785 import SOURCE,SOURCE_GAME_SHA256,check,digest,native_row,pinned
from match_selections import at,timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from nova_selection_98858 import REF
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames
from tyrande_mark_98858 import BASE,INDEX
from tyrande_mark_controls_98858 import OLD,CURRENT
from unit_issues_98785 import identity,OwnerHistory
from well_resources_98785 import WELLS

EXTRA={k:sz for k,sz in REFERENCES.items() if k[:8] in ("d8e53192","4dc5914f","61eb4dbe")}
SAMPLES=OLD|CURRENT|EXTRA|{REF:675454}


def role(counts,common):
    """Exclude the shared attack family. Resolve exactly one primary enemy hero link."""
    candidates={n for n,foe in counts if n!=common and foe}
    check(len(candidates)==1,"Ambiguous opponent ability")
    n,=candidates
    check(counts[n,True] and not counts[n,False],"Mixed target relation")
    return n


def open_case(path,key):
    old=key in OLD
    p=load_protocol(41810) if old else target_protocol()
    pinned(path,SAMPLES[key],key)
    with closing(MPQArchive(path)) as arc:
        head=p.decode_replay_header(arc.header["user_data_header"]["content"])
        v=head["m_version"]
        check([v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"]]==[41810 if old else 98858]*3
              and (old or head["m_ngdpRootKey"]["m_data"].hex()==ROOT),"Wrong client")
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        game=read_member(arc,"replay.game.events")
    setup,heroes,_=history(tr)
    users={u:v[1] for u,v in setup.items()}
    sides={users[s["m_userId"]]:s["m_teamId"] for s in slots if s.get("m_hero") and s["m_userId"] in users}
    casters={u for u,owner in users.items() if heroes.get(owner,(None,None))[1]=="HeroTyrande"}
    return p,tr,game,users,sides,casters


def observe(pair):
    key,path=pair
    p,tr,game,users,sides,casters=open_case(path,key)
    old=key in OLD
    bits=18 if old else 22
    owners,states=OwnerHistory(tr),timeline(tr)
    labels,counts,flags,joint=Counter(),Counter(),Counter(),Counter()
    banks=defaultdict(list)
    for r,prev,frame in iter_frames(p,game):
        t,k,u=r["_gameloop"],r["_eventid"],r["_userid"]["m_userId"]
        if u in casters and k in (25,29,101,102):
            banks[u]=None
        if u in casters and k==28 and r["m_controlGroupId"]==10:
            banks[u]=hero.selection(banks[u],r["m_delta"])
        if k!=27 or not primary(r) or "TargetUnit" not in r["m_data"]:
            continue
        snap=r["m_data"]["TargetUnit"]
        obj=identity(t,snap["m_tag"],states,owners,bits)
        if not obj or not hero.snapshot_agrees(snap,obj[2]):
            continue
        if not old:
            check(native_encode([native_row(r,prev,p)])==frame,"Current frame")
        else:
            check(encode_game_events([dict(strip(r),_gameloop=t-prev)],p)==frame,"Historical frame")
        labels[obj[1],snap["m_snapshotUnitLink"]]+=1
        if u not in casters or not banks[u] or len(banks[u])!=1 or obj[2][0] not in sides:
            continue
        actor=at(states.get(divmod(banks[u][0],1<<bits),()),t)
        if not actor or actor[0]>=t or actor[1:]!=("HeroTyrande",users[u],True):
            continue
        n=r["m_abil"]["m_abilLink"]
        enemy=sides[users[u]]!=sides[obj[2][0]]
        counts[n,enemy]+=1
        if enemy and obj[1].startswith("Hero"):
            flags[n,r["m_cmdFlags"]]+=1
            if r["m_cmdFlags"]==256:
                joint[n,obj[1]]+=1
    mark=role(counts,31 if old else 26) if key in OLD or key in CURRENT else None
    return key,mark,labels,flags[mark,256],Counter({name:v for (n,name),v in joint.items() if n==mark})


def witnesses(entries):
    source,={n for k,n,*_ in entries if k in OLD}
    target,={n for k,n,*_ in entries if k in CURRENT}
    source_modes=sum(f for k,n,_,f,_ in entries if k in OLD and k!=SOURCE)
    target_modes=sum(f for k,n,_,f,_ in entries if k in CURRENT)
    check(source_modes>0 and target_modes>0,"Missing ordinary mode")
    typed=sum((c for k,n,c,f,h in entries if k not in OLD),Counter())
    joint=sum((h for k,n,c,f,h in entries if k in CURRENT),Counter())
    labels={}
    for name in {name for name,n in typed if name.startswith("Hero")}:
        links={n for typ,n in typed if typ==name}
        if len(links)!=1:
            continue
        n,=links
        if {typ for typ,k in typed if k==n}=={name}:
            labels[name]=(n,typed[name,n])
    return source,target,labels,joint,source_modes,target_modes


def rebuild(a,source,target,labels):
    p,tr,game,users,sides,casters=open_case(a.source,SOURCE)
    check(digest(game)==SOURCE_GAME_SHA256,"Historical events")
    pinned(a.wells,2240899,WELLS)
    with closing(MPQArchive(a.wells)) as arc:
        grid=read_member(arc,"t3SyncHeightMap")
    states=timeline(tr)
    predicted=hero.independent_histories(hero.lobby_predictions(a.source,41810),tr,hero.source_curve(a.curve),19521)
    live=hero.life_test(a.intervals,predicted,states,OwnerHistory(tr))
    base=pinned(a.parent/"game-inputs.private.bin",*BASE)
    index=json.loads(pinned(a.parent/"ordinals.private.json",*INDEX))
    occupied={i:r for (i,t,k),r in zip(index,target_protocol().decode_replay_game_events(base),strict=True)
              if (t,k)==(r["_gameloop"],r["_eventid"])}
    check(len(occupied)==26125,"Parent ledger")
    used={(r["_userid"]["m_userId"],r["m_sequence"]) for r in occupied.values() if r["_eventid"] in (27,103,104,105)}
    banks,anchors=defaultdict(list),{}
    instances,points=defaultdict(list),defaultdict(set)
    maxkey=Counter()
    possible=[]
    for i,(r,prev,frame) in enumerate(iter_frames(p,game)):
        t,k,u=r["_gameloop"],r["_eventid"],r["_userid"]["m_userId"]
        if u in casters and k in (25,29,101,102):
            banks[u]=None
        if u in casters and k==28 and r["m_controlGroupId"]==10:
            banks[u],anchors[u]=hero.selection(banks[u],r["m_delta"]),i
        if k not in (27,103,104,105):
            continue
        seq=r.get("m_sequence") or 0
        high=maxkey[u]
        maxkey[u]=max(high,seq)
        instances[u,seq].append(i)
        snap=r["m_target"] if k==105 else r["m_data"].get("TargetUnit") if k==27 else None
        if not snap:
            continue
        xyz=tuple(snap["m_snapshotPoint"][c] for c in "xyz")
        points[snap["m_tag"],t].add(xyz)
        if (k!=27 or i in occupied or not primary(r) or r["m_abil"]["m_abilLink"]!=source
                or r["m_cmdFlags"]!=256 or seq<=high or (u,seq) in used or u not in casters
                or not banks[u] or len(banks[u])!=1 or anchors[u] not in occupied):
            continue
        bank=occupied[anchors[u]]
        actor=banks[u][0]
        if (bank["_eventid"]!=28 or bank["_userid"]!=r["_userid"] or bank["m_controlGroupId"]!=10
                or bank["m_delta"]["m_addUnitTags"]!=[hero.expanded(actor)]):
            continue
        caster=live(actor,t,users[u])
        obj=live(snap["m_tag"],t,snap["m_snapshotControlPlayerId"])
        if not caster or caster[0]!="HeroTyrande" or not obj or obj[0] not in labels:
            continue
        name,pair=obj
        if (not hero.snapshot_agrees(snap,pair) or sides[users[u]]==sides[pair[0]]
                or not hero.height_agrees(grid,xyz,name,4096 if name=="HeroFaerieDragon" else 0)):
            continue
        possible.append((i,strip(r),prev,frame,name,xyz))
    expected=[]
    counts=Counter()
    for i,r,prev,frame,name,xyz in possible:
        snap=r["m_data"]["TargetUnit"]
        if (points[snap["m_tag"],r["_gameloop"]]!={xyz}
                or instances[r["_userid"]["m_userId"],r["m_sequence"]]!=[i]):
            continue
        updated=dict(snap,m_snapshotUnitLink=labels[name][0],m_tag=hero.expanded(snap["m_tag"]))
        event=dict(r,m_vector=None,m_abil=dict(r["m_abil"],m_abilLink=target),m_data={"TargetUnit":updated})
        expected.append((i,r,prev,frame,event))
        counts[name]+=1
    check(len(expected)==11,"Different historical set")
    return p,expected,counts


def audit(a):
    files={digest(f.read_bytes()):f for f in [a.source,*a.references]}
    check(set(files)==set(SAMPLES) and len(files)==1+len(a.references)==10,"Control set")
    with ProcessPoolExecutor(a.workers) as pool:
        source,target,labels,joint,older,current=witnesses(list(pool.map(observe,files.items())))
    p,expected,counts=rebuild(a,source,target,labels)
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
    return dict(rows=len(expected),source_frames_restored=len(expected),source_link=source,target_link=target,
                older_ordinary_matches=older,current_ordinary_matches=current,typed_targets={n:labels[n] for n in counts},
                exact_mode_same_target_type={n:joint[n] for n in counts},orders=counts,rejected=rejected,
                wire_sha256=digest(wire),ledger_sha256=digest(ledger),playback_verified=False)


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
