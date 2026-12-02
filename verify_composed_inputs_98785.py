"""Reproduce the composite by copying physical payload bytes and replacing only each elapsed-loop prefix."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from audit_game_projection_98785 import audit
from native_game_events import iter_game_events


def require(condition, message):
    if not condition:
        raise ValueError(message)


def prefix(delta):
    # TEN's entire duration fits the three byte-aligned delta forms.
    require(0 <= delta < (1 << 22), "Delta exceeds the observed TEN scope")
    tag = 0 if delta < 64 else 1 if delta < 16384 else 2
    low_bytes = delta & ((1 << (tag * 8)) - 1)
    return bytes([((delta >> (tag * 8)) << 2) | tag]) + low_bytes.to_bytes(tag, "big")


def fingerprint(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def physical(folder, wire_pin, ledger_pin):
    raw = (folder / "game-inputs.private.bin").read_bytes()
    ledger = (folder / "ordinals.private.json").read_bytes()
    require(
        fingerprint(raw) == wire_pin and fingerprint(ledger) == ledger_pin, "Stream or ledger pin differs"
    )
    result = {}
    previous_offset = tick = 0
    previous_ordinal = -1
    for (ordinal, clock, kind), frame in zip(json.loads(ledger), iter_game_events(raw), strict=True):
        require(
            frame.start_bit == previous_offset * 8 and frame.aligned_end_bit % 8 == 0,
            "Physical boundary differs",
        )
        end = frame.aligned_end_bit // 8
        lead = prefix(frame.event.delta)
        require(
            raw[previous_offset:end].startswith(lead) and frame.delta_tag + 1 == len(lead),
            "Elapsed-loop bytes differ",
        )
        tick += frame.event.delta
        require(
            tick == clock and frame.event.event_id == kind and ordinal > previous_ordinal,
            "Ledger disagrees with wire",
        )
        result[ordinal] = (clock, kind, frame.event.user_id, raw[previous_offset + len(lead) : end])
        previous_offset, previous_ordinal = end, ordinal
    require(previous_offset == len(raw), "Unconsumed physical tail")
    return raw, result


def raw_join(rows):
    out = bytearray()
    previous = 0
    for ordinal in sorted(rows):
        tick, _, _, body = rows[ordinal]
        out.extend(prefix(tick - previous))
        out.extend(body)
        previous = tick
    return bytes(out)


def review(manifest, receipt, source, merged, paths):
    spec = json.loads(manifest.read_bytes())
    report = json.loads(receipt.read_bytes())
    combined = {}
    original = {}
    require(set(paths) == {b["name"] for b in spec["inputs"]}, "Unexpected branches")
    for branch in spec["inputs"]:
        name = branch["name"]
        wire, rows = physical(paths[name], branch["wire"], branch["ledger"])
        original[name] = (wire, set(rows))
        for i, frame in rows.items():
            require(i not in combined or combined[i] == frame, "Overlapping physical payload bytes differ")
            combined[i] = frame
    target, observed = physical(merged, report["wire"], report["ledger"])
    require(combined == observed and raw_join(combined) == target, "Independent physical union differs")
    for wire, indices in original.values():
        require(
            raw_join({i: observed[i] for i in indices}) == wire, "Independent branch reconstruction differs"
        )
    source_test = audit(source, merged, report["wire"]["sha256"], report["ledger"]["sha256"])
    return {
        "branches": len(original),
        "rows": len(observed),
        "wire": fingerprint(target),
        "ordinal_ledger": report["ledger"],
        "all_source_frames_audited": True,
        "all_constituent_wires_recovered_without_payload_encoding": True,
        "source_audit": source_test,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("manifest", "receipt", "source", "merged"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--input", action="append", default=[])
    args = cli.parse_args()
    paths = {}
    for binding in args.input:
        name, sep, path = binding.partition("=")
        require(name and sep and path and name not in paths, "Invalid input directory binding")
        paths[name] = Path(path)
    print(json.dumps(review(args.manifest, args.receipt, args.source, args.merged, paths), indent=2))
