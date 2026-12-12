"""Cold-read the point/unit family and audit the explicit, ordinary Greymane inputs."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
import struct

from command_snapshot_owners import OwnerHistory
from common_attack_orders_98858 import BASE,LEDGER,CASES,MIXED,ORDINARY
from initial_talent_tracker import history
from literal_inputs_98785 import SOURCE,check,digest,pinned,native_row
from match_selections import timeline,at,remove_items
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events,iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from unit_issues_98785 import identity,OWNER_FIELDS
from well_resources_98785 import WELLS


def read(pair):
    key,path=pair
    old=key==SOURCE
    p=load_protocol(41810) if old else target_protocol()
    pinned(path,CASES[key],key)
    with closing(MPQArchive(path)) as arc:
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        data=read_member(arc,"replay.game.events")
    setup,heroes,_=history(tr)
    grey={u:info[1] for u,info in setup.items() if info[1] in heroes and heroes[info[1]][1]=="HeroGreymane"}
    states,owner=timeline(tr),OwnerHistory(tr)
    keys=Counter()
    shapes,updates,selected=defaultdict(set),defaultdict(list),defaultdict(set)
    broad=[]
    lookup,other=defaultdict(set),defaultdict(set)
    bits=0
    for i,r in enumerate(p.decode_replay_game_events(data)):
        bits+=r.pop("_bits")
        k,t,u=r["_eventid"],r["_gameloop"],r["_userid"]["m_userId"]
        if old:
            snapshot=r["m_target"] if k==105 else r["m_data"].get("TargetUnit") if k==27 else None
            if snapshot:
                other[t,snapshot["m_tag"]].add((u,tuple(snapshot["m_snapshotPoint"][c] for c in "xyz")))
        if k==28 and u in grey:
            d=r["m_delta"]
            selected[u]=set(remove_items(sorted(selected[u]),d["m_removeMask"]))|set(d["m_addUnitTags"])
        if k in (104,105) and r["m_sequence"]:
            updates[u,r["m_sequence"]].append((i,k))
        if k!=27:
            continue
        keys[u,r["m_sequence"]]+=1
        a=r["m_abil"]
        if not a or a["m_abilCmdIndex"] or a["m_abilCmdData"] is not None or a["m_abilLink"]>=40:
            continue
        link=a["m_abilLink"]
        shape,=r["m_data"]
        if shape not in ("TargetPoint","TargetUnit"):
            continue
        shapes[link].add(shape)
        obj=None
        if shape=="TargetUnit":
            s=r["m_data"][shape]
            obj=identity(t,s["m_tag"],states,owner,18 if old else 22)
            if obj and (obj[2]!=tuple(s[f] for f in OWNER_FIELDS) or (s["m_targetUnitFlags"],s["m_timer"])!=(111,0)):
                obj=None
        valid=False
        if u in grey and len(selected[u])==1:
            actor=divmod(next(iter(selected[u])),1<<(18 if old else 22))
            state=at(states.get(actor,()),t)
            valid=bool(state and state[0]<t and state[1:]==("HeroGreymane",grey[u],True))
        broad.append((i,r,link,shape,obj,valid))
    check(bits==len(data)*8,"Source stream boundary")
    common,=[n for n,ss in shapes.items() if len(ss)==2]
    selected_cases=[]
    coverage=Counter()
    for i,r,link,shape,obj,valid in broad:
        u,seq=r["_userid"]["m_userId"],r["m_sequence"]
        if not old:
            check(seq and keys[u,seq]==1,"Ambiguous key")
            for j,k in updates[u,seq]:
                check(j>i and k==104 and link!=common,"Unexpected updated dual-shape order")
                coverage[f"updates/{link}"]+=1
        if link!=common:
            continue
        coverage[shape]+=1
        if r["m_cmdFlags"]!=256:
            continue
        if obj:
            lookup[obj[1]].add(r["m_data"][shape]["m_snapshotUnitLink"])
        if valid:
            coverage["ordinary/"+shape]+=1
            if old:
                peers=set()
                if obj:
                    peers={v for uid,v in other[r["_gameloop"],r["m_data"][shape]["m_tag"]] if uid!=u}
                selected_cases.append((i,r,obj,peers))
    return common,coverage,lookup,selected_cases


def height(grid,xyz):
    w,h=struct.unpack_from("<II",grid,8)
    x,y,z=xyz
    col,dx=divmod(x,4096)
    row,dy=divmod(y,4096)
    if not (0<=col<w-1 and 0<=row<h-1):
        return False
    lines=[]
    for y0 in (row,row+1):
        a,b=struct.unpack_from("<HxxH",grid,64+(w*y0+col)*4)
        if max(a,b)>=32768:
            return False
        lines.append(((4096-dx)*a+dx*b)//256)
    return ((4096-dy)*lines[0]+dy*lines[1])//4096==z


def audit(results,wells,parent,branch):
    pinned(parent/"game-inputs.private.bin",*BASE)
    occupied={i for i,t,k in json.loads(pinned(parent/"ordinals.private.json",*LEDGER))}
    pinned(wells,2240899,WELLS)
    with closing(MPQArchive(wells)) as arc:
        grid=read_member(arc,"t3SyncHeightMap")
    common,old,_,orders=results.pop(SOURCE)
    links=defaultdict(set)
    counts=Counter()
    for n,stats,types,rows in results.values():
        for name,ids in types.items():
            links[name].update(ids)
        check(n==26 and not rows,"Different current mixed command")
        counts.update(stats)
    check(common==31 and old["ordinary/TargetPoint"]==121 and old["ordinary/TargetUnit"]==94
          and results[ORDINARY][1]["ordinary/TargetPoint"]==440
          and results[ORDINARY][1]["ordinary/TargetUnit"]==362 and counts["updates/24"]==12479,
          "Ordinary controls or current movement coverage")
    native,ledger=[],[]
    roles=Counter()
    p=target_protocol()
    last=0
    for i,r,obj,peers in orders:
        if "TargetUnit" in r["m_data"]:
            if not obj:
                continue
            tag,name,_=obj
            if len(links[name])!=1 or not name.startswith(("Hero","Town")):
                continue
            snap=r["m_data"]["TargetUnit"]
            xyz=tuple(snap["m_snapshotPoint"][k] for k in "xyz")
            if not height(grid,xyz) or (peers and peers!={xyz}):
                continue
            new_link,=links[name]
            r["m_data"]=dict(TargetUnit=dict(snap,m_snapshotUnitLink=new_link,m_tag=(tag[0]<<22)|tag[1]))
            roles[name]+=1
        else:
            roles["point"]+=1
        check(i not in occupied and r["m_cmdFlags"]==256,"Overlap or wrong source mode")
        r["m_abil"]["m_abilLink"]=26
        r["m_vector"]=None
        native.append(native_row(r,last,p))
        last=r["_gameloop"]
        ledger.append([i,last,27])
    idx=(branch/"ordinals.private.json").read_bytes()
    check(len(native)==154 and json.loads(idx)==ledger,"Ordinal mismatch: "+str(roles))
    wire=(branch/"game-inputs.private.bin").read_bytes()
    check(encode_game_events(native)==wire and [f.event for f in iter_game_events(wire)]==native,
          "Full command payload differs")
    return dict(roles=roles,rows=len(native),source_common=common,native_common=26,
                current=counts,game_sha256=digest(wire),ledger_sha256=digest(idx))


if __name__=="__main__":
    parser=ArgumentParser()
    for name in ("source","wells","parent","branch"):
        parser.add_argument(name,type=Path)
    parser.add_argument("references",nargs="+",type=Path)
    parser.add_argument("--workers",type=int,default=3)
    args=parser.parse_args()
    files={digest(f.read_bytes()):f for f in [args.source,*args.references]}
    check(set(files)==set(CASES) and digest(args.source.read_bytes())==SOURCE and
          len(files)==1+len(args.references),"Cohort mismatch")
    with ProcessPoolExecutor(args.workers) as pool:
        results=dict(zip(files,pool.map(read,files.items()),strict=True))
    print(json.dumps(audit(results,args.wells,args.parent,args.branch),indent=2,sort_keys=True))
