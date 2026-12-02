"""Test physically adjacent exact unit-target updates and their single-target continuations."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from command_snapshot_owners import OwnerHistory, OWNER_FIELDS
from encoders import encode_game_events as named_encode
from first_sync_game import game
from hero_camera_lifetimes import core_horizon
from hero_revive_wire import GATE_MAP
from implicit_building_issues import geometry, town_lifetimes
from literal_inputs_98785 import CONTROLS, CURRENT, ROOT_KEY, check, digest, native_row, pinned, read_case
from match_selections import timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from opening_inputs_98785 import MORE
from first_tier_inputs_98785 import ABATHUR
from point_sessions_98785 import strip
from predict_camp_captures import SOURCE
from project_rank_targets import lifetime_ends
from repair_r8_command_sequences import encode_physical, iter_frames
from repair_unit_tags import components, pack
from unit_issues_98785 import identity

EXTRA_CONTROLS = {
    "b00e19355789b907882858a13b8fcf980f859088e5a07ed6f84c9ce0051def18": 1191738,
    "23a579ac18ca28ef7db51ea7eaa54da0aec0259391bed59de99d90134025b5cb": 1574655,
    "4b7533cf38861a0990586a1dfcbf03d87a5473cd4d05d7eb956021e0000e4f7d": 666294,
}
PARENT = "b132bd768b15134130b5f2bda98af2e3c9806c374e55cd6bc107f3274993a0f9"
LEDGER = "7a39eadc400752482ca546edee25c776e2a3a1f1ec838956422e90807460acab"
MAP = "7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79"
HALLS = {"TownTownHallL2", "TownTownHallL3"}


def identify(issue, modern):
    if (
        "TargetUnit" not in issue["m_data"]
        or issue["m_otherUnit"] is not None
        or issue["m_unitGroup"] is not None
        or issue.get("m_vector") is not None
    ):
        return None
    if issue["m_abil"] is None and issue["m_cmdFlags"] == (0x80108 if modern else 0x100108):
        return "implicit"
    if issue["m_abil"] == {
        "m_abilLink": 199 if modern else 166,
        "m_abilCmdIndex": 0,
        "m_abilCmdData": None,
    } and issue["m_cmdFlags"] == (0x2100100 if modern else 0x100):
        return "symbiote"
    return None


def eligible(issue, rows, next_issue, number_in_tick):
    # The update/manager sequence is withheld from every eligibility decision.
    i, start, _, _ = issue
    if not rows or number_in_tick != 1:
        return
    _, first, _, _ = rows[0]
    target = start["m_data"]["TargetUnit"]
    if (
        first["_eventid"] == 105
        and first["_gameloop"] == start["_gameloop"] + 1
        and first["m_target"] != target
    ):
        # A separate target selection can only be emitted when the update instance
        # also has its own independent unit/owner/position witness.
        changed_instance = first["m_target"]["m_tag"] != target["m_tag"]
        label = "next_loop_new_instance" if changed_instance else "next_loop_changed_snapshot"
        if sum(item[1]["_gameloop"] == first["_gameloop"] for item in rows) == 1 and (
            next_issue is None or next_issue["_gameloop"] > first["_gameloop"]
        ):
            yield label, rows[0]
    if (
        len(rows) == 1
        and first["_eventid"] == 103
        and first["m_state"] == 0
        and rows[0][0] == i + 1
        and first["_gameloop"] == start["_gameloop"]
        and next_issue is not None
        and next_issue["m_sequence"] == start["m_sequence"] + 1
        and next_issue["_gameloop"] > start["_gameloop"]
    ):
        yield "adjacent_close_only_before_successor", rows[0]
    if (
        rows[0][0] != i + 1
        or first["_eventid"] != 105
        or first["_gameloop"] != start["_gameloop"]
        or first["m_target"] != target
    ):
        return
    yield "adjacent_identical", rows[0]
    if (
        next_issue is None
        or next_issue["m_sequence"] != start["m_sequence"] + 1
        or next_issue["_gameloop"] <= start["_gameloop"]
    ):
        return
    closed = rows[-1][1]["_eventid"] == 103 and rows[-1][1]["m_state"] == 0
    units = rows[:-1] if closed else rows
    ticks = set()
    for _, r, _, _ in units:
        if r["_eventid"] != 105 or r["m_target"] != target or r["_gameloop"] in ticks:
            return
        ticks.add(r["_gameloop"])
    yield "consecutive_initial", units[0]
    for item in units[1:]:
        yield "consecutive_continuation", item
    if closed and rows[-1][0] == units[-1][0] + 1 and rows[-1][1]["_gameloop"] == units[-1][1]["_gameloop"]:
        yield "consecutive_state0", rows[-1]


def predictions(p, raw, modern):
    active = {}
    same_tick = Counter()
    for i, (r, prev, physical) in enumerate(iter_frames(p, raw)):
        kind = r["_eventid"]
        if kind not in (25, 27, 101, 102, 103, 104, 105):
            continue
        uid = r["_userid"]["m_userId"]
        tick = r["_gameloop"]
        if kind == 27:
            same_tick[uid, tick] += 1
        if kind in (25, 27, 101, 102):
            previous = active.pop(uid, None)
            if previous:
                scope, issue, items = previous
                owner_clock = issue[1]["_gameloop"]
                for label, row in eligible(
                    issue, items, r if kind == 27 else None, same_tick[uid, owner_clock]
                ):
                    yield scope, label, issue, row
            if kind == 27:
                scope = identify(r, modern)
                if scope:
                    active[uid] = scope, (i, r, prev, physical), []
        elif uid in active:
            active[uid][2].append((i, r, prev, physical))
    for uid, (scope, issue, items) in active.items():
        for label, row in eligible(issue, items, None, same_tick[uid, issue[1]["_gameloop"]]):
            yield scope, label, issue, row


def score(case):
    path, digest, size = case
    p = target_protocol()
    raw, *_ = read_case(path, digest, size, CURRENT, p)
    with closing(MPQArchive(path)) as arc:
        tracker = list(p.decode_replay_tracker_events(arc.read_file("replay.tracker.events")))
    states, owners = timeline(tracker), OwnerHistory(tracker)
    outcomes = Counter()
    fails = []
    snapshot_changes = Counter()
    hall_links = Counter()
    for scope, label, issue, candidate in predictions(p, raw, True):
        for _, r, pr, b in (issue, candidate):
            check(
                encode_physical(p, r, pr) == b and native_encode([native_row(r, pr, p)]) == b,
                "Ambiguous physical command",
            )
        forecast = issue[1]["m_sequence"]
        actual = candidate[1]["m_sequence"]
        result = "match" if actual == forecast else "different"
        outcomes[scope, label, result] += 1
        if label == "next_loop_changed_snapshot":
            before = issue[1]["m_data"]["TargetUnit"]
            after = candidate[1]["m_target"]
            snapshot_changes[",".join(k for k in before if before[k] != after[k])] += 1
        if label == "next_loop_new_instance":
            after = candidate[1]["m_target"]
            observed = identity(candidate[1]["_gameloop"], after["m_tag"], states, owners, 22)
            if observed and observed[1] in HALLS and observed[2] == tuple(after[k] for k in OWNER_FIELDS):
                hall_links[
                    observed[1], after["m_snapshotUnitLink"], after["m_targetUnitFlags"], after["m_timer"]
                ] += 1
        if result == "different" and len(fails) < 6:
            fails.append(
                dict(
                    scope=scope,
                    predicate=label,
                    source=candidate[0],
                    issue_clock=issue[1]["_gameloop"],
                    update_clock=candidate[1]["_gameloop"],
                    predicted=forecast,
                    actual=actual,
                )
            )
    return {
        "control": digest,
        "held_out": digest in EXTRA_CONTROLS,
        "counts": {"/".join(k): v for k, v in sorted(outcomes.items())},
        "first_counterexamples": fails,
        "same_instance_changed_fields": dict(snapshot_changes),
        "current_hall_changes": {"/".join(map(str, k)): v for k, v in sorted(hall_links.items())},
    }


def paths(controls, extra, extra_two, extra_one):
    result = [(controls / (h + ".StormReplay"), h, n) for h, n in sorted(CONTROLS.items())]
    result.extend(
        (extra / (h + ".private.StormReplay"), h, n) for h, n in sorted({**MORE, ABATHUR: 971815}.items())
    )
    for h, size in EXTRA_CONTROLS.items():
        directory = extra_one if h.startswith("23a579ac") else extra_two
        result.append((directory / (h + ".private.StormReplay"), h, size))
    return result


def parent_rows(folder, p):
    wire = pinned(folder / "game-inputs.private.bin", 184518, PARENT)
    ledger = json.loads(pinned(folder / "ordinals.private.json", 343657, LEDGER))
    rows = {}
    for (i, t, k), r in zip(ledger, p.decode_replay_game_events(wire), strict=True):
        check(i not in rows and (t, k) == (r["_gameloop"], r["_eventid"]), "Parent frame differs")
        rows[i] = strip(r)
    check(len(rows) == 20900 and list(rows) == sorted(rows), "Incorrect parent")
    return wire, rows


def project(source, gate, map_file, mechanics, parent, observations, out):
    check(not out.exists(), "Choose a fresh output directory")
    pinned(map_file, 2226033, MAP)
    check(digest(gate.read_bytes()) == GATE_MAP, "Unknown historical layout")
    with closing(MPQArchive(gate)) as old, closing(MPQArchive(map_file)) as target:
        for member in (
            "Objects",
            "MapInfo",
            "Regions",
            "t3SyncHeightMap",
            r"Base.StormData\GameData\UnitData.xml",
        ):
            check(read_member(old, member) == read_member(target, member), "Map geometry differs")
    label_key = "implicit/next_loop_new_instance/"
    for held in (False, True):
        segment = [r for r in observations if r["held_out"] == held]
        check(
            segment
            and all(
                r["counts"].get(label_key + "different", 0) == 0
                and r["counts"].get(label_key + "match", 0) > 0
                for r in segment
            ),
            "Missing current sequence evidence or counterexample",
        )
    supported = set()
    for obs in observations:
        supported.update(obs["current_hall_changes"])
    p, raw = game(source, SOURCE, 41810)
    current = target_protocol()
    before, base = parent_rows(parent, current)
    with closing(MPQArchive(source)) as arc:
        tracker = list(p.decode_replay_tracker_events(arc.read_file("replay.tracker.events")))
    anchors = geometry(source, 41810, p, gate, mechanics, tracker, HALLS)
    bounds = lifetime_ends(tracker, anchors)
    horizon = core_horizon(tracker, 19732)
    town_lifetimes(anchors, tracker, bounds, horizon)
    states, owners = timeline(tracker), OwnerHistory(tracker)
    known_links = {name: {} for name in HALLS}
    last_issue = {}
    issuer_counts = Counter()
    original_rows = {}
    numeric_bound = Counter()
    for i, (r, prev, frame) in enumerate(iter_frames(p, raw)):
        u = r["_userid"]["m_userId"]
        k = r["_eventid"]
        tick = r["_gameloop"]
        if k in (25, 101, 102):
            last_issue = {key: v for key, v in last_issue.items() if key[0] != u}
        if k == 27:
            s = r["m_sequence"]
            last_issue[u, s] = i
            issuer_counts[u, s] += 1
        if (
            k in (103, 104, 105)
            and r["m_sequence"] is not None
            and i not in base
            and last_issue.get((u, r["m_sequence"])) in base
        ):
            numeric_bound[k] += 1
        if k == 105:
            snapshot = r["m_target"]
            iid = identity(tick, snapshot["m_tag"], states, owners, 18)
            if iid and iid[1] in HALLS and iid[2] == tuple(snapshot[k] for k in OWNER_FIELDS):
                known_links[iid[1]].setdefault(snapshot["m_snapshotUnitLink"],set()).add(iid[0])
        if k in (27, 103, 104, 105):
            original_rows[i] = (u, k, r["m_sequence"], tick, r.get("m_state"))
    hist = Counter()
    declined = Counter()
    added = {}
    evidence = []
    for scope, label, issue, candidate in predictions(p, raw, False):
        j, q, qprev, qframe = issue
        i, r, prev, frame = candidate
        if j not in base or i in base:
            continue
        hist[scope, label, "omitted" if r["m_sequence"] is None else "numeric"] += 1
        if label != "next_loop_new_instance" or scope != "implicit":
            continue
        s = r["m_target"]
        key = components(s["m_tag"], 18)
        tick = r["_gameloop"]
        u = r["_userid"]["m_userId"]
        if key not in anchors:
            declined["no_modeled_fixed_town_instance"] += 1
            continue
        name, coords, ownership = anchors[key]
        iid = identity(tick, s["m_tag"], states, owners, 18)
        check(
            0 < tick < min(bounds.get(key, horizon + 1), horizon + 1)
            and iid
            and iid[1:] == (name, ownership),
            "Town lifetime differs",
        )
        check(len(known_links[name]) == 1, "Historical unit link ambiguous")
        (old_link,) = known_links[name]
        check(known_links[name][old_link] - {key}, "No separate historical hall confirms the unit link")
        expected = dict(
            m_targetUnitFlags=111,
            m_timer=0,
            m_tag=pack(*key, 18),
            m_snapshotUnitLink=old_link,
            **dict(zip(OWNER_FIELDS, ownership)),
            m_snapshotPoint=dict(zip("xyz", coords))
        )
        check(s == expected, "Historical independent target snapshot differs")
        labels = [
            int(v.split("/")[1]) for v in supported if v.startswith(name + "/") and v.endswith("/111/0")
        ]
        check(len(labels) == 1, "Current target update not independently witnessed")
        seq = q["m_sequence"]
        check(
            issuer_counts[u, seq] == 1
            and r["m_sequence"] in (None, seq)
            and base[j]["m_sequence"] == seq
            and base[j]["_userid"] == q["_userid"]
            and base[j]["_gameloop"] == q["_gameloop"]
            and base[j]["_eventid"] == 27,
            "Unbound or ambiguous issuer",
        )
        src = {"m_snapshotUnitLink": labels[0], "m_tag": pack(*key, 22)}
        check(
            encode_physical(p, r, prev) == frame and encode_physical(p, q, qprev) == qframe,
            "Physical source frames differ",
        )
        added[i] = {**strip(r), "m_sequence": seq, "m_target": {**s, **src}}
        # If the next visible non-null sequence belongs to an adjacent target/
        # nonzero-manager pair, record it as an independent neighboring number.
        following = next(
            (
                n
                for n, (who, _, number, _, _) in original_rows.items()
                if n > i and who == u and number is not None
            ),
            None,
        )
        successor = None
        if following is not None:
            n = following
            a = original_rows[n]
            b = original_rows.get(n + 1)
            if (
                a[1] in (104, 105)
                and b
                and b[:4] == (u, 103, seq + 1, a[3])
                and b[4] in (1, 2)
                and a[2] == seq + 1
            ):
                successor = n
        evidence.append(
            dict(
                ordinal=i,
                issuer_ordinal=j,
                loop=tick,
                sequence=seq,
                unit=name,
                following_numeric_pair=successor,
                old_unit_link=old_link,
                current_unit_link=labels[0],
                source_frame_sha256=digest(frame),
            )
        )
    check(
        len(added) == 1 and len(evidence) == 1 and evidence[0]["following_numeric_pair"] is not None,
        "Unexpected supported source result",
    )
    merged = {**base, **added}
    order = sorted(merged)
    rows = [merged[i] for i in order]
    packed = named_encode(rows, current)
    native = [native_row(row, rows[k - 1]["_gameloop"] if k else 0, current) for k, row in enumerate(rows)]
    check(
        native_encode(native) == packed
        and [f.event for f in iter_game_events(packed)] == native
        and [strip(r) for r in current.decode_replay_game_events(packed)] == rows
        and named_encode([merged[i] for i in order if i in base], current) == before,
        "Parent or native target bytes differ",
    )
    files = {
        "game-inputs.private.bin": packed,
        "ordinals.private.json": json.dumps(
            [[i, merged[i]["_gameloop"], merged[i]["_eventid"]] for i in order], separators=(",", ":")
        ).encode(),
        "additions.private.json": json.dumps(
            [{"ordinal": i, "event": e, "kind": "unit_target_update"} for i, e in sorted(added.items())],
            separators=(",", ":"),
        ).encode(),
    }
    with TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "stage"
        stage.mkdir()
        for n, b in files.items():
            (stage / n).write_bytes(b)
        stage.rename(out)
    return dict(
        source_sha256=SOURCE,
        map_sha256=MAP,
        parent_sha256=PARENT,
        controls=observations,
        historical_candidates={"/".join(k): v for k, v in sorted(hist.items())},
        withheld_changed_instance=dict(declined),
        preexisting_numeric_references_to_admitted_issuer=sum(numeric_bound.values()),
        added=evidence,
        game_rows=len(rows),
        missing=104257 - len(rows),
        files={k: dict(bytes=len(v), sha256=digest(v)) for k, v in files.items()},
        initial_contiguous_rows=33,
        verified_target_sync_records=0,
        target_execution_verified=False,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in (
        "source",
        "parent",
        "controls",
        "extra",
        "extra_two",
        "extra_one",
        "gate",
        "map",
        "mechanics",
        "output",
    ):
        cli.add_argument(name, type=Path)
    cli.add_argument("--jobs", type=int, choices=(1, 2, 3), default=1)
    args = cli.parse_args()
    cases = paths(args.controls, args.extra, args.extra_two, args.extra_one)
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        observations = list(pool.map(score, cases))
    print(
        json.dumps(
            project(
                args.source, args.gate, args.map, args.mechanics, args.parent, observations, args.output
            ),
            indent=2,
        )
    )
