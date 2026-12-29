"""Measure the joint ordering of both gate-blocker families through the whole match."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from itertools import groupby
import json
from pathlib import Path

from blocker_death_wire import BLOCKERS
from camp_owner_wire import STOCK
from encoders import encode_tracker_events
from literal_inputs_98785 import check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames
from unit_generation_evidence import game_tags
from verify_signed_tracker import frames
from wave_ready_98858 import MINIONS

COHORT = "c914d504e2e2339dd31cbcdd6e031e8a9243b673854090546e36eb5188fa05be"
KINDS = tuple(name.encode() for name in BLOCKERS)


def possible_cuts(rows):
    """The cut counts entries on the decreasing side. A crossing pair is unrestricted."""
    lo, hi = 0, len(rows)
    previous = {}
    for j, (kind, rank, *_) in enumerate(rows):
        if kind in previous:
            i, earlier = previous[kind]
            check(earlier != rank, "Repeated death rank")
            if earlier > rank:
                lo = max(lo, i + 1)
            else:
                hi = min(hi, j)
        previous[kind] = j, rank
    return list(range(lo, hi + 1))


def strict_cuts(rows):
    result = []
    for split in range(len(rows) + 1):
        for part, reverse in ((rows[:split], True), (rows[split:], False)):
            families = ([r for k,r,*_ in part if k==family] for family in (0, 1))
            if any(group != sorted(group, reverse=reverse) for group in families):
                break
        else:
            result.append(split)
    return result


def retain(rows, permute):
    """Exact maximum-weight retention under a common cut, by split loop and side."""
    def monotone(group, reverse):
        scores = []
        for j, (_, rank, _, weight) in enumerate(group):
            before = (scores[i] for i, (_, other, _, _) in enumerate(group[:j]) if (other>rank)==reverse)
            scores.append(weight + max(before, default=0))
        return max(scores, default=0)

    groups = [list(g) for _, g in groupby(rows, key=lambda x:x[2])] if permute else [[r] for r in rows]
    best = 0
    before = []
    for middle in groups:
        after = rows[len(before) + len(middle):]
        total = 0
        for kind in (0, 1):
            left = [r for r in before if r[0]==kind]
            same = [r for r in middle if r[0]==kind]
            right = [r for r in after if r[0]==kind]
            if permute:
                left.sort(key=lambda r:(r[2],-r[1]))
                right.sort(key=lambda r:(r[2],r[1]))
            same.sort(key=lambda r:r[1])
            values = []
            for mask in range(1 << len(same)):
                prefix = left + [r for i,r in reversed(list(enumerate(same))) if mask & (1<<i)]
                suffix = [r for i,r in enumerate(same) if not mask & (1<<i)] + right
                values.append(monotone(prefix, True) + monotone(suffix, False))
            total += max(values)
        best = max(best, total)
        before.extend(middle)
    return best


def source_bounds(raw, p, ledger):
    slots = {i for k,r,t,i,is_wave in ledger}
    mentions = Counter()
    types = Counter()
    for row, prior, physical in iter_frames(p, raw):
        tags = list(game_tags(row))
        if row["_eventid"]==39:
            tags.append(("unit_click", row["m_unitTag"]))
        for key, word in tags:
            if word and word >> 18 in slots and (word & 0x3ffff)==2:
                check(encode_physical(p, row, prior)==physical, "Reference frame changed")
                mentions[word>>18] += 1
                types[key] += 1
    check(mentions[102]==10 and len(ledger)==48, "Unexpected source allocation references")
    result = {}
    for name, group in (("wave", [r for r in ledger if r[-1]]), ("entire_match", ledger)):
        stats = {}
        for label, weight in (("identities", lambda i:1), ("game_references", lambda i:mentions[i])):
            rows = [(k,r,t,weight(i)) for k,r,t,i,_ in group]
            count = sum(x[-1] for x in rows)
            stats[label] = dict(total=count, min_changed_in_wire_order=count-retain(rows,False),
                                 min_changed_with_tick_permutations=count-retain(rows,True))
        result[name] = stats
    result["tag_fields"] = dict(sorted(types.items()))
    return result


def inspect(case, *, return_orders=False):
    sha, path = case
    check(digest(path.read_bytes())==sha, "Wrong replay")
    with closing(MPQArchive(path)) as arc:
        data = arc.header["user_data_header"]["content"]
        header = target_protocol().decode_replay_header(data)
        build = header["m_version"]["m_build"]
        p = load_protocol(41810) if build==41810 else target_protocol()
        header = p.decode_replay_header(data)
        check(build in (41810,98348,98785,98858) and
              build==header["m_version"]["m_baseBuild"]==header["m_dataBuildNum"], "Unexpected protocol")
        if build==98858:
            check(header["m_ngdpRootKey"]["m_data"].hex()==ROOT, "Different content root")
        map_key = p.decode_replay_details(read_member(arc,"replay.details"))["m_cacheHandles"][-1][8:].hex()
        raw = read_member(arc, "replay.tracker.events")
        if sha==SOURCE and not return_orders:
            game = read_member(arc, "replay.game.events")
    initial, removed, observed = {}, {}, set()
    ledger = []
    first = wave = None
    high = -1
    checked = 0
    for row, prev, offset, length in frames(raw,p):
        t,k = row["_gameloop"],row["_eventid"]
        i,g = row.get("m_unitTagIndex"),row.get("m_unitTagRecycle")
        unit = row.get("m_unitTypeName")
        if k in (1,6) and first is None:
            if unit in MINIONS:
                first = [t,i,g,high]
                wave = t
            high = max(i,high)
        if k==1 and t==0 and unit in KINDS:
            check(i not in initial and g==1, "Different initial blocker")
            initial[i] = KINDS.index(unit)
        elif k==2 and i in initial and g==1:
            check(i not in removed and t==610, "Unexpected removal clock")
            removed[i] = len(removed)
        elif k in (1,6) and i in initial and g==2:
            check(i in removed and i not in observed, "Bad reuse")
            observed.add(i)
            in_wave = bool(unit in MINIONS and wave<=t<=wave+8)
            ledger.append((initial[i],removed[i],t,i,in_wave))
        else:
            continue
        check(encode_tracker_events([{**row,"_gameloop":t-prev}],p)==raw[offset:offset+length],
              "Original tracker frame differs")
        checked += 1
    check(initial.keys()==removed.keys() and bool(ledger), "No observed reuse or gate remains")
    if return_orders:
        return sha, build, map_key, initial, removed, ledger, checked
    cuts = possible_cuts(ledger)
    check(cuts==strict_cuts(ledger), "Independent cut computation disagrees")
    kind, rank, tick, *_ = ledger[0]
    later_same = sum(initial[i]==kind and r>rank for i,r in removed.items())
    result = dict(sha256=sha, build=build, map_key=map_key, blockers=len(initial), generation_two=len(ledger),
                  through_first_wave=sum(r[-1] for r in ledger), latest_reuse_loop=ledger[-1][2],
                  checked_frames=checked, shared_cuts=cuts, first_reuse_later_same_type_deaths=later_same,
                  first_reuse_loop=tick, first_minion_loop_slot_generation_previous_high=first)
    if sha==SOURCE:
        result["bounds"] = source_bounds(game,p,ledger)
    return result


def report(inputs):
    paths = json.loads(inputs.read_bytes())
    check(digest("".join(sorted(paths)).encode())==COHORT and len(paths)==60, "Unexpected cohort")
    with ProcessPoolExecutor(max_workers=3) as pool:
        cases = list(pool.map(inspect, [(key,Path(paths[key])) for key in sorted(paths)]))
    groups = {}
    for build in sorted({r["build"] for r in cases}):
        rows = [r for r in cases if r["build"]==build]
        dragon = [r for r in rows if r["map_key"]==STOCK]
        groups[build] = dict(matches=len(rows), maps=len({r["map_key"] for r in rows}),
            matching_joint_cut=sum(bool(r["shared_cuts"]) for r in rows),
            generation_two=sum(r["generation_two"] for r in rows),
            outside_wave=sum(r["generation_two"]-r["through_first_wave"] for r in rows),
            physical_frames=sum(r["checked_frames"] for r in rows), stock_dragon=len(dragon),
            stock_dragon_later_same_type_deaths=Counter(r["first_reuse_later_same_type_deaths"] for r in dragon))
    return dict(groups=groups, source=SOURCE, source_bounds=next(r.pop("bounds") for r in cases if r["sha256"]==SOURCE),
                target_first_tag=None, cases=cases)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("paths", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    result = report(args.paths)
    with args.output.open("xb") as f:
        f.write((json.dumps(result, indent=2)+"\n").encode())
    print(json.dumps({k:v for k,v in result.items() if k!="cases"}))
