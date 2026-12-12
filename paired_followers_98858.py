"""Test a conditional continuation of reversible point starts, keeping source keys absent on inversion."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import delta_rows
from encoders import encode_game_events
from first_sync_game import game
from historical_point_delta_98858 import distance2, RADIUS
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import history, invert
from point_sessions_98785 import strip
from repair_r8_command_sequences import encode_physical

WIRE = (165742, "a218c1b7093f998d03edf8ce75fd8d3311edbc2cd7e5112996c610b08fdc0fe0")
INDEX = (135409, "a6e30c72ebf29c2eb3e71b81995da3c8ebf13f9917e7ee71f456b07c4810f02b")
LINKS = "fecd547e733e591a5418fb9e77e56e6b1c070f06cc528f36f0a575184ace4d7b"
DEV = (95907, "f4ad84651bf5d4daee0a92cc4212d3414956fc515a729db2624057cb4c3d5413")
TEST = (20834, "e387d639878650e1344f288cbbbe65234d3b294183884ef14220518433c6fec6")


def validate(development, validation):
    games = set()
    for path, pin, size, holdout in ((development, DEV, 59, False), (validation, TEST, 12, True)):
        proof = json.loads(pinned(path, *pin))
        check(proof["validation"] == holdout and len(proof["controls"]) == size, "Wrong cohort")
        for record in proof["controls"].values():
            games.add(record["game"])
        for name in ("3/0/1/any", "2/0/1/0", "2/0/1/4+"):
            closes, points, bad_points, bad_closes, bad_runs = proof["summary"][name]
            check(closes and (points or name == "2/0/1/0") and not (bad_points or bad_closes or bad_runs),
                  "Unsupported temporal predicate")
    check(len(games | {SOURCE_GAME_SHA256}) == 72, "Reused member")


def rule(gap, n):
    if gap >= 3:
        return "three"
    if gap == 2 and n == 0:
        return "two_empty"
    if gap == 2 and n >= 4:
        return "two_long"
    return None


def windows(items, orders, old):
    for j, (i, update) in enumerate(items):
        if i not in orders:
            continue
        order = orders[i]
        check(j > 0 and items[j+1][0] == i+1 and invert(order, old) == (update, items[j+1][1]),
              "Different provisional pair")
        prior = items[j-1][1]
        check(prior["_eventid"] == 103 and prior["m_state"] == 0 and prior["m_sequence"] is None,
              "Missing preceding close")
        k = j+2
        while k < len(items) and items[k][1]["_eventid"] == 104 and items[k][1]["m_sequence"] is None:
            k += 1
        if k+1 >= len(items):
            continue
        stop, close = items[k]
        other, nxt = items[k+1]
        if (close["_eventid"] != 103 or close["m_state"] != 0 or close["m_sequence"] is not None
                or nxt["_gameloop"] <= close["_gameloop"]):
            continue
        method = rule(update["_gameloop"]-prior["_gameloop"], k-j-2)
        if method is None:
            continue
        if nxt["_eventid"] != 27 and other not in orders:
            continue
        if nxt["m_sequence"] != order["m_sequence"]+1:
            continue
        yield i, order, items[j+2:k+1], stop, other, method


def generate(source, pairs, development, validation, output):
    check(not output.exists(), "Use a fresh destination")
    validate(development, validation)
    p = target_protocol()
    orders = read_parent(pairs, WIRE, INDEX, p)
    check(digest((pairs/"pair-links.private.json").read_bytes()) == LINKS, "Different pair bindings")
    old, raw = game(source, SOURCE, 41810)
    check(digest(raw) == SOURCE_GAME_SHA256, "Wrong input member")
    users, frames = history(old, raw)
    additions, types, cases, next_kind = {}, Counter(), Counter(), Counter()
    shortest = None
    for items in users.values():
        for i, order, events, stop, other, method in windows(items, orders, old):
            previous = order["m_data"]["TargetPoint"]
            key = order["m_sequence"]
            cases[method] += 1
            next_kind["paired" if other in orders else "physical"] += 1
            for n, event in events:
                check(event["m_sequence"] is None and n not in additions and i+1 < n <= stop < other and
                      order["_userid"] == event["_userid"], "Overlapping or misattributed prediction")
                if event["_eventid"] == 104:
                    d = distance2(event["m_target"], previous)
                    check(d > RADIUS**2, "Unexplained short displacement")
                    shortest = min(shortest, d) if shortest is not None else d
                    previous = event["m_target"]
                proposed = dict(event, m_sequence=key)
                delta, frame = frames[n]
                check(encode_physical(old, dict(proposed, m_sequence=None), delta) == frame,
                      "Original follower bytes changed")
                additions[n] = proposed, [n, i, stop, other, key]
                types[event["_eventid"]] += 1
    rows, links = zip(*(additions[i] for i in sorted(additions)))
    wire = encode_game_events(rows, p)
    native = delta_rows(rows, p)
    check(native_encode(native) == wire and [f.event for f in iter_game_events(wire)] == native and
          [strip(r) for r in p.decode_replay_game_events(wire)] == list(rows), "Target round trip failed")
    index = json.dumps([[i, e["_gameloop"], e["_eventid"]] for i, e in zip(sorted(additions), rows)],
                       separators=(",", ":")).encode()
    records = json.dumps(links, separators=(",", ":")).encode()
    report = dict(source=SOURCE, build=98858, pair_wire_sha256=WIRE[1], control_sha256=[DEV[1], TEST[1]],
                  hypotheses=cases, following_order=next_kind, projected_types=types, followers=len(rows),
                  nearest_squared_xy=shortest, wire_bytes=len(wire), wire_sha256=digest(wire),
                  ledger_bytes=len(index), ledger_sha256=digest(index), links_sha256=digest(records),
                  conditional=True, promoted_inputs=0, sync_added=0, native_playback_verified=False)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"candidate"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(index)
        (stage/"follow-links.private.json").write_bytes(records)
        (stage/"receipt.json").write_bytes((json.dumps(report, sort_keys=True, indent=2)+"\n").encode())
        stage.rename(output)
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "pairs", "development", "validation", "output"):
        cli.add_argument(name, type=Path)
    result = generate(**vars(cli.parse_args()))
    print(result["hypotheses"], result["projected_types"], result["nearest_squared_xy"])
