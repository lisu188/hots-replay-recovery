"""Measure how held commands repeat after a release when a target is hidden or the number absent."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from command_descriptor_history_98858 import cases
from literal_inputs_98785 import SOURCE, check, digest, native_row
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from recorder_rules_98858 import BOUNDARIES, FAMILY, order_target, update_target
from reference_cohort_98858 import PINS, recordings
from repair_r8_command_sequences import encode_physical


def ordinary(e, old):
    return e["m_abil"] is None and e["m_cmdFlags"] == (1048840 if old else 524552) and all(
        e.get(name) is None for name in ("m_unitGroup", "m_otherUnit", "m_vector"))


def hidden(target):
    return target and target[0] == "TargetUnit" and (
        target[1]["m_tag"], target[1]["m_targetUnitFlags"], target[1]["m_timer"]) == (0, 175, 0)


def scan(rows, old, verify):
    counts, prev, orders, releases, points, pending, last, none = Counter(), {}, {}, {}, {}, {}, {}, {}
    sequence = Counter()
    for frame in rows:
        i, e = frame[:2]
        u, k, t = e["_userid"]["m_userId"], e["_eventid"], e["_gameloop"]
        if k in BOUNDARIES or k in (28, 29):
            for d in (prev, orders, releases, points, pending, last, none):
                d.pop(u, None)
            continue
        if k not in FAMILY:
            continue
        seq = e["m_sequence"]
        before = prev.get(u)
        prev[u] = frame
        if k in (104, 105):
            points[u] = frame, update_target(e)
            if old and seq is not None:
                pending[u] = seq
            if u in none:
                none[u][2] += 1
            continue
        if k == 103 and not e["m_state"]:
            releases[u] = frame
            if u in none:
                none[u][3] = True
            continue
        is_fire = k == 103
        fresh_target = pending.pop(u, None)
        release = releases.pop(u, None)
        prev_seq, prev_time, prev_frame = last.get(u, (None, None, None))
        last[u] = seq, t, frame
        if u in none and seq is not None:
            n, start, updates, closed = none.pop(u)
            sequence["bounded"] += 1
            if n is not None and n+1 == seq:
                sequence["no_free_number"] += 1
                sequence["with_updates"] += bool(updates)
                sequence["with_updates_and_release"] += bool(updates and closed)
        if seq is None:
            sequence["missing"] += 1
            sequence["fire"] += is_fire
            sequence["after_release"] += release is not None and before is release
            none[u] = [prev_seq, t, 0, False]
            verify(frame)
        if prev_seq is not None and seq is not None:
            sequence["adjacent"] += 1
            sequence["consecutive"] += prev_seq+1 == seq
            sequence["descending"] += prev_seq >= seq
        stored, target = points.get(u, (None, None))
        prior = orders.get(u)
        if not is_fire:
            orders[u] = frame
            points[u] = frame, order_target(e)
        if prior is None or not ordinary(prior[1], old) or not ordinary(orders[u][1], old):
            continue
        if not (release is not None and before is release and prev_seq is not None and seq == prev_seq+1):
            continue
        if old:
            if not (is_fire and e["m_state"] == 2 and fresh_target is None and release[1]["m_sequence"] is None):
                continue
        elif is_fire or release[1]["m_sequence"] != prev_seq:
            continue
        if target is None:
            continue
        counts["after_release"] += 1
        if target[0] != "TargetUnit":
            continue
        counts["stored_unit"] += 1
        if not hidden(target):
            continue
        counts["stored_hidden"] += 1
        if not old and points[u][1] != target:
            continue
        counts["repeat_hidden"] += 1
        counts["within_three"] += t-prev_time <= 3
        counts["three_ticks"] += t-prev_time == 3
        counts["team_structure_owner"] += target[1]["m_snapshotControlPlayerId"] in (11, 12)
        counts["previous_at_issue"] += stored[1]["_gameloop"] == prev_time
        counts["previous_is_264"] += not old and target[1]["m_snapshotUnitLink"] == 264
        counts["previous_is_499"] += old and target[1]["m_snapshotUnitLink"] == 499
        for f in (prior, stored, prev_frame, release, frame):
            verify(f)
    return counts, sequence


def inspect(job):
    key, path, length, old, member = job
    raw = path.read_bytes()
    check(len(raw) == length and digest(raw) == key, "Other reference")
    p = load_protocol(41810) if old else target_protocol()
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = head["m_version"]
        check((v["m_build"], v["m_baseBuild"], head["m_dataBuildNum"]) == (41810 if old else 98858,)*3 and
              (old or head["m_ngdpRootKey"]["m_data"].hex() == ROOT), "Different reference build")
        game = read_member(arc, "replay.game.events")
    game_key = digest(game)
    check(not old or game_key == member, "Historical inputs changed")
    checked = set()
    def verify(frame):
        i, e, prior, lo, hi = frame
        if i not in checked:
            raw = game[lo:hi]
            check(encode_physical(p, e, prior) == raw and
                  (old or native_encode([native_row(strip(e), prior, p)]) == raw), "Frame mismatch")
            checked.add(i)
    def rows():
        pos = prior = 0
        for i, e in enumerate(p.decode_replay_game_events(game)):
            n, b = divmod(e["_bits"], 8)
            check(n and not b and prior <= e["_gameloop"], "Wrong framing")
            yield i, e, prior, pos, pos+n
            pos, prior = pos+n, e["_gameloop"]
        check(pos == len(game), "Trailing data")
    counts, seq = scan(rows(), old, verify)
    counts["checked_frames"] = len(checked)
    return key, game_key, counts, seq


def jobs(source, controls, index, observations):
    historical = [(key, path, path.stat().st_size, True, member)
                  for path, _, build, key, member, _ in cases(source, controls, Path(".")) if build == 41810]
    current = [(key, path, path.stat().st_size, False, None)
               for _, key, path in recordings(index, observations)]
    check((len(historical), len(current)) == (24, 83) and historical[0][0] == SOURCE, "Different cohort")
    return historical+current


def summarize(results):
    check(len(results) == len({row[0] for row in results}) == len({row[1] for row in results}) == 107,
          "Duplicated game")
    def group(part):
        def collect(column):
            counts = Counter()
            for row in part:
                counts.update(row[column])
            return {k: [counts[k], sum(bool(r[column][k]) for r in part)] for k in sorted(counts)}
        return dict(recordings=len(part), repeats=collect(2), sequences=collect(3))
    return dict(columns=["events", "recordings"], ten=group(results[:1]), historical=group(results[1:24]),
                current=group(results[24:]), current_index=PINS[1], source=SOURCE,
                inputs_sha256=digest(json.dumps(sorted(row[1] for row in results)).encode()))


def measure(source, controls, index, observations, workers=2):
    check(1 <= workers <= 4, "Worker count")
    inputs = jobs(source, controls, index, observations)
    with ProcessPoolExecutor(workers) as pool:
        return summarize(list(pool.map(inspect, inputs)))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "controls", "index", "observations", "destination"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--workers", type=int, default=2)
    args = vars(cli.parse_args())
    out = args.pop("destination")
    check(not out.exists(), "Use a fresh destination")
    report = measure(**args)
    with out.open("xb") as f:
        f.write((json.dumps(report, sort_keys=True, indent=2)+"\n").encode())
    print(report["historical"]["repeats"], report["current"]["repeats"])
