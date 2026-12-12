"""Recover ordinary Greymane attacks and Living Bomb attempts on live opening structures."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from brightwing_attack_orders_98858 import COMMON,MAP,TYPED
from command_snapshot_owners import OWNER_FIELDS,OwnerHistory
from common_attack_orders_98858 import CASES,ORDINARY
from fractional_slam_98858 import report_file
from hero_snapshot_orders_98858 import living,mapped,selected_orders,unchanged_position
from input_revive_windows_98858 import windows
from kael_points_98858 import CONTROLS
from literal_inputs_98785 import SOURCE,SOURCE_GAME_SHA256,check,digest,native_row,pinned
from match_selections import at,remove_items,timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import FAMILY,history
from project_rank_targets import lifetime_ends
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical,iter_frames
from slam_inputs_98858 import emit
from tyrande_mark_98858 import fresh_keys
from unit_issues_98785 import identity,stock_anchors
from unit_updates_98858 import geometry
from well_resources_98785 import WELLS

BASE=(277779,"d4504199686dd8d6ae110b172c2a1b223cbf33da93c37c700918fc19d33d6fbe")
INDEX=(439020,"bcfee54f83957988cda246001e54d65ea5048d72234060e9476df7598c4a2452")
BOMBS="375adbf6b018b79504f7b3a9336520abb2243d45cd591fbe04e46256491c8605"
DRAGON,=[k for k in TYPED if k.startswith("3b8e4755")]
SAMPLES={k:n for k,n in CONTROLS.items() if k[:8] in ("61eb4dbe","efae33cc")}
SAMPLES.update({DRAGON:TYPED[DRAGON][0],ORDINARY:CASES[ORDINARY]})
TOWER="TownCannonTowerL2"
GATE="TownGateL215BRUL"
WALL="TownWallRadial4L2"
ROLES={31:("HeroGreymane",26,{GATE,WALL}),572:("HeroKaelthas",387,{TOWER})}


def exact(r,ability,flags):
    return (r["m_abil"]==dict(m_abilLink=ability,m_abilCmdIndex=0,m_abilCmdData=None)
            and r["m_cmdFlags"]==flags and set(r["m_data"])=={"TargetUnit"}
            and all(r.get(f) is None for f in ("m_unitGroup","m_vector","m_otherUnit"))
            and type(r["m_sequence"]) is int and r["m_sequence"]>0)


def placement(s,kind,obj,fixed,ends,t):
    tag,name,pair=obj
    xyz=tuple(s["m_snapshotPoint"][c] for c in "xyz")
    return (tag[1]==1 and kind==name and fixed.get(tag)==(xyz,name) and t<ends.get(tag,t+1)
            and pair in ((11,11),(12,12)) and pair==tuple(s[c] for c in OWNER_FIELDS)
            and (s["m_targetUnitFlags"],s["m_timer"])==(111,0))


def control(job):
    key,path,stock=job
    pinned(path,SAMPLES[key],key)
    p=target_protocol()
    with closing(MPQArchive(path)) as arc:
        head=p.decode_replay_header(arc.header["user_data_header"]["content"])
        v=head["m_version"]
        check([v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"]]==[98858]*3
              and head["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Control build")
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        game=read_member(arc,"replay.game.events")
        if key==DRAGON:
            check(p.decode_replay_details(read_member(arc,"replay.details"))["m_cacheHandles"][-1][8:].hex()==MAP,
                  "Wrong control map")
    fixed=stock_anchors(stock,tr) if key==DRAGON else {}
    ends=lifetime_ends(tr,fixed)
    births={(r["m_unitTagIndex"],r["m_unitTagRecycle"]):r["m_unitTypeName"].decode()
            for r in tr if r["_eventid"]==1 and r["_gameloop"]==0}
    users={r["m_userId"]:r["m_playerId"] for r in tr if r["_eventid"]==9}
    sides={r["m_userId"]:slots[r["m_slotId"]]["m_teamId"] for r in tr if r["_eventid"]==9}
    states,owners=timeline(tr),OwnerHistory(tr)
    banks=defaultdict(set)
    counts,actor_modes,labels,seen=Counter(),Counter(),Counter(),Counter()
    witnesses=[]
    for r,prev,frame in iter_frames(p,game):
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
        if k!=27:
            continue
        token=u,r["m_sequence"]
        seen[token]+=1
        link=(r["m_abil"] or {}).get("m_abilLink")
        flags=r["m_cmdFlags"]
        if (link,flags) not in ((26,256),(387,256),(387,1048832)) or not exact(r,link,flags):
            continue
        s=r["m_data"]["TargetUnit"]
        obj=identity(t,s["m_tag"],states,owners,22)
        if not obj or obj[2]!=tuple(s[c] for c in OWNER_FIELDS):
            continue
        tag,name,pair=obj
        check(native_encode([native_row(r,prev,p)])==encode_physical(p,r,prev)==frame,"Control frame")
        selection=banks[u]
        actor=at(states.get(divmod(next(iter(selection or ()),0),1<<22),()),t)
        if not selection or len(selection)!=1 or not actor or actor[0]>=t or actor[2:]!=(users[u],True):
            continue
        if actor[1]==("HeroKaelthas" if link==387 else "HeroGreymane"):
            actor_modes[link,flags]+=1
        if key==DRAGON and link==26 and name in (GATE,WALL):
            if not placement(s,births.get(tag),obj,fixed,ends,t):
                continue
        elif key in CONTROLS and link==387 and name==TOWER and actor[1]=="HeroKaelthas":
            if (tag[1]!=1 or births.get(tag)!=name or len([e for e in states[tag] if e[0]<=t])!=1
                    or (s["m_targetUnitFlags"],s["m_timer"])!=(111,0) or pair not in ((11,11),(12,12))):
                continue
        else:
            continue
        check(sides[u]!=pair[0]-11,"Allied control")
        labels[name,s["m_snapshotUnitLink"]]+=1
        counts[link,flags,name]+=1
        witnesses.append(token)
    check(all(seen[token]==1 for token in witnesses),"Repeated control key")
    return key,counts,actor_modes,labels


def project(a):
    parent=read_parent(a.parent,BASE,INDEX,target_protocol())
    common=report_file(a.observations/"common-attack-orders-98858.json",COMMON)
    bomb=report_file(a.observations/"kael-bomb-targets-98858.json",BOMBS)
    check(common["map_sha256"]==bomb["map_sha256"]==WELLS and common["source"]==SOURCE
          and bomb["original_casts"]==256,"Prior command evidence")
    files={digest(f.read_bytes()):f for f in a.controls}
    check(set(files)==set(SAMPLES) and len(a.controls)==4,"Reference set")
    with ProcessPoolExecutor(a.workers) as pool:
        jobs=[(k,v,a.stock) for k,v in sorted(files.items())]
        results=list(pool.map(control,jobs))
    typed,modes,labels=[sum(v,Counter()) for v in zip(*(x[1:] for x in results))]
    current={}
    for name in (GATE,WALL,TOWER):
        link,={n for typ,n in labels if typ==name}
        check({typ for typ,n in labels if n==link}=={name},"Shared live structure label")
        current[name]=link
    binding,geo=geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
    owners,peers,old_links,_,_,fixed,ends,heroes,cut,_=geo
    lookup={tag:(xyz,name) for tag,(name,xyz,pair) in fixed.items()}
    old,raw,users,_,conflicts=windows(a.source,a.intervals)
    check(digest(raw)==SOURCE_GAME_SHA256,"Original game member")
    with closing(MPQArchive(a.source)) as arc:
        tr=list(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        slots=old.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    states=timeline(tr)
    sides={r["m_userId"]:slots[r["m_slotId"]]["m_teamId"] for r in tr if r["_eventid"]==9}
    occupied={(r["_userid"]["m_userId"],r["m_sequence"]) for r in parent.values() if r["_eventid"] in FAMILY}
    histories,frames=history(old,raw)
    chosen=[]
    accepted=Counter()
    for u,items in histories.items():
        fresh=set(fresh_keys(items))
        for i,r,actor,anchor in selected_orders(items):
            ability=(r["m_abil"] or {}).get("m_abilLink")
            if i in parent or ability not in ROLES or not exact(r,ability,r["m_cmdFlags"]):
                continue
            caster,target,allowed=ROLES[ability]
            t=r["_gameloop"]
            s=r["m_data"]["TargetUnit"]
            obj=identity(t,s["m_tag"],states,owners,18)
            if not obj or obj[1] not in allowed or actor not in heroes or heroes[actor][0]!=caster:
                continue
            tag,name,pair=obj
            check(i in fresh and (u,r["m_sequence"]) not in occupied and anchor in parent
                  and mapped(actor,parent[anchor],u) and living(actor,users[u],t,states,heroes,conflicts),
                  "Source key, selection or life")
            check(0<t<cut and tag in fixed and placement(s,fixed[tag][0],obj,lookup,ends,t)
                  and fixed[tag][2]==pair and sides[u]!=pair[0]-11 and old_links[name]=={s["m_snapshotUnitLink"]}
                  and unchanged_position(peers[tag,t],s),"Placement, ownership or lifetime")
            flags,={delete_zero_bit(r["m_cmdFlags"],b) for b in range(9,15)}
            check(typed[target,flags,name] and modes[target,flags],"Unsupported control mode")
            prev,frame=frames[i]
            check(encode_physical(old,r,prev)==frame,"Source frame")
            snap=dict(s,m_tag=(tag[0]<<22)|tag[1],m_snapshotUnitLink=current[name])
            chosen.append((i,dict(r,m_cmdFlags=flags,m_abil=dict(r["m_abil"],m_abilLink=target),
                                  m_data={"TargetUnit":snap},m_vector=None)))
            accepted[f"{target}/{flags}/{name}"]+=1
    check(len(chosen)==11,"Fixed order scope")
    def serial(counts):
        return {"/".join(map(str,k)):n for k,n in counts.items()}
    report=dict(source=SOURCE,baseline=len(parent),build=98858,root=ROOT,map_sha256=binding["map_sha256"],
                controls={k:dict(typed=serial(c),actor_modes=serial(m)) for k,c,m,l in results},
                labels=current,accepted=accepted,cast_execution_verified=False,
                synchronization_verified=False,playback_verified=False,**emit(sorted(chosen),a.output))
    (a.output/"receipt.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    return report


if __name__=="__main__":
    cli=ArgumentParser()
    for name in ("source","gate","wells","curve","catalogs","observations","intervals","stock","parent","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("controls",nargs=4,type=Path)
    cli.add_argument("--workers",type=int,default=2)
    print(json.dumps(project(cli.parse_args()),sort_keys=True))
