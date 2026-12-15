"""Measure adjacent order/update positions in independent historical command frames."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from audit_hero_snapshot_orders_98858 import ordinary_unit_issue
from command_descriptor_history_98858 import cases
from literal_inputs_98785 import check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from point_sessions_98785 import strip
from repair_r8_command_sequences import encode_physical
from symbolic_command_starts import members


def changed_position(first,second):
    a,b = first["m_snapshotPoint"],second["m_snapshotPoint"]
    return (any(a[c]!=b[c] for c in "xy")
            and first==dict(second,m_snapshotPoint=a))


def measure(case):
    path,group,build,replay,member,schema = case
    p,raw,_ = members(path,replay,build)
    check(schema is None and digest(raw)==member,"Unexpected command member")
    births = {}
    with closing(MPQArchive(path)) as arc:
        for e in p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")):
            if e["_eventid"] in (1,6):
                tag = (e["m_unitTagIndex"]<<18)|e["m_unitTagRecycle"]
                births[tag] = (e["_gameloop"],e["m_unitTypeName"].decode("ascii"))
    slots = defaultdict(list)
    offset = prior = 0
    for i,e in enumerate(p.decode_replay_game_events(raw)):
        n,left = divmod(e["_bits"],8)
        check(n>0 and left==0,"Unaligned event")
        k,t = e["_eventid"],e["_gameloop"]
        unit = (e["m_data"].get("TargetUnit") if k==27 else
                e["m_target"] if k==105 else None)
        if unit and unit["m_tag"]:
            slots[t,unit["m_tag"]].append((i,e,unit,prior,offset,n))
        offset += n
        prior = t
    check(offset==len(raw),"Incomplete command stream")
    counts,names = Counter(),Counter()
    for (t,tag),events in slots.items():
        if len(events)!=2:
            continue
        (i,a,x,ta,pa,na),(j,b,y,tb,pb,nb) = events
        if not (ordinary_unit_issue(a) and b["_eventid"]==105 and b["m_sequence"] is None
                and a["_userid"]==b["_userid"] and j==i+1):
            continue
        for e,prev,pos,n in ((a,ta,pa,na),(b,tb,pb,nb)):
            check(encode_physical(p,strip(e),prev)==raw[pos:pos+n],"Frame did not reproduce")
        counts["two_frames"] += 1
        if x==y:
            counts["equal"] += 1
        elif changed_position(x,y):
            counts["xy_change_only"] += 1
            if (tag in births and births[tag][0]<t and births[tag][1].startswith("Hero")
                    and x["m_targetUnitFlags"]==111 and x["m_timer"]==0):
                name = births[tag][1]
                names[name] += 1
                counts["hero_birth_xy"] += 1
                for d,prefix in ((-1,"before"),(1,"after")):
                    for _,_,other,*_ in slots.get((t+d,tag),()):
                        counts[prefix] += 1
                        if other==x:
                            counts[prefix+"_same_as_order"] += 1
                        if other==y:
                            counts[prefix+"_same_as_update"] += 1
        else:
            counts["different_fields_or_z_only"] += 1
    return group,counts,names


def study(ten,controls,public,workers):
    sample = [case for case in cases(ten,controls,public) if case[2] in (41810,42178)]
    check(len(sample)==30,"Historical recordings")
    totals,names,represented = (defaultdict(Counter) for _ in range(3))
    with ProcessPoolExecutor(workers) as pool:
        for group,c,counts in pool.map(measure,sample):
            totals[group].update(c)
            totals[group]["recordings"] += 1
            names[group].update(counts)
            represented[group].update(counts.keys())
    # Restrict the type breakdown to historical names observed in TEN.
    targets = {name:{g:[n[name],represented[g][name]] for g,n in names.items()}
               for name in names["TEN"]}
    return dict(counts=totals,ten_birth_type_pairs_and_recordings=targets,
                update_sequences_assigned=0,world_position_verified=False,
                target_emission_verified=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("ten","controls","public"):
        cli.add_argument(key,type=Path)
    cli.add_argument("--workers",type=int,choices=(1,2,3,4),default=2)
    print(json.dumps(study(**vars(cli.parse_args())),indent=2,sort_keys=True))
