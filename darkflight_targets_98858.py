"""Recheck explicit Greymane hero commands absent from the 26,099-row stream."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json

from anchored_closes_98858 import read_parent
from common_attack_orders_98858 import resolve
from fractional_slam_98858 import report_file
from fractional_spell_orders_98858 import existing
from greymane_orders_98858 import catalog
from greymane_unit_orders_98858 import CONTROLS, LABELS, SONYA, TARGET, TYRANDE, physical
from hero_snapshot_orders_98858 import (BRIGHTWING, living, mapped, references, selected_orders,
                                       unchanged_position, wing_link)
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from match_selections import timeline
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import history
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical
from slam_height_controls_98858 import heights
from slam_inputs_98858 import emit
from unit_issues_98785 import identity
from unit_updates_98858 import geometry
from well_resources_98785 import WELLS

BASE = (271064, "8bb05b9e0426b23b638694ffa0f9ddc84e5722213c00b75c5393042086828d88")
INDEX = (431912, "57af1e6dae63d43ea432efde1a3ecfa24c911ec731235ce9308229c508204ffd")
SPELLS = "33035be91b7564c273cfd9f3cfcc7cf8cc74463b5d28e48706f31d55a57a5549"
GREYMANE = "HeroGreymane"


def control(path):
    _,_,_,_,_,modes,early,_,_ = physical(path)
    return digest(path.read_bytes()), dict(forms={f"{role}/{flags}":n for (role,flags),n in modes.items()},
                                          preheroic=dict(early))


def ability_mode(r, modes, controls):
    ability = r["m_abil"]["m_abilLink"]
    flags = r["m_cmdFlags"]
    check(ability in TARGET and flags in (256,2097408), "Unrecognized command")
    values = {delete_zero_bit(flags,b) for b in range(9,15)}
    check(len(values) == 1, "Ambiguous flags")
    flags_new, = values
    expected = TARGET[ability],flags_new
    if modes.get((ability,flags)) != {expected}:
        return None
    if not any(c["forms"].get(f"{LABELS[ability]}/{flags_new}") for c in controls.values()):
        return None
    return expected


def translated(r, snapshot):
    source = r["m_data"]["TargetUnit"]
    tag, recycle = divmod(source["m_tag"],1<<18)
    check(r["_eventid"] == 27 and r["m_cmdFlags"] == 256
          and r["m_abil"] == dict(m_abilLink=551,m_abilCmdIndex=0,m_abilCmdData=None)
          and r["m_otherUnit"] is None and r["m_unitGroup"] is None
          and type(r["m_sequence"]) is int and r["m_sequence"] > 0
          and 0 < tag < 1024 and recycle > 0 and source["m_snapshotUnitLink"] == 64
          and (source["m_targetUnitFlags"],source["m_timer"]) == (111,0), "Darkflight shape")
    check(snapshot == dict(source,m_tag=(tag<<22)|recycle,m_snapshotUnitLink=470), "Target mismatch")
    return dict(r,m_abil=dict(r["m_abil"],m_abilLink=354),m_vector=None,m_data={"TargetUnit":snapshot})


def project(a):
    pinned(a.source,635140,SOURCE)
    catalog(a.historical,a.stock,a.wells)
    receipt = report_file(a.observations/"greymane-unit-orders-98858.json",SPELLS)
    check((receipt["build"],receipt["map_sha256"]) == (98858,WELLS), "Spell receipt")
    parent = read_parent(a.parent,BASE,INDEX,target_protocol())
    check(len(parent) == 26099, "Parent count")
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        pending = [pool.submit(control,f) for f in a.references]
        binding,geo = geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
        p,tr,_,_,_,_,early,_,rows = physical(a.source)
        controls = dict(job.result() for job in pending)
    check(set(controls) == set(CONTROLS)-{SONYA,TYRANDE} and len(a.references) == 3, "Control set")
    check(early["Darkflight"] > 0 and all(data == receipt["native"][key]
          and data["preheroic"]["Darkflight"] > 0 for key,data in controls.items()), "Ability witnesses")
    modes,_ = existing([(i,r,*obj) for i,r,obj in rows],parent)
    native,good,bad = references(a.observations,binding)
    native |= wing_link(a.observations,a.altitude or a.observations/"brightwing-altitude-98858.json",parent)
    owners,peers,_,_,_,_,_,heroes,_,plane = geo
    states = timeline(tr)
    _,raw,users,_,conflicts = windows(a.source,a.intervals)
    check(digest(raw) == SOURCE_GAME_SHA256, "Source game member")
    histories,frames = history(p,raw)
    todo = {i:(r,obj) for i,r,obj in rows if i not in parent and obj[1].startswith("Hero")}
    check(len(todo) == 24, "Source hero candidates")
    taken = {(r["_userid"]["m_userId"],r["m_sequence"]) for r in parent.values()
             if r["_eventid"] in (27,103,104,105)}
    held, accepted = Counter(), []
    for uid,items in histories.items():
        uses = Counter(r["m_sequence"] for _,r in items if r["_eventid"] in (27,103,104,105))
        for i,r,actor,anchor in selected_orders(items):
            if i not in todo:
                continue
            old,obj = todo[i]
            tag,name,pair = obj
            t,seq = r["_gameloop"],r["m_sequence"]
            prev,frame = frames[i]
            check(old == r and encode_physical(p,r,prev) == frame, "Physical source order")
            mode = ability_mode(r,modes,controls)
            if mode is None:
                held["unsupported_mode"] += 1
                continue
            if uses[seq] != 1 or (uid,seq) in taken:
                held["sequence_conflict"] += 1
                continue
            if (actor not in heroes or heroes[actor][0] != GREYMANE or anchor not in parent
                    or not mapped(actor,parent[anchor],uid)
                    or identity(t,(actor[0]<<18)|actor[1],states,owners,18) != (actor,*heroes[actor][:2])
                    or not living(actor,users[uid],t,states,heroes,conflicts)):
                held["issuer"] += 1
                continue
            if not living(tag,pair[0],t,states,heroes,conflicts) or not any(n == name for n,_ in native):
                held["target_type_or_life"] += 1
                continue
            src = r["m_data"]["TargetUnit"]
            if not unchanged_position(peers[tag,t],src):
                held["position_conflict"] += 1
                continue
            flight = name == BRIGHTWING
            x,y,z = [src["m_snapshotPoint"][c] for c in "xyz"]
            if heights(plane,x,y)[0]+(4096 if flight else 0) != z:
                held["height"] += 1
                continue
            snapshot = resolve(r,obj,geo,native,good,bad,brightwing=flight)
            check(snapshot and flight and mode == (354,256), "Unexpected qualified case")
            accepted.append((i,translated(r,snapshot)))
    check(len(accepted) == 4 and len(accepted)+held.total() == len(todo), "Attempt coverage")
    result = dict(source=SOURCE, source_game_sha256=SOURCE_GAME_SHA256, baseline=len(parent),
                  map_sha256=WELLS, build=98858, root=ROOT, controls=controls,
                  remaining_hero_candidates=len(todo), excluded=held,
                  ability_links=[551,354], unit_links=[64,470], flags=256, z_offset=4096,
                  execution_verified=False, synchronization_verified=False, playback_verified=False,
                  world_positions_recomputed=False, **emit(sorted(accepted),a.output))
    (a.output/"receipt.json").write_bytes((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","curve","catalogs","intervals","observations",
                 "historical","stock","parent","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("references",nargs=3,type=Path)
    cli.add_argument("--altitude",type=Path)
    cli.add_argument("--workers",type=int,default=2)
    print(project(cli.parse_args())["game_sha256"])
