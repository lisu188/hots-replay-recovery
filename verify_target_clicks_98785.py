"""Verify the assembled current stream against TEN, its parent and the older R8 archive."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from encoders import encode_game_events
from first_sync_game import game
from literal_inputs_98785 import check, pinned
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from repair_r8_command_sequences import encode_physical, iter_frames
from verify_unit_click_inputs import r8_comparison


def verify(source, retained_r8, baseline, candidate, receipt):
    report = json.loads(receipt.read_bytes())
    target = target_protocol()
    parent_data = pinned(baseline / "game-inputs.private.bin", 166468,
                         "803a6d2ea8f66b8eaa2777aa9ccf4678abceaa61934da2e5064c4e31c3c79cab")
    parent_ord = json.loads(pinned(baseline / "ordinals.private.json", 310876,
                                   "ac9bc72fba1ec46957c78e7364bcd9a35c8992fc0f085cb161a7a1a3bc9ccf1f"))
    g = report["game"]
    wire = pinned(candidate / "game-inputs.private.bin", g["game_bytes"], g["game_sha256"])
    ledger = json.loads(pinned(candidate / "ordinals.private.json", g["ledger_bytes"], g["ledger_sha256"]))
    parent_events = []
    parent_index = 0
    additions = {}
    last_ordinal = -1
    for (ordinal, tick, kind), (row, prior, physical) in zip(ledger, iter_frames(target, wire), strict=True):
        check(ordinal > last_ordinal and [tick, kind] == [row["_gameloop"], row["_eventid"]] and
              encode_physical(target, row, prior) == physical, "Candidate frame or ordinal differs")
        if kind == 39:
            additions[ordinal] = row
        else:
            check(parent_ord[parent_index] == [ordinal, tick, kind], "Parent event moved")
            parent_events.append(row)
            parent_index += 1
        last_ordinal = ordinal
    check(len(additions) == g["new_clicks"] == 1702 and
          parent_index == len(parent_ord) == g["parent_rows"] == 18907 and
          encode_game_events(parent_events, target) == parent_data, "Parent or additions differ")
    old, source_wire = game(source, SOURCE, 41810)
    original = validated = 0
    for ordinal, (row, prior, physical) in enumerate(iter_frames(old, source_wire)):
        if row["_eventid"] != 39:
            continue
        original += 1
        check(encode_physical(old, row, prior) == physical, "Original click physical bytes differ")
        if ordinal not in additions:
            continue
        index, generation = divmod(row["m_unitTag"], 1 << 18)
        expected = {**row, "m_unitTag": index * (1 << 22) + generation}
        current = additions[ordinal]
        check({k: v for k, v in expected.items() if k != "_bits"} ==
              {k: v for k, v in current.items() if k != "_bits"}, "Click user, time or target differs")
        validated += 1
    check(ordinal + 1 == 104257 and original == 2756 and validated == len(additions), "Source totals differ")
    click_wire = encode_game_events(list(additions.values()), target)
    check(len(click_wire) == report["standalone_click_bytes"] and
          sha256(click_wire).hexdigest() == report["standalone_click_sha256"], "Standalone stream differs")
    return dict(source_clicks=original, rebuilt_current_clicks=validated, parent_rows=parent_index,
                reencoded_current_rows=len(ledger), game_sha256=g["game_sha256"],
                older_r8_crosscheck=r8_comparison(source, retained_r8, additions))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "retained_r8", "baseline", "candidate", "receipt"):
        cli.add_argument(name, type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2))
