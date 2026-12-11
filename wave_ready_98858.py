"""Compare opening gate death order to observed generation-two blocker reuse."""
from argparse import ArgumentParser
from bisect import bisect_left
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
from itertools import combinations, groupby
import json
from pathlib import Path

from blocker_death_wire import BLOCKERS
from build_gate_order_map import SORTER
from camp_owner_wire import STOCK
from convert_historical_pings import placements
from literal_inputs_98785 import DRAGON, check
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import EXPECTED, ROOT
from opening_birth_wire import target_protocol
from predict_camp_captures import MAP, SOURCE
from protocol_loader import load_protocol
from well_resources_98785 import WELLS

MINIONS = {b"FootmanMinion",b"WizardMinion",b"RangedMinion"}


def longest_valley(events, unordered_ticks):
    """Max retained distinct ranks, first decreasing then increasing, with optional same-tick permutations."""
    groups = [list(g) for _,g in groupby(events, key=lambda e:e[1])] if unordered_ticks else [[e] for e in events]
    best = {(54,False):0}
    for group in groups:
        ranks = [e[2] for e in group]
        layers = [dict() for _ in range(1<<len(ranks))]
        layers[0] = best.copy()
        for mask,ends in enumerate(layers):
            for (prev,rising),n in ends.items():
                for j,rank in enumerate(ranks):
                    if mask & 1<<j or rising and rank<prev:
                        continue
                    target = layers[mask|1<<j]
                    state = rank,rising or rank>prev
                    target[state] = max(target.get(state,0),n+1)
        for layer in layers:
            for state,n in layer.items():
                best[state] = max(best.get(state,0),n)
    return max(best.values())


def pivot_bound(events, unordered_ticks):
    """Independently fix the lowest retained rank and maximize the two monotone sides."""
    def increasing(ranks):
        ends = []
        for r in ranks:
            i = bisect_left(ends,r)
            if i==len(ends):
                ends.append(r)
            else:
                ends[i]=r
        return len(ends)
    maximum=0
    for pos,pivot in enumerate(events):
        label = pivot[1] if unordered_ticks else pos
        left,middle,right=[],[],[]
        for i,row in enumerate(events):
            if row[2]<=pivot[2]:
                continue
            time = row[1] if unordered_ticks else i
            if time<label:
                left.append((time,-row[2]))
            elif time>label:
                right.append((time,row[2]))
            else:
                middle.append(row[2])
        before = [r for t,r in sorted(left)]
        after = [r for t,r in sorted(right)]
        for mask in range(1<<len(middle)):
            lead = sorted(-r for j,r in enumerate(middle) if mask & 1<<j)
            trail = sorted(r for j,r in enumerate(middle) if not mask & 1<<j)
            maximum=max(maximum,1+increasing(before+lead)+increasing(trail+after))
    return maximum


def test_sequence(events):
    ranks = [e[2] for e in events]
    check(len(ranks)==len(set(ranks)) and bool(ranks),"Repeated or empty blocker sequence")
    i = ranks.index(min(ranks))
    valley = ranks[:i]==sorted(ranks[:i],reverse=True) and ranks[i:]==sorted(ranks[i:])
    cross = [(a,b,c) for a,b,c in combinations(events,3) if a[1]<b[1]<c[1] and a[2]<b[2]>c[2]]
    witness = min(cross,key=lambda abc:(abc[2][1],abc[0][0],abc[1][0],abc[2][0]),default=None)
    known = longest_valley(events,False)
    shuffled = longest_valley(events,True)
    check((known,shuffled)==(pivot_bound(events,False),pivot_bound(events,True)),"Independent rank bounds disagree")
    check((known==len(events))==valley and (not witness or not valley),"Independent sequence checks disagree")
    return dict(observed=len(events),one_turn=valley,min_deletions_in_wire_order=len(events)-known,
                min_deletions_allowing_same_tick_permutation=len(events)-shuffled,
                first_distinct_loop_counterexample=witness)


