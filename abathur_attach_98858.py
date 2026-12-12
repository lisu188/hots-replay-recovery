"""Recover primary-hero Symbiote orders anchored by a birth and the next selection."""
from argparse import ArgumentParser
from bisect import bisect_right
from collections import Counter
from contextlib import closing
import json
from pathlib import Path

from abathur_orders_98858 import HERO, REFERENCE, SYM, check_card, read_match, tag
from anchored_closes_98858 import read_parent
from common_attack_orders_98858 import resolve
from hero_snapshot_orders_98858 import living, mapped, references, unchanged_position
from initial_talent_tracker import history
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row
from match_selections import at, remove_items
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import FAMILY
from point_sessions_98785 import strip
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical, iter_frames
from slam_inputs_98858 import emit
from tyrande_mark_98858 import fresh_keys
from unit_issues_98785 import identity, OwnerHistory, OWNER_FIELDS
from unit_updates_98858 import geometry

BASE=(275786,"fc6f2dfdcab956d3a68a589ec5a65edeadb9d606ce80b480dab956f80aac5f21")
INDEX=(436479,"1e3476b8fc00c5839c8bb16922499a7094810a7c71dcb864c66e9620871bb209")


def mode(r,link):
    return (r["m_abil"]==dict(m_abilLink=link,m_abilCmdIndex=0,m_abilCmdData=None)
            and r["m_cmdFlags"]==256 and set(r["m_data"])=={"TargetUnit"}
            and all(r.get(f) is None for f in ("m_unitGroup","m_vector","m_otherUnit")))


def follow(t,key,delta_tick,delta,bits):
    return (delta_tick-t in (2,3) and delta["m_subgroupIndex"]==0
            and delta["m_removeMask"]=={"None":None}
            and delta["m_addUnitTags"]==[(key[0]<<bits)|key[1]]
            and delta["m_addSubgroups"]==[dict(m_unitLink=438 if bits==22 else 302,
               m_subgroupPriority=9,m_intraSubgroupPriority=1,m_count=1)])


