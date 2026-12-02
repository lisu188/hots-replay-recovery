"""Count physical TEN inputs to allied wells and distinguish attempted use from regeneration."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from command_authored_xy import get_target
from command_snapshot_owners import OWNER_FIELDS, OwnerHistory
from initial_talent_tracker import history
from literal_inputs_98785 import check, digest, pinned
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames
from repair_unit_tags import components
from unit_issues_98785 import GATE_MAP, building_geometry, lifetime_ends


def run(source,gate,mechanics,ability,effects,behaviors,validators):
    p=load_protocol(41810)
    pinned(source,635140,SOURCE)
    check(digest(gate.read_bytes())==GATE_MAP,"Unknown historical layout")
    with closing(MPQArchive(source)) as arc:
        game=read_member(arc,"replay.game.events")
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    sides={i:s["m_teamId"] for i,s in enumerate(slots,1) if s["m_control"]==2 and not s["m_observe"]}|{11:0,12:1}
    setup,heroes,_=history(tr)
    states=timeline(tr);owners=OwnerHistory(tr)
    wells=building_geometry(source,41810,p,gate,mechanics,tr,{"TownMoonwell","TownMoonwellL2","TownMoonwellL3"})
    ends=lifetime_ends(tr,wells)
    held=defaultdict(set); grouped=Counter(); gaps=Counter();ticks=defaultdict(list)
    kinds=Counter(); sources=Counter();other=Counter();seen=set()
    last_issue={}; update_predecessors=Counter(); update_gaps=Counter(); updates=defaultdict(list); friendly_issues=[]
    for i,(r,prev,physical) in enumerate(iter_frames(p,game)):
        u=r["_userid"]["m_userId"]; tick=r["_gameloop"]; eid=r["_eventid"]
        if eid==27:
            shape,=r["m_data"]
            last_issue[u]=(i,tick,"implicit" if r["m_abil"] is None else "explicit_"+str(r["m_abil"]["m_abilLink"]),shape)
        if eid==28:
            if r["m_controlGroupId"]!=10:continue
            d=r["m_delta"];held[u]=set(remove_items(sorted(held[u]),d["m_removeMask"]))|set(d["m_addUnitTags"])
        q=get_target(r)
        if not q:continue
        key=components(q["m_tag"],18)
        if key not in wells or u not in setup:continue
        unit,xyz,owner=wells[key]
        side=sides[setup[u][1]]
        relation="ally" if side==sides.get(owner[0]) else "enemy"
        if not 0<tick<ends.get(key,tr[-1]["_gameloop"]+1):
            other[(relation,"outside_lifetime")]+=1;continue
        actual,why=owners.lookup(q["m_tag"],tick,18)
        if actual!=owner or why not in ("alive","revived") or actual!=tuple(q[k] for k in OWNER_FIELDS):
            other[(relation,"owner_fields")]+=1;continue
        if tuple(q["m_snapshotPoint"][k] for k in "xyz")!=xyz:
            other[(relation,"placement_or_terrain")]+=1;continue
        check(encode_physical(p,r,prev)==physical,"Physical well target row differs")
        tag="update" if eid!=27 else "implicit" if r["m_abil"] is None else "explicit_"+str(r["m_abil"]["m_abilLink"])
        grouped[(relation,tag,r.get("m_cmdFlags"),q["m_targetUnitFlags"],q["m_timer"])]+=1
        if relation=="ally" and eid==105:
            updates[u].append(tick)
            prior=last_issue.get(u)
            update_predecessors[(prior[2],prior[3]) if prior else ("missing",None)]+=1
        if eid!=27 or relation!="ally":continue
        actor=next(iter(held[u]),0)
        current=at(states.get(components(actor,18),()),tick)
        active=bool(len(held[u])==1 and current and current[0]<tick and current[2:]==(setup[u][1],True))
        name=current[1] if active else "unresolved_actor"
        sources[name]+=1;kinds[unit]+=1
        friendly_issues.append(dict(ordinal=i,loop=tick,issuer=name,target=unit,generation=list(key),command_sequence=r.get("m_sequence"),
                                    frame_sha256=digest(physical)))
        if tag=="implicit":ticks[u].append(tick);seen.add(key)
    for lst in ticks.values():
        for a,b in zip(lst,lst[1:]):gaps[b-a]+=1
    for lst in updates.values():
        for a,b in zip(lst,lst[1:]):update_gaps[b-a]+=1
    stats=Counter(r["m_eventName"].decode() for r in tr if r["_eventid"]==10)
    score={}
    for r in tr:
        if r["_eventid"]==11:
            for inst in r["m_instanceList"]:
                name=inst["m_name"].decode()
                if any(k in name.lower() for k in ("heal","fount","well","regen")):
                    score[name]=sorted({sub["m_time"] for row in inst["m_values"] for sub in row})
    raw={}
    for path in (ability,effects,behaviors,validators):
        body=path.read_bytes()
        raw[path.name]=(digest(body),ET.fromstring(body))
    a=raw[ability.name][1]; e=raw[effects.name][1]; b=raw[behaviors.name][1];v=raw[validators.name][1]
    routes={k:[a.find(f"*[@id='{k}']/Effect").get("value"),[n.get("value") for n in a.findall(f"*[@id='{k}']/SmartValidatorArray")]]
            for k in ("FountainDrink","FountainDrinkOnCooldown")}
    split=[n.get("value") for n in e.findall("*[@id='MoonwellDrinkStartingSet']/EffectArray")]
    gate_validators=[n.get("value") for n in v.findall("*[@id='MoonwellValidators']/CombineArray")]
    costs={}
    for name in ("HealingFountainCooldown","HealingFountainRestoreL2","HealingFountainRestoreMana"):
        row=b.find(f"*[@id='{name}']")
        config={k:row.find(k).get("value") for k in ("Duration","Period","PeriodicEffect") if row.find(k) is not None}
        if "PeriodicEffect" in config:
            child=e.find(f"*[@id='{config['PeriodicEffect']}']")
            config["xml_vital_fraction_per_tick"]=child.find("RechargeVitalFraction").get("value")
        costs[name]=config
    return dict(source_sha256=SOURCE,layout_sha256=GATE_MAP,authored_well_count=len(wells),friendly_issues=friendly_issues,
                source_physical_qualifying_signatures=[dict(relation=k[0],source=k[1],command_flags=k[2],target_flags=k[3],timer=k[4],count=n) for k,n in sorted(grouped.items())],
                other_well_targets={str(k):n for k,n in sorted(other.items())},ally_issue_actor_unit=dict(sources),
                ally_issue_well_types=dict(kinds),distinct_friendly_implicit_targets=len(seen),users_with_friendly_implicit_issues=len(ticks),
                friendly_update_nearest_preceding_same_user_issue={str(k):n for k,n in sorted(update_predecessors.items())},
                friendly_update_same_user_gaps=dict(users=len(updates),total=sum(update_gaps.values()),minimum_loops=min(update_gaps,default=None),
                    below_100_seconds=sum(n for g,n in update_gaps.items() if g<1600),from_100_to_before_120_seconds=sum(n for g,n in update_gaps.items() if 1600<=g<1920),
                    at_least_120_seconds=sum(n for g,n in update_gaps.items() if g>=1920)),
                consecutive_friendly_implicit_issue_gaps=dict(count=sum(gaps.values()),minimum_loops=min(gaps,default=None),
                    below_100_seconds=sum(n for g,n in gaps.items() if g<1600),from_100_to_before_120_seconds=sum(n for g,n in gaps.items() if 1600<=g<1920),
                    at_least_120_seconds=sum(n for g,n in gaps.items() if g>=1920),loops_in_discriminating_interval={g:n for g,n in gaps.items() if 1600<=g<1920}),
                stat_names_matching_heal_well_fountain_regen={k:n for k,n in stats.items() if any(q in k.lower() for q in ("heal","well","fount","regen"))},
                score_matching_names_and_sample_times=score,stock_xml_sha256={k:v[0] for k,v in raw.items()},
                smart_routes=routes,drink_effects=split,drink_validators=gate_validators,native_behaviors=costs)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","gate","mechanics","ability","effects","behaviors","validators"):cli.add_argument(name,type=Path)
    print(json.dumps(run(**vars(cli.parse_args())),indent=2))
