"""Form a separate, reversible hypothesis for adjacent historical point and state-two pairs."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import delta_rows
from command_descriptor_history_98858 import descriptor
from encoders import encode_game_events
from first_sync_game import game
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from point_sessions_98858 import verify_map
from repair_r8_command_sequences import encode_physical, iter_frames

PARENT = (253782, "4dd68fe53b4506f888c8665d8f338d0d169e1b04240ab207fae2ca8f1e33bcf0")
INDEX = (413894, "2360c82142780c7a98da909238d696342c42c6787c0e42487c56a318458dc793")
RESET = (25, 101, 102)
FAMILY = (27, 103, 104, 105)
TRACKED = FAMILY + RESET + (28, 29)
LEGACY = (0x100108, None, None, None, None)
MODERN = (0x80108, None, None, None, None)


def history(p, raw):
    users, frames = defaultdict(list), {}
    for i, (row, prior, data) in enumerate(iter_frames(p, raw)):
        if row["_eventid"] in TRACKED:
            frames[i] = (prior, data)
            users[row["_userid"]["m_userId"]].append((i, strip(row)))
    check(i == 104256, "Incomplete original")
    return users, frames


def candidates(items, parent, reasons, kind=104):
    counts = Counter(e["m_sequence"] for _, e in items if e["_eventid"] in FAMILY)
    actor = None
    highest = 0
    for j, (i, event) in enumerate(items):
        k, q = event["_eventid"], event.get("m_sequence")
        if k in RESET:
            actor = None
        if k == 27:
            actor = i, event
        high = highest
        if k in FAMILY and q is not None:
            highest = max(highest, q)
        if k != kind or q is None or j+1 == len(items):
            continue
        end, state = items[j+1]
        tick = event["_gameloop"]
        if (state["_eventid"] != 103 or state["m_state"] != 2 or state["m_sequence"] != q
                or state["_gameloop"] != tick):
            continue
        before = items[j-1][1] if j else {}
        if i+1 != end:
            reasons["interleaved"] += 1
        elif counts[q] != 2:
            reasons["other_key_use"] += 1
        elif actor is None or descriptor(actor[1]) != LEGACY or set(actor[1]["m_data"]) not in (
                {"TargetPoint"}, {"TargetUnit"}):
            reasons["no_ordinary_descriptor"] += 1
        elif actor[0] not in parent:
            reasons["unprojected_order"] += 1
        elif q != high+1:
            reasons["nonconsecutive"] += 1
        elif (before.get("_eventid") != 103 or before["m_state"] != 0
              or before["m_sequence"] is not None or before["_gameloop"] >= tick):
            reasons["no_separated_close"] += 1
        else:
            yield i, event, end, state, actor


def reconstruct(order, point, state):
    check(order["_eventid"] == 27 and descriptor(order) == MODERN and
          point["_eventid"] == 104 and state["_eventid"] == 103 and state["m_state"] == 2 and
          point["_userid"] == state["_userid"] == order["_userid"] and
          point["_gameloop"] == state["_gameloop"] and
          1 <= point["m_sequence"] == state["m_sequence"] <= 2**32, "Invalid source pair")
    return dict(order, _gameloop=point["_gameloop"], m_data={"TargetPoint": point["m_target"]},
                m_sequence=state["m_sequence"])


def invert(order, old):
    """Expand a candidate back into the two physical source records without consulting their payloads."""
    check(descriptor(order) == MODERN and order["_eventid"] == 27 and
          set(order["m_data"]) == {"TargetPoint"}, "Unexpected candidate descriptor")
    def envelope(kind, **payload):
        return dict(_event=old.game_event_types[kind][1], _eventid=kind, _userid=order["_userid"],
                    _gameloop=order["_gameloop"], m_sequence=order["m_sequence"], **payload)
    return envelope(104, m_target=order["m_data"]["TargetPoint"]), envelope(103, m_state=2)


def generate(source, parent, gate, wells, output):
    check(not output.exists(), "Use a fresh destination")
    geometry = verify_map(gate, wells)
    target = target_protocol()
    baseline = read_parent(parent, PARENT, INDEX, target)
    old, raw = game(source, SOURCE, 41810)
    check(digest(raw) == SOURCE_GAME_SHA256, "Wrong game member")
    users, frames = history(old, raw)
    additions, excluded, origins = {}, Counter(), Counter()
    for uid, items in users.items():
        for i, update, second, state, (idx, original) in candidates(items, baseline, excluded):
            check(i not in baseline and second not in baseline and i not in additions, "Overlap with input")
            order = baseline[idx]
            check(order["m_sequence"] == original["m_sequence"] and original["_userid"] == order["_userid"]
                  and original["_gameloop"] == order["_gameloop"] and idx < i, "Prior order mismatch")
            row = reconstruct(order, update, state)
            x, y = invert(row, old)
            check(x == update and y == state, "Pair did not invert")
            for n, event in ((idx, original), (i, x), (second, y)):
                prior, wire = frames[n]
                check(encode_physical(old, event, prior) == wire, "Different physical original")
            additions[i] = row, [i, second, idx, row["m_sequence"], uid, row["_gameloop"]]
            origins[next(iter(original["m_data"]))] += 1
    rows, links = zip(*(additions[i] for i in sorted(additions)))
    ledger = [[i, t, 27] for i, _, _, _, _, t in links]
    wire = encode_game_events(rows, target)
    native = delta_rows(rows, target)
    check(native_encode(native) == wire and [f.event for f in iter_game_events(wire)] == native and
          [strip(r) for r in target.decode_replay_game_events(wire)] == list(rows), "Target round trip failed")
    index = json.dumps(ledger, separators=(",", ":")).encode()
    records = json.dumps(links, separators=(",", ":")).encode()
    receipt = dict(build=98858, source=SOURCE, source_member=SOURCE_GAME_SHA256, baseline=len(baseline),
                   parent_sha256=PARENT[1], hypothesis="pair_to_ordinary_point_order", origins=origins,
                   pairs=len(links), excluded=excluded, physical_source_frames_recovered=2*len(links),
                   geometry=geometry, wire_bytes=len(wire), wire_sha256=digest(wire),
                   ledger_bytes=len(index), ledger_sha256=digest(index), links_sha256=digest(records),
                   promoted_inputs=0, sync_added=0, native_playback_verified=False)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"candidate"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(index)
        (stage/"pair-links.private.json").write_bytes(records)
        (stage/"receipt.json").write_bytes((json.dumps(receipt, sort_keys=True, indent=2)+"\n").encode())
        stage.rename(output)
    return receipt


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "parent", "gate", "wells", "output"):
        cli.add_argument(name, type=Path)
    result = generate(**vars(cli.parse_args()))
    print(result["pairs"], result["origins"], result["excluded"])
