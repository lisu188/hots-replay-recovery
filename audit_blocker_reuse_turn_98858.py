"""Audit the cross-family reuse bounds and test first-soldier hypotheses on the conditional prefix."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from itertools import groupby
import json
from pathlib import Path

from blocker_death_wire import BLOCKERS
from encoders import encode_tracker_events
from footman_domain_98785 import template, witness
from literal_inputs_98785 import SOURCE, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from repair_unit_tags import components, references
from tracker_98858 import PREFIX


def optimum(rows, reorder):
    """Process each possible visit order by subset, retaining the last rank of each type."""
    best = {(False,54,54):0}
    groups = [list(g) for _,g in groupby(rows, key=lambda x:x[0])] if reorder else [[r] for r in rows]
    for group in groups:
        layers = [{} for _ in range(1<<len(group))]
        layers[0] = best
        following = {}
        for used, states in enumerate(layers):
            for state, score in states.items():
                following[state] = max(score,following.get(state,0))
                rising, ordinary, diagonal = state
                for j, (_,kind,rank,weight) in enumerate(group):
                    if used & (1<<j):
                        continue
                    target = layers[used | (1<<j)]
                    prev = diagonal if kind else ordinary
                    if (rank>prev)==rising:
                        next_state = (rising,ordinary,rank) if kind else (rising,rank,diagonal)
                        target[next_state] = max(score+weight,target.get(next_state,0))
                    if not rising:
                        next_state = (True,-1,rank) if kind else (True,rank,-1)
                        target[next_state] = max(score+weight,target.get(next_state,0))
        best = following
    return max(best.values())


def audit(original, prefix, receipt):
    pinned(original,635140,SOURCE)
    encoded = pinned(prefix,19219,PREFIX)
    p = load_protocol(41810)
    q = target_protocol()
    with closing(MPQArchive(original)) as arc:
        tracker = list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        game = list(p.decode_replay_game_events(read_member(arc,"replay.game.events")))
    results = json.loads(receipt.read_bytes())
    check(results["source"]==SOURCE, "Unexpected source")
    projected = list(q.decode_replay_tracker_events(encoded))
    kinds = {row["m_unitTagIndex"]:BLOCKERS.index(row["m_unitTypeName"].decode()) for row in projected
             if row["_eventid"]==1 and row["m_unitTypeName"].decode() in BLOCKERS}
    dead = [row["m_unitTagIndex"] for row in projected if row["_eventid"]==2]
    check(len(dead)==54 and set(dead)==set(kinds) and len(projected)==349 and projected[-1]["_gameloop"]==690,
          "Unexpected opening state")
    source_dead = [r["m_unitTagIndex"] for r in tracker if r["_eventid"]==2 and r["_gameloop"]==610]
    check(dead==source_dead, "Death order disagrees with prefix")
    history = [(r["_gameloop"],r["m_unitTagIndex"]) for r in tracker
               if r["_eventid"] in (1,6) and r["m_unitTagRecycle"]==2 and r["m_unitTagIndex"] in kinds]
    check(len(history)==48 and history[0]==(691,102) and history[42][0]==699 and history[43][0]>699,
          "Different source blocker lifetimes")
    locust = tracker[364]
    check(locust["m_unitTypeName"]==b"AbathurLocustNormal" and locust["m_unitTagIndex"]==98
          and locust["m_unitTagRecycle"]==2 and locust["_gameloop"]==698, "Unexpected interleaved locust")
    soldiers = [r for r in history if r[0]<=699 and r[1]!=98]
    check(len(soldiers)==42, "Unexpected soldier count")
    mentions = Counter(components(word,18) for _,_,_,_,word in references(game) if word)
    mentions.update(components(row["m_unit"],18) for row in game
                    if row["_event"].endswith(".STriggerPingEvent") and row["m_unit"])
    verified = {}
    for kind, check_rows in (("wave",soldiers),("entire_match",history)):
        verified[kind] = {}
        for label in ("identities","game_references"):
            rows = [(t,kinds[i],dead.index(i),1 if label=="identities" else mentions[i,2]) for t,i in check_rows]
            n = sum(r[-1] for r in rows)
            bounds = dict(total=n,min_changed_in_wire_order=n-optimum(rows,False),
                          min_changed_with_tick_permutations=n-optimum(rows,True))
            check(bounds==results["source_bounds"][kind][label], "Independent optimum disagrees")
            verified[kind][label] = bounds
    tests = []
    first = template(original)
    for rank in [28,29,52,53]:
        index = dead[rank]
        check(sum(kinds[other]==kinds[index] for other in dead[rank+1:])<2,
              "Slot does not belong to final pair of its group")
        witness(set(kinds),index,182,2)
        frame = first.fill(index,2)
        trial = list(q.decode_replay_tracker_events(encoded + frame))
        row = trial[-1]
        check(len(trial)==350 and row["_gameloop"]==691 and row["m_unitTagIndex"]==index
              and row["m_unitTagRecycle"]==2 and encode_tracker_events(trial,q)==encoded+frame,
              "Inconsistent conditional trial")
        tests.append(dict(zero_based_removal_rank=rank,slot=index,generation=2,frame_sha256=digest(frame)))
    check(len({r["frame_sha256"] for r in tests})==4, "Expected four distinct alternatives")
    return dict(source=SOURCE,conditional_prefix=PREFIX,verified_bounds=verified,
                scenarios_if_first_visible_reuse_is_a_final_pair_member=tests,
                source_first_removal_rank=dead.index(102),target_first_tag=None,complete_records_added=0)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("original","prefix","receipt","output"):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    result = audit(args.original,args.prefix,args.receipt)
    with args.output.open("xb") as file:
        file.write((json.dumps(result,indent=2)+"\n").encode())
    print(json.dumps(result))
