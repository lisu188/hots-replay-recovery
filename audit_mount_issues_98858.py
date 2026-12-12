"""Audit shared instant-command support without using generator classifications or caches."""
import argparse
from collections import defaultdict, Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from literal_inputs_98785 import SOURCE, check, digest, native_row
from mount_issues_98858 import CASES, BASE, LEDGER
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events, iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol


def measure(path):
    key = digest(path.read_bytes())
    build = CASES[key]
    p = target_protocol() if build == 98858 else load_protocol(build)
    users = defaultdict(set)
    counts, words, pairs = Counter(), Counter(), Counter()
    previous = {}
    ten = []
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc,"replay.game.events")
    bits = 0
    for i, row in enumerate(p.decode_replay_game_events(raw)):
        bits += row.pop("_bits")
        if row["_eventid"] != 27 or not row["m_abil"]:
            continue
        u = row["_userid"]["m_userId"]
        cmd = row["m_abil"]
        link = cmd["m_abilLink"]
        last = previous.get(u)
        previous[u] = link
        if key == SOURCE:
            ten.append((i,row))
        if cmd["m_abilCmdIndex"] or cmd["m_abilCmdData"] is not None or row["m_data"] != {"None":None}:
            continue
        users[link].add(u)
        counts[link] += 1
        words[link,row["m_cmdFlags"]] += 1
        if last == link+1:
            pairs[last] += 1
    check(bits == len(raw)*8,"Partial game member")
    return build, {a for a,s in users.items() if len(s)>=5}, counts, words, pairs, ten


def verify(results, parent, out):
    evidence = []
    for cohort in ((41810,42178),(65006,66488,68509),(98858,)):
        group = [r for r in results if r[0] in cohort]
        common = set.intersection(*(r[1] for r in group))
        high, low = sorted(common, key=lambda a:sum(r[2][a] for r in group), reverse=True)
        check(all(r[2][high] > r[2][low] for r in group), "Inverted frequency")
        pair_count = sum(r[4][high] for r in group)
        check(pair_count > 0 and not any(r[4][low] for r in group), "Ambiguous preceding link")
        evidence.append((high,low,pair_count))
    check([x[:2] for x in evidence] == [(348,391),(113,119),(111,115)], "Unknown shared family")
    controls = sum((r[3] for r in results if r[0] == 98858),Counter())
    original, = [r[5] for r in results if r[5]]
    target = target_protocol()
    old = read_parent(parent,BASE,LEDGER,target)
    predicted, ledger = [], []
    expected = {347:(110,524544),348:(111,256),391:(115,256)}
    previous = 0
    for i,row in original:
        source_link = row["m_abil"]["m_abilLink"]
        if source_link not in expected:
            continue
        link, flags = expected[source_link]
        check(i not in old and controls[link, flags] > 0 and row["m_cmdFlags"] == 1048832,
              "Overlap or unobserved command shape")
        row["m_abil"]["m_abilLink"] = link
        row["m_cmdFlags"] = flags
        row["m_vector"] = None
        predicted.append(native_row(row,previous,target))
        previous = row["_gameloop"]
        ledger.append([i,previous,27])
    wire, index = (out/"game-inputs.private.bin").read_bytes(), (out/"ordinals.private.json").read_bytes()
    check(len(predicted) == 197 and json.loads(index) == ledger and encode_game_events(predicted) == wire
          and [f.event for f in iter_game_events(wire)] == predicted, "Event mismatch")
    print(json.dumps(dict(shared_instant_pairs_and_predecessors=evidence,
                          controls={link:controls[link,flag] for link,flag in expected.values()},
                          inputs=len(predicted), wire_sha256=digest(wire), ledger_sha256=digest(index))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("parent",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("replays",nargs="+",type=Path)
    parser.add_argument("--workers",type=int,default=3)
    args = parser.parse_args()
    check(len(args.replays)==len(CASES) and {digest(r.read_bytes()) for r in args.replays}==set(CASES),
          "Wrong recording set")
    with ProcessPoolExecutor(args.workers) as pool:
        verify(list(pool.map(measure,args.replays)),args.parent,args.out)
