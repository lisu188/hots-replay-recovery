"""Translate selected Hunter's Mark attempts at supported primary hero generations."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from common_attack_orders_98858 import resolve
from fractional_slam_98858 import report_file
from hero_snapshot_orders_98858 import (
    BRIGHTWING, living, mapped, references, selected_orders, unchanged_position, wing_link)
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE,SOURCE_GAME_SHA256,check,digest,pinned
from match_selections import at,timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from nova_selection_98858 import NOVA,observe
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import FAMILY,history
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical
from slam_inputs_98858 import emit
from tyrande_mark_controls_98858 import ACTOR, OLD, CURRENT
from unit_issues_98785 import identity
from unit_updates_98858 import geometry

BASE=(271748,"e6240f1440f2a9b9ef6a31e899f43e57d641fe263686238e2e23649f7e775abd")
INDEX=(432340,"eb36b6d5c951593d4f2f8664cc317b91982221ad64b216fcaf5beff5c432e459")
EVIDENCE="11ca193a47b5e0d5a2f17711afa2622937020537f67894bb79f29305b1d2ab8a"


def confirm(report):
    cases=report["cases"]
    check(report["current_root"]==ROOT and set(cases)==set(OLD)|set(CURRENT),"Reference identity")
    for key,r in cases.items():
        mark,heal=(115,351) if key in OLD else (668,674)
        check(r["roles"].get(f"{mark}/enemy") and not r["roles"].get(f"{mark}/ally")
              and r["roles"].get(f"{heal}/ally") and not r["roles"].get(f"{heal}/enemy"),
              "Target-side ambiguity")
    check(all(cases[k]["hero_modes"].get("256") for k in OLD),"Unconfirmed old mode")
    return sum(cases[k]["hero_modes"].get("256",0) for k in CURRENT)


def primary(row):
    return (row.get("m_abil")==dict(m_abilLink=115,m_abilCmdIndex=0,m_abilCmdData=None)
            and row["m_cmdFlags"]==256 and set(row["m_data"])=={"TargetUnit"}
            and all(row.get(f) is None for f in ("m_unitGroup","m_vector","m_otherUnit")))


def fresh_keys(items):
    counts=Counter(r["m_sequence"] for _,r in items if r["_eventid"] in FAMILY)
    high=0
    for i,r in items:
        if r["_eventid"] in FAMILY:
            key=r["m_sequence"] or 0
            if r["_eventid"]==27 and key>high and counts[key]==1:
                yield i
            high=max(high,key)


def project(a):
    pinned(a.source,635140,SOURCE)
    evidence=report_file(a.controls,EVIDENCE)
    matches=confirm(evidence)
    check(matches==28,"Unconfirmed 98858 mode")
    parent=read_parent(a.parent,BASE,INDEX,target_protocol())
    occupied={(r["_userid"]["m_userId"],r["m_sequence"]) for r in parent.values() if r["_eventid"] in FAMILY}
    binding,geo=geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
    owners,peers,_,_,_,_,_,heroes,_,_=geo
    native,good,bad=references(a.observations,binding)
    native.update(wing_link(a.observations,a.observations/"brightwing-altitude-98858.json",parent))
    _,_,_,_,exact,different=observe(a.nova,a.nova_map,a.catalogs)
    good.update(exact)
    bad.update(different)
    native.add((NOVA,112))
    old,raw,users,_,conflicts=windows(a.source,a.intervals)
    check(digest(raw)==SOURCE_GAME_SHA256,"Source member")
    with closing(MPQArchive(a.source)) as arc:
        states=timeline(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        slots=old.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    teams={users[s["m_userId"]]:s["m_teamId"] for s in slots if s.get("m_hero") and s["m_userId"] in users}
    casters={s["m_userId"] for s in slots if s.get("m_hero")==b"Tyrande" and s["m_control"]==2 and not s["m_observe"]}
    histories,frames=history(old,raw)
    chosen=[]
    accepted,misses=Counter(),Counter()
    for u,items in histories.items():
        fresh=set(fresh_keys(items))
        by_index=dict(items)
        for i,r,actor,anchor in selected_orders(items):
            if not r["m_abil"] or r["m_abil"]["m_abilLink"]!=115:
                continue
            prev,frame=frames[i]
            check(encode_physical(old,r,prev)==frame,"Source command")
            if not primary(r) or i in parent or i not in fresh or (u,r["m_sequence"]) in occupied:
                misses["shape_key_or_existing"]+=1
                continue
            tick=r["_gameloop"]
            if (u not in casters or anchor not in parent or actor not in heroes
                    or not mapped(actor,parent[anchor],u) or heroes[actor][0]!=ACTOR
                    or not living(actor,users[u],tick,states,heroes,conflicts)):
                misses["actor"]+=1
                continue
            before,wire=frames[anchor]
            check(encode_physical(old,by_index[anchor],before)==wire,"Selection frame")
            src=r["m_data"]["TargetUnit"]
            tag=divmod(src["m_tag"],1<<18)
            state=at(states.get(tag,()),tick)
            if state and state[1]=="VehicleDragon":
                misses["vehicle"]+=1
                continue
            obj=identity(tick,src["m_tag"],states,owners,18)
            if not obj or tag not in heroes or not living(tag,obj[2][0],tick,states,heroes,conflicts):
                misses["target_lifetime"]+=1
                continue
            name,pair=obj[1:]
            if teams[users[u]]==teams[pair[0]]:
                misses["same_side"]+=1
                continue
            if not unchanged_position(peers[tag,tick],src):
                misses["position_conflict"]+=1
                continue
            snap=resolve(r,obj,geo,native,good,bad,brightwing=name==BRIGHTWING)
            if snap is None:
                misses["type_or_height"]+=1
                continue
            flags,={delete_zero_bit(r["m_cmdFlags"],b) for b in range(9,15)}
            check(flags==256 and src["m_snapshotPoint"]==snap["m_snapshotPoint"],"Moved snapshot")
            translated=dict(r,m_abil=dict(r["m_abil"],m_abilLink=668),m_cmdFlags=flags,
                            m_vector=None,m_data={"TargetUnit":snap})
            chosen.append((i,translated))
            accepted[name]+=1
    physical=evidence["cases"][SOURCE]["counts"]["physical"]
    check(physical==17==sum(misses.values())+len(chosen) and chosen,"TEN population")
    report=dict(source=SOURCE,baseline=len(parent),build=98858,map_sha256=binding["map_sha256"],
                controls=EVIDENCE,physical=physical,ability_links=[115,668],mode=256,
                exact_mode_matches=matches,accepted=accepted,excluded=misses,
                cast_execution_verified=False,playback_verified=False,
                synchronization_verified=False,**emit(sorted(chosen),a.output))
    (a.output/"receipt.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    return report


if __name__=="__main__":
    cli=ArgumentParser()
    for name in ("source","gate","wells","curve","catalogs","observations","intervals",
                 "nova","nova_map","controls","parent","output"):
        cli.add_argument(name,type=Path)
    print(json.dumps(project(cli.parse_args()),sort_keys=True))
