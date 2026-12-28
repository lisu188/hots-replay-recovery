"""Project supported Light of Elune hero targets from the historical TEN match."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from common_attack_orders_98858 import resolve
from fractional_slam_98858 import report_file
from hero_snapshot_orders_98858 import (
    living, mapped, references, selected_orders, unchanged_position)
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE,SOURCE_GAME_SHA256,check,digest,pinned
from match_selections import timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import FAMILY,history
from repair_r8_command_sequences import encode_physical
from slam_inputs_98858 import emit
from tyrande_mark_98858 import fresh_keys
from tyrande_mark_controls_98858 import ACTOR
from tyrande_heal_controls_98858 import NEW, summarize, translate
from unit_issues_98785 import identity
from unit_updates_98858 import geometry


BASE=(283913,"4dcb42e582a0e92e75afbb92acbcfa71eb55b9178624ec5aba17556365093406")
INDEX=(447920,"59facde84d941f3e9e63291447cd9d7dc5064455fc54aea4787725518888ddec")
EVIDENCE="4d303117be24347269cf9ef5fc0b8ef8e09b108d97be6ceaf41365e8fb8b4de0"


def confirm(report):
    check(report["inputs"]["roots"][-1]==ROOT and report["links"]==[351,674],"Wrong client or links")
    cases=report["cases"]
    stats=summarize(cases)
    check(stats["comparisons"]==report["comparisons"],"Altered totals")
    check(cases[SOURCE]["physical"]=={"TargetUnit/256":24,"None/524544":7},"Historical commands")
    allied=sum(cases[k]["selected"].get("allied_hero/256",0) for k in NEW)
    direct=sum(cases[k]["selected"].get("explicit_self/256",0) for k in NEW)
    check(allied and direct,"Missing current selected hero or self witness")
    check(any(r["current"]==0 and r["original"]==7 and r["form"]=="None"
              for r in stats["comparisons"]),"Revisit the empty commands")
    return allied,direct


def ordinary(row):
    return (row.get("m_abil")==dict(m_abilLink=351,m_abilCmdIndex=0,m_abilCmdData=None)
            and row["m_cmdFlags"]==256 and set(row["m_data"])=={"TargetUnit"}
            and all(row.get(f) is None for f in ("m_unitGroup","m_vector","m_otherUnit")))


def project(a):
    pinned(a.source,635140,SOURCE)
    evidence=report_file(a.controls,EVIDENCE)
    matches,direct=confirm(evidence)
    parent=read_parent(a.parent,BASE,INDEX,target_protocol())
    occupied={(r["_userid"]["m_userId"],r["m_sequence"]) for r in parent.values() if r["_eventid"] in FAMILY}
    binding,geo=geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
    owners,peers,_,_,_,_,_,heroes,_,_=geo
    native,good,bad=references(a.observations,binding)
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
            if not r["m_abil"] or r["m_abil"]["m_abilLink"]!=351:
                continue
            prev,frame=frames[i]
            check(encode_physical(old,r,prev)==frame,"Source command")
            if r["m_data"]=={"None":None}:
                check(r["m_cmdFlags"]==0x80100,"Different empty form")
                misses["without_current_empty_mode"]+=1
                continue
            if not ordinary(r) or i in parent or i not in fresh or (u,r["m_sequence"]) in occupied:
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
            obj=identity(tick,src["m_tag"],states,owners,18)
            if not obj or tag not in heroes or not living(tag,obj[2][0],tick,states,heroes,conflicts):
                misses["target_lifetime"]+=1
                continue
            name,pair=obj[1:]
            if teams[users[u]]!=teams[pair[0]] or tag==actor:
                misses["different_side_or_self"]+=1
                continue
            if not unchanged_position(peers[tag,tick],src):
                misses["position_conflict"]+=1
                continue
            snap=resolve(r,obj,geo,native,good,bad)
            if snap is None:
                misses["type_or_height"]+=1
                continue
            flags=translate("TargetUnit",r["m_cmdFlags"])
            check(flags==256 and src["m_snapshotPoint"]==snap["m_snapshotPoint"],"Moved snapshot")
            translated=dict(r,m_abil=dict(r["m_abil"],m_abilLink=674),m_cmdFlags=flags,
                            m_vector=None,m_data={"TargetUnit":snap})
            chosen.append((i,translated))
            accepted[name]+=1
    check(31==sum(misses.values())+len(chosen) and chosen,"TEN population")
    report=dict(source=SOURCE,baseline=len(parent),build=98858,map_sha256=binding["map_sha256"],
                controls=EVIDENCE,physical=31,ability_links=[351,674],mode=256,
                exact_mode_allied=matches,exact_mode_explicit_self=direct,accepted=accepted,excluded=misses,
                cast_execution_verified=False,playback_verified=False,
                synchronization_verified=False,**emit(sorted(chosen),a.output))
    (a.output/"receipt.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    return report


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","curve","catalogs","observations","intervals","controls","parent","output"):
        cli.add_argument(name,type=Path)
    print(json.dumps(project(cli.parse_args()),sort_keys=True))