def inspect(path,modern):
    p,raw,user,owner,lives,hero,states,limit,births,_=read_match(path,modern)
    bits,link=(22,199) if modern else (18,166)
    actor=tag(hero)
    word=(actor[0]<<bits)|actor[1]
    with closing(MPQArchive(path)) as arc:
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    users={u:v[1] for u,v in history(tr)[0].items()}
    team={users[s["m_userId"]]:s["m_teamId"] for s in slots if s.get("m_hero") and s["m_userId"] in users}
    owners=OwnerHistory(tr)
    check(users[user]==owner,"Issuer owner")
    actions,bank,items=[],{},[]
    selected=set()
    counts=Counter()
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        t,k,u=r["_gameloop"],r["_eventid"],r["_userid"]["m_userId"]
        if t>=limit:
            continue
        if k==27 and r["m_abil"] and r["m_abil"]["m_abilLink"]==link:
            check(u==user and mode(r,link),"Shared link or other mode")
        if u!=user:
            continue
        check(k not in (25,29,101,102),"Selection state invalidated")
        if k in FAMILY:
            items.append((i,r))
        if k not in (28,27):
            continue
        check(encode_physical(p,r,prev)==frame and (not modern or native_encode([native_row(r,prev,p)])==frame),
              "Physical frame")
        if k==28:
            check(r["m_controlGroupId"]==10,"Selection bank")
            delta=r["m_delta"]
            after=set(remove_items(sorted(selected),delta["m_removeMask"]))|set(delta["m_addUnitTags"])
            for added,changed in ((True,after-selected),(False,selected-after)):
                for value in changed:
                    seq=states[divmod(value,1<<bits)]
                    if seq[0][1]==SYM:
                        stamp=seq[0] if added else seq[-1]
                        check(stamp[2:]==(owner,added) and t-stamp[0] in (1,2),"Symbiote selection timing")
                        counts["symbiote_added" if added else "symbiote_removed"]+=1
            check(modern or word in after,"Original Abathur removed")
            selected=after
            bank[i]=r
        else:
            if r["m_abil"] and r["m_abil"]["m_abilLink"]==link:
                actions.append((i,strip(r),selected=={word}))
    first=next(iter(bank))
    check(bank[first]["m_delta"]["m_addUnitTags"]==[word] and
          bank[first]["m_delta"]["m_addSubgroups"]==[dict(m_unitLink=493 if modern else 60,
          m_subgroupPriority=1,m_intraSubgroupPriority=1,m_count=1)],"Opening actor")
    selections=list(bank)
    eligible=set(fresh_keys(items))
    per_loop=Counter(r["_gameloop"] for _,r in items if r["_eventid"]==27)
    offsets=Counter()
    targets=Counter()
    admitted=[]
    for i,r,singleton in actions:
        t=r["_gameloop"]
        s=r["m_data"]["TargetUnit"]
        obj=identity(t,s["m_tag"],states,owners,bits)
        if not obj or not obj[1].startswith("Hero"):
            continue
        counts["hero_orders"]+=1
        check(singleton and i in eligible and per_loop[t]==1 and (s["m_targetUnitFlags"],s["m_timer"])==(111,0)
              and obj[2]==tuple(s[k] for k in OWNER_FIELDS) and team[owner]==team[obj[2][0]]
              and obj[2][0]!=owner,"Selection, sequence, target or side")
        state=at(states[actor],t)
        check(state[0]<t and state[1:]==(HERO,owner,True),"Inactive actor")
        matches=[life.key for life in lives if life.born==t+1]
        if any(life.born<=t<=life.died for life in lives) or len(matches)!=1:
            counts["active_or_missing_birth"]+=1
            continue
        nxt=bank[selections[bisect_right(selections,i)]]
        check(follow(t,matches[0],nxt["_gameloop"],nxt["m_delta"],bits),"Next selection generation")
        (x,y),=births[t+1,SYM]
        pt=s["m_snapshotPoint"]
        offset=(x-pt["x"]//4096,y-pt["y"]//4096)
        offsets[offset]+=1
        targets[obj[1]]+=1
        admitted.append((i,r,obj,offset))
    counts.update(selection_frames=len(bank),physical=len(actions),with_birth_and_selection=len(admitted))
    report=dict(counts=counts,hero_types=targets,signed_cell_offsets={f"{x},{y}":n for (x,y),n in offsets.items()},
                link=link,flags=256,until_exclusive=limit)
    return admitted,report,first,actor,user,states


def project(a):
    parent=read_parent(a.parent,BASE,INDEX,target_protocol())
    check_card(a.catalogs,a.gate,a.wells)
    controls,control,*_=inspect(a.reference,True)
    items,source,opening,actor,user,states=inspect(a.source,False)
    check(opening==397 and mapped(actor,parent[opening],user)
          and parent[opening]["m_delta"]["m_addSubgroups"][0]["m_unitLink"]==493,"Parent Abathur")
    observed={delta for _,_,_,delta in controls}
    binding,geo=geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
    native,good,bad=references(a.observations,binding)
    _,raw,users,_,conflicts=windows(a.source,a.intervals)
    check(digest(raw)==SOURCE_GAME_SHA256,"Source member")
    occupied={(r["_userid"]["m_userId"],r["m_sequence"]) for r in parent.values() if r["_eventid"] in FAMILY}
    accepted=[]
    counts,skip,delta_counts=Counter(),Counter(),Counter()
    for i,r,obj,delta in items:
        t=r["_gameloop"]
        tag_key,name,pair=obj
        old=r["m_data"]["TargetUnit"]
        if i in parent:
            skip["parent"]+=1
            continue
        check(delta in observed and (user,r["m_sequence"]) not in occupied,"Offset or key lacks support")
        check(living(actor,users[user],t,states,geo[7],conflicts)
              and living(tag_key,pair[0],t,states,geo[7],conflicts),"Unresolved lifetime")
        check(unchanged_position(geo[1][tag_key,t],old),"Conflicting position")
        snap=resolve(r,obj,geo,native,good,bad)
        if snap is None:
            skip["type_or_height"]+=1
            continue
        check({delete_zero_bit(r["m_cmdFlags"],b) for b in range(9,15)}=={256}
              and old["m_snapshotPoint"]==snap["m_snapshotPoint"],"Flags or XYZ")
        event=dict(r,m_abil=dict(r["m_abil"],m_abilLink=199),m_vector=None,m_data={"TargetUnit":snap})
        accepted.append((i,event))
        counts[name]+=1
        delta_counts["same_cell" if delta==(0,0) else "different_cell"]+=1
    check(len(accepted)+sum(skip.values())==len(items)==32 and len(controls)==25,"Coverage")
    report=dict(source=SOURCE,reference=REFERENCE,baseline=len(parent),build=98858,root=ROOT,
                map_sha256=binding["map_sha256"],ten=source,control=control,accepted=counts,
                added_cell_comparison=delta_counts,excluded=skip,target_allocation_verified=False,
                synchronization_verified=False,playback_verified=False,**emit(accepted,a.output))
    (a.output/"receipt.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    return report


if __name__=="__main__":
    cli=ArgumentParser()
    for name in ("source","reference","gate","wells","curve","catalogs","observations","intervals","parent","output"):
        cli.add_argument(name,type=Path)
    print(json.dumps(project(cli.parse_args()),sort_keys=True))
