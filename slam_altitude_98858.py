"""Recover explicit Slam, Living Bomb and Punt attempts at live, typed hero targets."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from common_attack_orders_98858 import resolve
from dragon_orders_98858 import activation
from fractional_slam_98858 import report_file
from hero_snapshot_orders_98858 import (
    ALTITUDE, BRIGHTWING, living, mapped, references, selected_orders, unchanged_position, wing_link)
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import FAMILY, history
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical
from slam_inputs_98858 import emit
from unit_issues_98785 import identity
from unit_updates_98858 import geometry

BASE=(271064,"8bb05b9e0426b23b638694ffa0f9ddc84e5722213c00b75c5393042086828d88")
INDEX=(431912,"57af1e6dae63d43ea432efde1a3ecfa24c911ec731235ce9308229c508204ffd")
ROLES={261:("HeroBarbarian",261),572:("HeroKaelthas",387),274:("VehicleDragon",89)}
SLAM="4a99cc6e0a38d85ab33dc711281d626a7d10104e7a21ca222ce8778ec5350b5e"
BOMB="32837c2dfc119eb9840a28711b5039003883a20b15b35dbef3d4fc1610bbb912"
PUNT="fd6d77afac6f99d7cfd2456f83715156f98d87b40475b381abb990169d5df86e"


def evidence(folder,parent,binding):
    native,good,bad=references(folder,binding)
    elevation=folder/"brightwing-altitude-98858.json"
    native.update(wing_link(folder,elevation,parent))
    current=[r for r in report_file(elevation,ALTITUDE)["controls"].values() if r["build"]==98858]
    check(all(r["plus_4096"]["explicit"]>0 for r in current),"Missing explicit elevated target")
    slam=report_file(folder/"slam-targets-98858.json",SLAM)["current"]
    bomb=report_file(folder/"audit-fractional-spell-orders-98858.json",BOMB)["typed_physical_modes"]
    punt=report_file(folder/"dragon-orders-98858.json",PUNT)["evidence"]
    check(slam["build"]==98858 and slam["signatures"]=={"(1048832, 111, 0)":300},"Slam mode")
    counts={(261,1048832):300,(387,256):bomb["387/256"],(387,1048832):bomb["387/1048832"],
            (89,256):sum(v["counts"]["89/256"] for k,v in punt.items() if k!=SOURCE)}
    check(all(counts.values()),"Missing command mode")
    return native,good,bad,counts


def fresh(items):
    uses=Counter(r["m_sequence"] for _,r in items if r["_eventid"] in FAMILY)
    high=0
    for i,r in items:
        if r["_eventid"] in FAMILY:
            k=r["m_sequence"] or 0
            if r["_eventid"]==27 and k>high and uses[k]==1:
                yield i
            high=max(high,k)


def pilot(actor,owner,t,states,active):
    state=at(states.get(actor,()),t)
    return bool(state and state[0]<t and state[1:]==("VehicleDragon",owner,True)
                and active.get(actor)==(state[0],owner))


def projected_modes(items,parent):
    counts=Counter()
    for i,r in items:
        if i not in parent or r["_eventid"]!=27 or not r["m_abil"] or "TargetUnit" not in r["m_data"]:
            continue
        n=r["m_abil"]["m_abilLink"]
        if n not in ROLES:
            continue
        pr=parent[i]
        check(pr["m_abil"]==dict(r["m_abil"],m_abilLink=ROLES[n][1])
              and all(pr[k]==r[k] for k in ("_gameloop","_userid","m_sequence")),"Inconsistent parent ability")
        counts[n,r["m_cmdFlags"],pr["m_cmdFlags"]]+=1
    return counts


def generate(a):
    pinned(a.source,635140,SOURCE)
    parent=read_parent(a.parent,BASE,INDEX,target_protocol())
    occupied={(r["_userid"]["m_userId"],r["m_sequence"]) for r in parent.values() if r["_eventid"] in FAMILY}
    binding,geo=geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
    owners,peers,_,_,_,_,_,heroes,_,_=geo
    native,good,bad,modes=evidence(a.observations,parent,binding)
    old,raw,users,_,conflicts=windows(a.source,a.intervals)
    check(digest(raw)==SOURCE_GAME_SHA256,"Source member")
    with closing(MPQArchive(a.source)) as arc:
        tracker=read_member(arc,"replay.tracker.events")
        slots=old.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    tr=list(old.decode_replay_tracker_events(tracker))
    teams={users[s["m_userId"]]:s["m_teamId"] for s in slots if s.get("m_hero") and s["m_userId"] in users}
    states=timeline(tr)
    active=activation(tr,tracker,old,teams,True)
    histories,frames=history(old,raw)
    prior=sum((projected_modes(items,parent) for items in histories.values()),Counter())
    chosen=[]
    accepted,misses=Counter(),Counter()
    for u,items in histories.items():
        fresh_keys=set(fresh(items))
        for i,r,actor,anchor in selected_orders(items):
            if i in parent or not r["m_abil"] or "TargetUnit" not in r["m_data"]:
                continue
            n=r["m_abil"]["m_abilLink"]
            if n not in ROLES:
                continue
            tick=r["_gameloop"]
            src=r["m_data"]["TargetUnit"]
            obj=identity(tick,src["m_tag"],states,owners,18)
            if not obj or obj[0] not in heroes:
                misses[f"{n}/outside_live_primary"]+=1
                continue
            tag,name,pair=obj
            who,new=ROLES[n]
            flags,={delete_zero_bit(r["m_cmdFlags"],b) for b in range(9,15)}
            if (i not in fresh_keys or (u,r["m_sequence"]) in occupied
                    or r["m_abil"]!=dict(m_abilLink=n,m_abilCmdIndex=0,m_abilCmdData=None)
                    or any(r.get(f) is not None for f in ("m_unitGroup","m_vector","m_otherUnit"))
                    or not modes.get((new,flags)) or not prior[n,r["m_cmdFlags"],flags]):
                misses[f"{n}/mode_or_key"]+=1
                continue
            if (anchor not in parent or actor is None or not mapped(actor,parent[anchor],u)
                    or teams[users[u]]==teams[pair[0]]):
                misses[f"{n}/selection_or_side"]+=1
                continue
            if n==274:
                valid=pilot(actor,users[u],tick,states,active)
            else:
                valid=living(actor,users[u],tick,states,heroes,conflicts) and heroes[actor][0]==who
            if not valid or not living(tag,pair[0],tick,states,heroes,conflicts):
                misses[f"{n}/lifetime"]+=1
                continue
            if not unchanged_position(peers[tag,tick],src):
                misses[f"{n}/position_conflict"]+=1
                continue
            snap=resolve(r,obj,geo,native,good,bad,brightwing=name==BRIGHTWING)
            if snap is None:
                misses[f"{n}/target_or_height"]+=1
                continue
            for j,row in ((i,r),(anchor,next(s for x,s in items if x==anchor))):
                prev,frame=frames[j]
                check(encode_physical(old,row,prev)==frame,"Source frame mismatch")
            check(src["m_snapshotPoint"]==snap["m_snapshotPoint"],"Moved snapshot")
            translated=dict(r,m_abil=dict(r["m_abil"],m_abilLink=new),m_cmdFlags=flags,
                            m_vector=None,m_data={"TargetUnit":snap})
            chosen.append((i,translated))
            accepted[f"{n}/{name}"]+=1
    check(chosen and len({i for i,r in chosen})==len(chosen),"Missing or duplicate orders")
    receipt=dict(source=SOURCE,baseline=len(parent),build=98858,map_sha256=binding["map_sha256"],
                 altitude=ALTITUDE,accepted=accepted,excluded=misses,
                 prior_modes={"/".join(map(str,k)):v for k,v in prior.items()},
                 vehicle_state_projected=False,cast_execution_verified=False,playback_verified=False,
                 synchronization_verified=False,**emit(sorted(chosen),a.output))
    (a.output/"receipt.json").write_bytes((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
    return receipt


if __name__=="__main__":
    cli=ArgumentParser()
    for name in ("source","gate","wells","curve","catalogs","observations","intervals","parent","output"):
        cli.add_argument(name,type=Path)
    print(json.dumps(generate(cli.parse_args()),sort_keys=True))
