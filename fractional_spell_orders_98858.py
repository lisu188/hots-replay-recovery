"""Preserve original targeted spell attempts whose XYZ passes two-stage interpolation."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
import brightwing_support_98858 as brightwing
from fractional_slam_98858 import report_file
import greymane_unit_orders_98858 as greymane
import kael_bomb_targets_98858 as kael
from literal_inputs_98785 import SOURCE, check
from opening_birth_wire import target_protocol
from repair_command_flags import delete_zero_bit
from slam_height_controls_98858 import heights
from slam_inputs_98858 import emit
from target_clicks_98858 import CONTROL_RECEIPT
from unit_updates_98858 import geometry, at, OWNER_FIELDS, pack

BASE = (253962, "7f26fb24109d837ec7f0056e9315a8086d01b37f004884095f531c2d588b0d8a")
LEDGER = (413993, "c605ccf27b8e7d02d48f19e4e6056ba0c0a7a9795bf1bf38eeb2610a08f8f32c")
ROLES = {572:"LivingBomb",551:"Darkflight",555:"GoForTheThroat",
         125:"PhaseShift",126:"PixieDust",410:"Polymorph"}


def original(source):
    # Reuse the physical caster, selection, ability, life and team tests, before
    # their original terrain exclusion. Retain only unit-target spell attempts.
    for i,r,tag,name,pair,src,dst in kael.physical(source,True)[2]:
        if dst is not None and src != dst:
            yield i,r,tag,name,pair
    for i,r,(tag,name,pair) in greymane.physical(source)[-1]:
        yield i,r,tag,name,pair
    for i,role,r,obj,relation in brightwing.analyze(source)[2]:
        if obj is not None and relation == ("enemy" if role == "W" else "ally"):
            yield i,r,*obj


def existing(rows,parent):
    modes, types = defaultdict(set), defaultdict(set)
    for i,r,tag,name,pair in rows:
        if i not in parent:
            continue
        prior = parent[i]
        link = r["m_abil"]["m_abilLink"]
        src = r["m_data"]["TargetUnit"]
        target = prior["m_data"]["TargetUnit"]
        check(prior["_eventid"]==27 and prior["_gameloop"]==r["_gameloop"] and
              prior["_userid"]==r["_userid"] and prior["m_sequence"]==r["m_sequence"]
              and prior["m_vector"] is None and target==dict(src,m_tag=pack(*tag,22),
                  m_snapshotUnitLink=target["m_snapshotUnitLink"]), "Unexpected previous order")
        modes[link,r["m_cmdFlags"]].add((prior["m_abil"]["m_abilLink"],prior["m_cmdFlags"]))
        types[name,src["m_snapshotUnitLink"]].add(target["m_snapshotUnitLink"])
    check(all(len(x)==1 for x in (*modes.values(),*types.values())), "Ambiguous parent mapping")
    return modes, types


def generate(a):
    parent = read_parent(a.parent,BASE,LEDGER,target_protocol())
    check(len(parent)==25044,"Different baseline")
    good, bad = Counter(), Counter()
    controls = report_file(a.clicks,CONTROL_RECEIPT)["controls"]
    extra = report_file(a.extra,brightwing.EXTRA)["control"]
    for entry in [*controls,extra]:
        good.update(entry["exact_ordinary_lives"])
        bad.update(entry["different_ordinary_lives"])
    binding,geo = geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
    owners,peers,labels,reverse,selected,_,_,lives,cut,plane = geo
    rows = sorted(original(a.source))
    check(len({i for i,*_ in rows})==len(rows),"Duplicate physical order")
    modes,types = existing(rows,parent)
    attempts,targets,excluded = Counter(),Counter(),Counter()
    added = []
    single = independent_peers = 0
    for i,r,tag,name,pair in rows:
        if i in parent or tag not in lives:
            continue
        tick,user = r["_gameloop"],r["_userid"]["m_userId"]
        src = r["m_data"]["TargetUnit"]
        xyz = tuple(src["m_snapshotPoint"][k] for k in "xyz")
        x,y,z = xyz
        if not (0 <= x < (plane.width-1)*4096 and 0 <= y < (plane.height-1)*4096):
            continue
        xy,base,_,rem = heights(plane,x,y)
        if not rem or xy!=z:
            continue
        hero,own,predicted,physical = lives[tag]
        lifetime = at(predicted,tick)
        if (hero!=name or own!=pair or tick>=cut or not lifetime or lifetime[0]>=tick
                or not lifetime[1] or lifetime!=at(physical,tick) or not good[name] or bad[name]):
            excluded["target_life"]+=1
            continue
        other = {q for uid,points in peers[tag,tick].items() if uid!=user for q in points}
        if other and other!={xyz}:
            excluded["other_user_disagrees"]+=1
            continue
        ability = r["m_abil"]["m_abilLink"]
        if (ability,r["m_cmdFlags"]) not in modes:
            excluded["unwitnessed_mode"]+=1
            continue
        old_id = src["m_snapshotUnitLink"]
        check(labels[name]==selected[name]=={old_id} and reverse[old_id]=={name},
              "Ambiguous source unit type")
        current,status = owners.lookup(src["m_tag"],tick,18)
        check(current==pair and status in ("alive","revived") and
              src==dict(m_targetUnitFlags=111,m_timer=0,m_tag=pack(*tag,18),m_snapshotUnitLink=old_id,
                        **dict(zip(OWNER_FIELDS,pair)),m_snapshotPoint=dict(zip("xyz",xyz))),
              "Unverified source identity or ownership")
        (new_link,flags), = modes[ability,r["m_cmdFlags"]]
        new_id, = types[name,old_id]
        check({delete_zero_bit(r["m_cmdFlags"],b) for b in range(9,15)}=={flags}
              and type(r["m_sequence"]) is int and 1<=r["m_sequence"]<=2**32,"Flag or sequence mismatch")
        snap = dict(src,m_tag=pack(*tag,22),m_snapshotUnitLink=new_id)
        event = dict(r,m_abil=dict(r["m_abil"],m_abilLink=new_link),m_cmdFlags=flags,
                     m_vector=None,m_data={"TargetUnit":snap})
        added.append((i,event))
        attempts[ROLES[ability]]+=1
        targets[name]+=1
        single += int(base!=z)
        independent_peers += int(bool(other))
    check(len(added)==43 and single==13 and excluded=={"target_life":1,"other_user_disagrees":3,
          "unwitnessed_mode":1},"Fractional coverage changed")
    result = dict(source=SOURCE,baseline=len(parent),map_sha256=binding["map_sha256"],
                  abilities=attempts,targets=targets,withheld_fractional=excluded,
                  different_single_truncation=single,peer_confirmed=independent_peers,
                  simulated_positions_verified=False,synchronization_verified=False,playback_verified=False,
                  **emit(added,a.output))
    (a.output/"receipt.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(result))


if __name__=="__main__":
    parser = ArgumentParser()
    for arg in ("source","gate","wells","curve","catalogs","clicks","extra","parent","output"):
        parser.add_argument(arg,type=Path)
    generate(parser.parse_args())
