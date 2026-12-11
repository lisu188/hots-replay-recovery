"""Recompute every dialog mask using independent one-bit changes in the native wire codec."""
import argparse
import json
from pathlib import Path

from first_sync_game import game
from literal_inputs_98785 import SOURCE, check, digest, native_row
from native_game_events import encode_game_events
from opening_birth_wire import target_protocol
from repair_r8_command_sequences import encode_physical, iter_frames


def audit(source, projection):
    p, raw = game(source, SOURCE, 41810)
    target = target_protocol()
    ledger = (projection/"dialog-fields.private.json").read_bytes()
    receipt = json.loads((projection/"receipt.json").read_bytes())
    check(digest(ledger) == receipt["partial_ledger_sha256"] and len(ledger) == receipt["partial_ledger_bytes"] and
          receipt["source"] == SOURCE and receipt["build"] == 98858 and
          receipt["root"] == "38e51a5494abb1b49d61d36343cf9ec3", "Different source, target or partial ledger")
    saved = json.loads(ledger)
    check(isinstance(saved, list) and len(saved) == 313 and
          all(isinstance(line,list) and len(line)==8 for line in saved), "Unexpected dialog ledger shape")
    cases, variants = [], []
    for ordinal, (event, prev, original) in enumerate(iter_frames(p, raw)):
        if event["_eventid"] != 55:
            continue
        line = saved[len(cases)]
        expected = [ordinal, event["_gameloop"], prev, event["_userid"]["m_userId"],
                    event["m_eventType"], event["m_controlId"]]
        check(line[:6] == expected and encode_physical(p, event, prev) == original,
              "Source-bound dialog frame differs")
        flags = event["m_eventData"]
        mouse = "MouseButton" in flags
        width = 48 if mouse else 32
        for bit in range(-1, width):
            control = -(1 << 31) + (1 << bit if 0 <= bit < 32 else 0)
            row = dict(event, m_controlId=control)
            if mouse:
                row["m_eventData"] = {"MouseEvent": {"m_button": flags["MouseButton"],
                                                    "m_metaKeyFlags": 1 << (bit-32) if bit >= 32 else 0}}
            variants.append(native_row(row, prev, target))
        cases.append((bytes.fromhex(line[6]), bytes.fromhex(line[7]), width))
    check(len(cases) == len(saved) == receipt["original_dialog_events"], "Dialog membership differs")
    encoded = encode_game_events(variants)
    offset = bit_checks = 0
    for mask, fixed, width in cases:
        n = len(mask)
        base = int.from_bytes(encoded[offset:offset+n], "big")
        offset += n
        seen = 0
        for _ in range(width):
            changed = base ^ int.from_bytes(encoded[offset:offset+n], "big")
            check(changed.bit_count() == 1 and not (changed & seen), "Overlapping or missing field bit")
            seen |= changed
            offset += n
        known = (1 << (8*n))-1-seen
        check(known.to_bytes(n,"big") == mask and (base & known).to_bytes(n,"big") == fixed,
              "Independent native mask or value differs")
        bit_checks += width
    known_bits = sum(m.bit_count() for mask, _, _ in cases for m in mask)
    complete = sum(all(m == 255 for m in mask) for mask, _, _ in cases)
    check(offset == len(encoded) and bit_checks == receipt["unknown_bits"] and
          known_bits == receipt["known_bits"] and complete == receipt["full_input_events"] == 0,
          "Trailing frame or fields summary differs")
    return dict(source_frames=len(cases), known_bits=known_bits, independent_bit_flips=bit_checks,
                native_encodings=len(variants), complete_events=complete)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("projection", type=Path)
    print(json.dumps(audit(**vars(cli.parse_args()))))
