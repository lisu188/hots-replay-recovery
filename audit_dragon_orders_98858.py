"""Rebuild 41810 vehicle issues by target shape from exclusive active Dragon Knight intervals."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from audit_common_attack_orders_98858 import height
from audit_fractional_spell_orders_98858 import REFERENCES, recording
from command_snapshot_owners import OWNER_FIELDS, OwnerHistory
from dragon_orders_98858 import BASE, CASES, LEDGER
from initial_talent_tracker import history
from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned
from match_selections import remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events, iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames
from unit_issues_98785 import identity
from well_resources_98785 import WELLS

EXTRA = {k for k in REFERENCES if k[:8] in ("efae33cc","61eb4dbe","d7f881b8")}
COHORT = set(CASES)|EXTRA


def periods(tracker,setup):
    activated = {e["_gameloop"] for e in tracker if e.get("m_eventName")==b"DragonKnightActivated"}
    users = {slot[1]:u for u,slot in setup.items()}
    active = {}
    for tag,seq in timeline(tracker).items():
        if seq[0][1]!="VehicleDragon":
            continue
        # A vehicle can remain active at the end of the recording.
        for now,end in zip(seq,seq[1:]+[(tracker[-1]["_gameloop"],)],strict=True):
            t,name,owner,alive=now
            if name=="VehicleDragon" and alive and owner in users:
                check(t in activated and tag not in active and t<end[0],"Invalid owner interval")
                active[tag]=(t,end[0],users[owner])
    check(len(active)==len(activated)==4 and {v[0] for v in active.values()}==activated,"Incomplete intervals")
    return active


def inspect(pair):
    key,path=pair
    if key in EXTRA:
        return {},recording(pair)[1],[]
    old=key==SOURCE
    pinned(path,CASES[key],key)
    p=load_protocol(41810) if old else target_protocol()
    bits=18 if old else 22
    with closing(MPQArchive(path)) as arc:
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        raw=read_member(arc,"replay.game.events")
    setup=history(tr)[0]
    teams={setup[s["m_userId"]][1]:s["m_teamId"] for s in slots if s.get("m_hero") and s["m_userId"] in setup}
    active=periods(tr,setup)
    pilots={v[2] for v in active.values()}
    states,owners=timeline(tr),OwnerHistory(tr)
    peers,selected=defaultdict(set),defaultdict(list)
    shapes,seen=defaultdict(set),defaultdict(set)
    typed=Counter()
    outside=set()
    rows=[]
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        u,t,k=r["_userid"]["m_userId"],r["_gameloop"],r["_eventid"]
        if u in pilots and k in (28,29):
            check(k==28 and r["m_controlGroupId"]==10,"Unexpected pilot selection")
            d=r["m_delta"]
            selected[u]=sorted(set(remove_items(selected[u],d["m_removeMask"])+d["m_addUnitTags"]))
        snap=r["m_target"] if k==105 else r["m_data"].get("TargetUnit") if k==27 else None
        if snap and old:
            peers[t,snap["m_tag"]].add((u,tuple(snap["m_snapshotPoint"][c] for c in "xyz")))
        if k!=27 or not r["m_abil"]:
            continue
        obj=None
        if snap and (snap["m_targetUnitFlags"],snap["m_timer"])==(111,0):
            obj=identity(t,snap["m_tag"],states,owners,bits)
            if obj and obj[1].startswith("Hero") and obj[2]==tuple(snap[c] for c in OWNER_FIELDS):
                if not old:
                    check(encode_game_events([native_row(r,prev,p)])==frame,"Native typed order")
                typed[obj[1],snap["m_snapshotUnitLink"]]+=1
            else:
                obj=None
        n=r["m_abil"]["m_abilLink"]
        actor=divmod(selected[u][0],1<<bits) if len(selected[u])==1 else None
        start,end,who=active.get(actor,(0,0,None))
        if not (start<t<end and who==u):
            outside.add(n)
            continue
        shape,=r["m_data"]
        seen[n].add(actor)
        shapes[n].add(shape)
        if shape not in ("TargetPoint","TargetUnit") or r["m_cmdFlags"]!=256:
            continue
        check(encode_physical(p,r,prev)==frame,"Source frame")
        if not old:
            check(encode_game_events([native_row(r,prev,p)])==frame,"Native vehicle frame")
        rows.append((i,r,obj))
    unique={n:next(iter(s)) for n,s in shapes.items()
            if n not in outside and len(s)==1 and len(seen[n])>=2}
    modes=Counter()
    sought=[]
    for i,r,obj in rows:
        n=r["m_abil"]["m_abilLink"]
        if n not in unique:
            continue
        shape=unique[n]
        t,u=r["_gameloop"],r["_userid"]["m_userId"]
        check(r["m_abil"]==dict(m_abilLink=n,m_abilCmdData=None,m_abilCmdIndex=0)
              and all(r.get(f) is None for f in ("m_unitGroup","m_vector","m_otherUnit")),"Bad mode")
        others=set()
        if shape=="TargetUnit":
            check(obj and teams[obj[2][0]]!=teams[setup[u][1]],"Bad relation")
            tag=r["m_data"][shape]["m_tag"]
            others={v for uid,v in peers[t,tag] if uid!=u}
        modes[shape,n]+=1
        if old:
            sought.append((i,r,obj[1] if obj else None,others))
    return modes,typed,sought


def roles(modes):
    check(len(modes)==2 and {shape for shape,n in modes}=={"TargetUnit","TargetPoint"}
          and len({n for shape,n in modes})==2 and all(count>0 for count in modes.values()),
          "Nonunique vehicle inputs")
    return dict(modes.keys())


def compare(output,expected,ledger):
    index=(output/"ordinals.private.json").read_bytes()
    check(json.loads(index)==ledger and len(ledger)==31,"Source ordinal mismatch")
    wire=(output/"game-inputs.private.bin").read_bytes()
    check(encode_game_events(expected)==wire and [item.event for item in iter_game_events(wire)]==expected,
          "Vehicle payload differs")
    return dict(rows=len(ledger),game_sha256=digest(wire),ledger_sha256=digest(index))


def verify(results,wells,parent,output):
    pinned(parent/"game-inputs.private.bin",*BASE)
    occupied={i for i,t,k in json.loads(pinned(parent/"ordinals.private.json",*LEDGER))}
    pinned(wells,2240899,WELLS)
    with closing(MPQArchive(wells)) as arc:
        grid=read_member(arc,"t3SyncHeightMap")
    source=roles(results[SOURCE][0])
    mappings=[roles(results[k][0]) for k in CASES if k!=SOURCE]
    check(len(mappings)==2 and mappings[0]==mappings[1],"Different current links")
    target=mappings[0]
    types=sum((v[1] for k,v in results.items() if k!=SOURCE),Counter())
    current=target_protocol()
    expected,ledger=[],[]
    rejected,counts=Counter(),Counter()
    evidence={}
    last=0
    for i,r,name,others in results[SOURCE][2]:
        shape,=r["m_data"]
        check(i not in occupied and r["m_abil"]["m_abilLink"]==source[shape],"Occupied or different role")
        payload=r["m_data"]
        if shape=="TargetUnit":
            snap=payload[shape]
            xyz=tuple(snap["m_snapshotPoint"][c] for c in "xyz")
            check(not others or others=={xyz},"Conflicting concurrent witness")
            if not height(grid,xyz):
                rejected["terrain"]+=1
                continue
            candidates={link for n,link in types if n==name}
            if not candidates:
                rejected["native_type"]+=1
                continue
            link,=candidates
            check({n for n,l in types if l==link}=={name},"Nonunique native type")
            slot,gen=divmod(snap["m_tag"],1<<18)
            payload={shape:dict(snap,m_snapshotUnitLink=link,m_tag=(slot<<22)|gen)}
            evidence[name]=[link,types[name,link]]
        counts[name or "point"]+=1
        row=dict(r,m_abil=dict(r["m_abil"],m_abilLink=target[shape]),m_vector=None,m_data=payload)
        expected.append(native_row(row,last,current))
        last=r["_gameloop"]
        ledger.append([i,last,27])
    check(rejected=={"terrain":2,"native_type":1},"Unknown omissions")
    return dict(source=source,target=target,typed_native_counts=evidence,counts=counts,excluded=rejected,
                **compare(output,expected,ledger))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for arg in ("source","wells","parent","output"):
        parser.add_argument(arg,type=Path)
    parser.add_argument("references",nargs="+",type=Path)
    parser.add_argument("--workers",type=int,default=3)
    args=parser.parse_args()
    files={digest(f.read_bytes()):f for f in [args.source,*args.references]}
    check(set(files)==COHORT and len(COHORT)==1+len(args.references)==6
          and digest(args.source.read_bytes())==SOURCE,"Wrong cohort")
    with ProcessPoolExecutor(args.workers) as pool:
        results=dict(zip(files,pool.map(inspect,files.items()),strict=True))
    print(json.dumps(verify(results,args.wells,args.parent,args.output),indent=2,sort_keys=True))
