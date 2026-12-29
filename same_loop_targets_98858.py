"""Count distinct points for one live tag and test exact point retention on 98858 orders."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from itertools import groupby
import json
from pathlib import Path

from command_snapshot_owners import OwnerHistory
from literal_inputs_98785 import check, digest, native_row, pinned
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from reference_cohort_98858 import PINS, recordings
from repair_r8_command_sequences import encode_physical
from role_controls_98858 import unit

ORDINARY = 524552


def mask_form(rows):
    users, keys = {}, {}
    sequence = []
    for row in rows:
        user, key = row["_userid"]["m_userId"], row["m_sequence"]
        u = users.setdefault(user, len(users))
        s = keys.setdefault((user, key), len(keys))
        sequence.append(f"{row['_eventid']}.{u}.{s}")
    return "-".join(sequence)


def close_test(previous, row):
    """What information would a 256-radius filter discard at a subsequent ordinary full order?"""
    if previous is None or row["m_abil"] is not None or row["m_cmdFlags"] != ORDINARY:
        return None
    current = row["m_data"].get("TargetPoint")
    if current is None:
        return None
    dx, dy = current["x"]-previous["x"], current["y"]-previous["y"]
    if dx*dx+dy*dy > 65536:
        return "outside"
    if dx or dy:
        return "near_different"
    return "identical" if current["z"] == previous["z"] else "changed_z"


def inspect_points(prior, history, row, counts):
    u, k = row["_userid"]["m_userId"], row["_eventid"]
    if k in (25, 28, 29, 101, 102, 105):
        prior.pop(u, None)
        history.pop(u, None)
    if k == 27:
        result = close_test(prior.get(u), row)
        if result is not None and history.get(u) == "closed":
            counts[result] += 1
        if row["m_cmdFlags"] == ORDINARY and row["m_abil"] is None and "TargetPoint" in row["m_data"]:
            prior[u] = row["m_data"]["TargetPoint"]
            history[u] = row["m_sequence"]
        else:
            prior.pop(u, None)
            history.pop(u, None)
    if k in (103, 104):
        if history.get(u) == row["m_sequence"] and u in prior:
            if k == 104:
                prior[u] = row["m_target"]
            elif row["m_state"] == 0:
                history[u] = "closed"
        else:
            prior.pop(u, None)
            history.pop(u, None)


def sample_group(frames, proto, states, history, out):
    if len(frames) < 2:
        return
    rows = [r for _, r, _, _ in frames]
    targets = [unit(row) for row in rows]
    if len({tuple(s["m_snapshotPoint"][k] for k in "xy") for s in targets}) == 1:
        return
    out["counts"]["different_xy"] += 1
    fields = [{k: v for k, v in u.items() if k != "m_snapshotPoint"} for u in targets]
    if any(v != fields[0] for v in fields[1:]):
        out["counts"]["other_fields_differ"] += 1
        return
    first = targets[0]
    if (first["m_targetUnitFlags"], first["m_timer"]) != (111, 0):
        out["counts"]["other_flags"] += 1
        return
    tick = rows[0]["_gameloop"]
    tag = divmod(first["m_tag"], 1 << 22)
    state = at(states.get(tag, ()), tick)
    if not state or state[0] >= tick or not state[3]:
        out["counts"]["outside_strict_lifetime"] += 1
        return
    idx, gen = tag
    from bisect import bisect_right
    pos = bisect_right(history.times[idx], tick)-1
    pair = first["m_snapshotControlPlayerId"], first["m_snapshotUpkeepPlayerId"]
    if pos < 0:
        out["counts"]["unknown_history"] += 1
        return
    owner = history.states[idx][pos]
    if owner.recycle != gen or not owner.alive or pair != owner.pair:
        out["counts"]["owner_or_generation"] += 1
        return
    for _, row, previous, frame in frames:
        check(encode_physical(proto, row, previous) == frame and
              native_encode([native_row(strip(row), previous, proto)]) == frame, "Physical observation")
    form = mask_form(rows)
    out["forms"][form] += 1
    out["entities"][state[1]] += 1
    out["by_role"][f"{state[1]}/{first['m_snapshotUnitLink']}/{form}"] += 1
    out["counts"]["verified"] += 1
    out["counts"]["frames"] += len(rows)


def case(job):
    key, path, length = job
    pinned(path, length, key)
    p = target_protocol()
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = head["m_version"]
        check((v["m_build"], v["m_baseBuild"], head["m_dataBuildNum"]) == (98858,)*3 and
              head["m_ngdpRootKey"]["m_data"].hex() == ROOT, "Control differs")
        raw, tracker = [read_member(arc, n) for n in ("replay.game.events", "replay.tracker.events")]
    events = list(p.decode_replay_tracker_events(tracker))
    states, owners = timeline(events), OwnerHistory(events)
    counts, records, positions, history = Counter(), [], {}, {}
    pos = prior = 0
    links = set()
    for i, row in enumerate(p.decode_replay_game_events(raw)):
        t, k = row["_gameloop"], row["_eventid"]
        size, rem = divmod(row["_bits"], 8)
        check(size > 0 and not rem and prior <= t, "Physical frame")
        if k in (25, 27, 28, 29, 101, 102, 103, 104, 105):
            inspect_points(positions, history, row, counts)
        target = unit(row)
        if target and target["m_tag"]:
            records.append((i, row, prior, raw[pos:pos+size]))
            links.add(target["m_snapshotUnitLink"])
        pos, prior = pos+size, t
    check(pos == len(raw), "Incomplete game")
    accum = {k: Counter() for k in ("forms", "counts", "entities", "by_role")}
    for _, frame_list in groupby(records, lambda item: item[1]["_gameloop"]):
        sets = defaultdict(list)
        for rec in frame_list:
            sets[unit(rec[1])["m_tag"]].append(rec)
        for frames in sets.values():
            sample_group(frames, p, states, owners, accum)
    return dict(sha256=key, game=digest(raw), tracker=digest(tracker), inputs=i+1, unit_targets=len(records),
                linked_types=len(links), point_comparisons=counts, **accum)


def summarize(cases):
    check(len(cases) == len({r["sha256"] for r in cases}) == len({r["game"] for r in cases}) == 83,
          "Reference games")
    result = {}
    for field in ("counts", "point_comparisons", "forms", "entities", "by_role"):
        total, witnesses = Counter(), Counter()
        for row in cases:
            total.update(row[field])
            witnesses.update(row[field].keys())
        result[field] = {k: [n, witnesses[k]] for k, n in sorted(total.items())}
    return dict(build=98858, root=ROOT, reference_digest=PINS[1], games=83,
                inputs=sum(r["inputs"] for r in cases), unit_targets=sum(r["unit_targets"] for r in cases),
                observation_pairs=["groups_or_frames", "recordings"], **result,
                cases=[{k: row[k] for k in ("sha256", "game", "tracker", "inputs", "unit_targets",
                                             "counts", "point_comparisons")} for row in cases],
                proof_of_unique_target=False, verified_simulation=False)


def measure(index, observations, workers):
    jobs = [(key, path, path.stat().st_size) for _, key, path in recordings(index, observations)]
    check(1 <= workers <= 4, "Worker count")
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return summarize(list(pool.map(case, jobs)))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("index", type=Path)
    cli.add_argument("observations", type=Path)
    cli.add_argument("destination", type=Path)
    cli.add_argument("--workers", type=int, default=2)
    a = cli.parse_args()
    check(not a.destination.exists(), "Use a fresh destination")
    report = measure(a.index, a.observations, a.workers)
    with a.destination.open("xb") as f:
        f.write((json.dumps(report, sort_keys=True, indent=2)+"\n").encode())
    print(report["inputs"], report["counts"], report["point_comparisons"])