def audit(path, digest, build, layout):
    check(sha256(path.read_bytes()).hexdigest()==digest,"Replay identity differs")
    p = load_protocol(41810) if build==41810 else target_protocol()
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        check(head["m_version"]["m_build"]==build and head["m_dataBuildNum"]==build,"Different build")
        if build==98858:
            check(head["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Wrong current content root")
        handles = p.decode_replay_details(read_member(arc,"replay.details"))["m_cacheHandles"]
        check(handles[-1][8:].hex()==(MAP if build==41810 else STOCK),"Wrong map handle")
        tracker = read_member(arc,"replay.tracker.events")
    initial,dead,ranks,first_use = set(),{},defaultdict(list),{}
    wave,hero_roster = [],[]
    for e in p.decode_replay_tracker_events(tracker):
        t,k = e["_gameloop"],e["_eventid"]
        if t>700:
            break
        i,g = e.get("m_unitTagIndex"),e.get("m_unitTagRecycle")
        unit = e.get("m_unitTypeName",b"")
        if k in (1,6) and t<150 and unit.startswith(b"Hero"):
            hero_roster.append(unit.decode())
        if k in (1,6) and t==0 and unit.decode() in BLOCKERS:
            obj = layout[i]
            check(g==1 and unit.decode()==obj.unit_type and (e["m_x"],e["m_y"])==(int(obj.x),int(obj.y)),
                  "Initial blocker does not match the map placement")
            initial.add(i)
        if k==2 and i in initial and g==1:
            check(i not in dead and t==610,"Different gate death")
            dead[i] = len(dead)
        if k in (1,6) and g and g>1 and i in dead:
            first_use.setdefault(i,(t,g,unit))
        if k==1 and unit in MINIONS:
            if not wave or t<=wave[0]+8:
                wave.append(t)
                if i in dead and g==2:
                    check(first_use[i]==(t,g,unit),"Different previous visible occupant")
                    obj = layout[i]
                    ranks[obj.unit_type].append((len(wave)-1,t,dead[i],obj.object_id))
    check(initial==dead.keys() and len(initial)==54 and len(wave)==42,"Incomplete opening")
    check([layout[i].unit_type for i in dead]==[BLOCKERS[0]]*30+[BLOCKERS[1]]*24,"Different removal groups")
    result = dict(sha256=digest,build=build,gate_loop=610,first_soldier_loop=wave[0],roster=sorted(hero_roster),
                  before_first_wave_recycled_blocker_slots=sum(t<wave[0] for t,g,u in first_use.values()),
                  per_type={k:test_sequence(ranks[k]) for k in BLOCKERS})
    fresh = Counter(t-610 for t,g,u in first_use.values() if t<=620)
    result["observed_first_reuses_through_gate_plus_10"] = dict(sorted(fresh.items()))
    return result,ranks,dead


def compare_latest(cases):
    per_pair = defaultdict(list)
    sets = []
    for result,ranks,_ in cases:
        sets.append({obj for rows in ranks.values() for _,_,_,obj in rows})
        for kind,events in ranks.items():
            for a,b in combinations(events,2):
                if a[1]<b[1]:
                    per_pair[tuple(sorted((a[3],b[3])))].append((result["sha256"],kind,a,b))
    conflicts = []
    pair_flips = set()
    for ids,observed in per_pair.items():
        for (h,kind,a,b),(j,_,c,d) in combinations(observed,2):
            if a[3] != d[3]:
                continue
            pair_flips.add(ids)
            if (a[2]<b[2]) == (d[2]<c[2]):
                conflicts.append((max(b[1],d[1]),ids,h,j,kind,a,b,c,d))
    tick,ids,h,j,kind,a,b,c,d = min(conflicts)
    return dict(reused_objects_intersection=len(set.intersection(*sets)),reused_objects_union=len(set.union(*sets)),
                same_type_object_pairs_with_reversed_cross_tick_reuse=len(pair_flips),
                earliest_same_death_direction_opposite_reuse=dict(ids=ids,kind=kind,first_complete_loop=tick,
                    cases=[dict(sha256=h,observations=[a,b]),dict(sha256=j,observations=[c,d])]))


def verify(stock,wells,prior_receipt,cases):
    raw = prior_receipt.read_bytes().replace(b"\r\n",b"\n")
    check(sha256(raw).hexdigest()=="06f774268fe56fdf269c5ae0c9dbd72a37990c1ba4a6a42f6a3ea6e994e55ada",
          "Different historical control manifest")
    prior = json.loads(raw)["cases"]
    expected = {(r["build"],r["sha256"]) for r in prior} | {(98858,s) for s in EXPECTED} | {(98785,DRAGON)}
    check(len(expected)==25 and {(b,h) for p,h,b in cases}==expected and len(cases)==len(expected),"Unexpected cohort")
    layouts = [placements(stock,STOCK),placements(wells,WELLS)]
    with closing(MPQArchive(wells)) as arc:
        script = "\n".join(read_member(arc,"MapScript.galaxy").decode().splitlines())
        check(SORTER.strip() in script,"Wells sorter differs")
    tables = [{u.object_id:(i,u.unit_type,u.x,u.y) for i,u in enumerate(layout) if u.unit_type in BLOCKERS}
              for layout in layouts]
    left,right = tables
    check(left.keys()==right.keys() and all(left[i][1]==right[i][1] for i in left),"Different blocker objects or classes")
    results = [audit(p,h,b,layouts[b==41810]) for p,h,b in sorted(cases,key=lambda case:(case[2],case[1]))]
    ten,_,dead = next(row for row in results if row[0]["sha256"]==SOURCE)
    check(list(dead)==sorted(dead,key=lambda i:(BLOCKERS.index(layouts[1][i].unit_type),layouts[1][i].y,layouts[1][i].x)),
          "TEN death order differs from the geometry of the candidate sorter")
    latest = [x for x in results if x[0]["build"]==98858]
    cohorts = {}
    for build in (41810,98348,98785,98858):
        runs = [r for r,_,_ in results if r["build"]==build]
        groups = [s for r in runs for s in r["per_type"].values()]
        cohorts[build] = dict(recordings=len(runs),distinct_opening_hero_sets=len({tuple(r["roster"]) for r in runs}),
                              one_turn_groups=sum(s["one_turn"] for s in groups),
                              all_groups=len(groups),observed_generation_two=sum(s["observed"] for s in groups))
    return dict(cohorts=cohorts,candidate_map_sha256=WELLS,stock_map_sha256=STOCK,
                shared_blocker_ids=len(left),same_object_coordinates=sum(left[i][2:]==right[i][2:] for i in left),
                same_initial_slots=sum(left[i][0]==right[i][0] for i in left),latest=compare_latest(latest),
                ten_min_reassignments_in_wire_order=sum(s["min_deletions_in_wire_order"] for s in ten["per_type"].values()),
                ten_min_reassignments_after_within_tick_reordering=sum(s["min_deletions_allowing_same_tick_permutation"] for s in ten["per_type"].values()),
                event_tuple=["wave ordinal","birth loop","blocker death rank","map object ID"],
                latest_target_first_slot_proved=False,cases=[{k:v for k,v in r.items() if k!="roster"} for r,_,_ in results])


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("stock",type=Path)
    cli.add_argument("wells",type=Path)
    cli.add_argument("prior_receipt",type=Path)
    cli.add_argument("--case",nargs=3,action="append",required=True)
    args=cli.parse_args()
    print(json.dumps(verify(args.stock,args.wells,args.prior_receipt,[(Path(p),h,int(b)) for p,h,b in args.case]),indent=2))
