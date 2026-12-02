"""Reproduce the two Symbiote branches separately and remove each one's exact source ordinals."""

import argparse
import json
from pathlib import Path

from compose_game_inputs_98785 import assignments
from encoders import encode_game_events
from opening_birth_wire import target_protocol
from verify_composed_inputs_98785 import fingerprint, physical, raw_join, require


def named_rows(folder, protocol):
    indices = json.loads((folder / "ordinals.private.json").read_bytes())
    raw = (folder / "game-inputs.private.bin").read_bytes()
    result = {}
    for (ordinal, loop, kind), row in zip(indices, protocol.decode_replay_game_events(raw), strict=True):
        require(
            (loop, kind) == (row["_gameloop"], row["_eventid"]) and ordinal not in result,
            "Invalid named row",
        )
        row.pop("_bits")
        result[ordinal] = row
    require(list(result) == sorted(result), "Unordered source ordinals")
    return result


def independent_projection(folder, branch, protocol):
    wire, frames = physical(folder, branch["wire"], branch["ledger"])
    named = named_rows(folder, protocol)
    require(len(named) == len(frames) == branch["rows"], "Branch populations disagree")
    return wire, frames, named


def producer_evidence(spec, paths):
    rules = spec.get("producer_evidence", {})
    require(set(paths) == set(rules), "Missing or unexpected producer receipt")
    found = {}
    for name, file in paths.items():
        doc = json.loads(file.read_bytes())
        normalized = json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()
        identity = fingerprint(normalized)
        rule = rules[name]
        require(identity == rule["normalized_json"], "Producer evidence changed")
        for field_path, expected in rule["identities"].items():
            value = doc
            require(field_path.startswith("/"), "Expected a JSON pointer")
            for key in field_path[1:].split("/"):
                key = key.replace("~1", "/").replace("~0", "~")
                value = value[key]
            require(value == expected, "Producer evidence belongs to different inputs or outputs")
        found[name] = identity
    return found


def verify(manifest, receipt, merged, folders, evidence=None):
    spec = json.loads(manifest.read_bytes())
    report = json.loads(receipt.read_bytes())
    verified = producer_evidence(spec, evidence or {})
    selections = {entry["name"]: entry for entry in spec["inputs"]}
    require(set(folders) == selections.keys(), "Missing or duplicated branch")
    required = {"followup", "release", "stab"}
    require(required <= selections.keys(), "Expected parent and both Symbiote branches")
    p = target_protocol()
    parent, baseline, named_parent = independent_projection(folders["followup"], selections["followup"], p)
    joined, frames = physical(merged, report["wire"], report["ledger"])
    require(baseline.keys() <= frames.keys(), "Missing protected parent")
    require(
        raw_join({i: frames[i] for i in baseline}) == parent, "Removing both branches changed the parent"
    )
    subset = {}
    added = {}
    branches = {}
    for name in ("release", "stab"):
        wire, values, named = independent_projection(folders[name], selections[name], p)
        require(raw_join({i: frames[i] for i in values}) == wire, "Cannot extract exact constituent bytes")
        require(all(f == frames[i] for i, f in values.items()), "Branch's physical content differs")
        require(all(named[i] == named_parent[i] for i in named if i in named_parent), "Parent mutation")
        added[name] = set(values) - baseline.keys()
        branches[name] = (values, named)
    require(not (added["release"] & added["stab"]), "The two ability branches claim the same new ordinal")
    require(set(frames) == set(baseline) | added["release"] | added["stab"], "Unexplained union rows")
    for keep, remove in (("release", "stab"), ("stab", "release")):
        values, named = branches[keep]
        expected = {**named_parent, **named}
        observed = {i: row for i, row in frames.items() if i not in added[remove]}
        require(expected.keys() == observed.keys(), "Removing a branch lost unrelated events")
        by_named = encode_game_events([expected[i] for i in sorted(expected)], p)
        by_splice = raw_join(observed)
        require(by_named == by_splice, "Removal changed a preserved frame")
        subset[keep] = {
            "rows": len(expected),
            "added_to_parent": len(added[keep]),
            "wire": fingerprint(by_splice),
        }
    return {
        "parent_rows": len(baseline),
        "parent_wire": fingerprint(parent),
        "after_removing_stab": subset["release"],
        "after_removing_release": subset["stab"],
        "shared_new_ordinals": 0,
        "final_rows": len(frames),
        "final_wire": fingerprint(joined),
        "all_three_removals_byte_exact": True,
        "verified_producer_receipts": verified,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("manifest", "receipt", "merged"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--input", action="append", default=[])
    cli.add_argument("--evidence", action="append", default=[])
    args = cli.parse_args()
    print(
        json.dumps(
            verify(
                args.manifest,
                args.receipt,
                args.merged,
                assignments(args.input),
                assignments(args.evidence),
            ),
            indent=2,
        )
    )
