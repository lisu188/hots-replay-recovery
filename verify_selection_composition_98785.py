"""Verify exact common source ordinals and every subset of three additional command branches."""

import argparse
from itertools import combinations
import json
from pathlib import Path

from compose_game_inputs_98785 import assignments
from encoders import encode_game_events
from opening_birth_wire import target_protocol
from verify_composed_inputs_98785 import fingerprint, physical, raw_join, require
from verify_symbiote_removals_98785 import independent_projection, producer_evidence


def verify(manifest, receipt, merged, folders, evidence):
    spec = json.loads(manifest.read_bytes())
    report = json.loads(receipt.read_bytes())
    branches = {row["name"]: row for row in spec["inputs"]}
    require(
        set(folders) == set(branches) == {"parent", "instant", "phoenix", "selection"}, "Unexpected inputs"
    )
    pins = producer_evidence(spec, evidence)
    protocol = target_protocol()
    full, observed = physical(merged, report["wire"], report["ledger"])
    inputs = {k: independent_projection(folders[k], b, protocol) for k, b in branches.items()}
    base, base_frames, base_named = inputs["parent"]
    additions = {}
    all_new = set()
    for key in ("instant", "phoenix", "selection"):
        wire, frames, named = inputs[key]
        overlap = frames.keys() & base_frames.keys()
        require(
            len(overlap) == (4 if key == "selection" else 0), "Unexpected overlap with protected parent"
        )
        require(
            all(base_frames[i] == frames[i] and base_named[i] == named[i] for i in overlap),
            "Overlapping selection changed an existing target row",
        )
        require(
            raw_join({i: observed[i] for i in frames}) == wire,
            "Original branch bytes could not be recovered",
        )
        fresh = frames.keys() - base_frames.keys()
        require(not (fresh & all_new), "Conflicting new ordinal between branches")
        all_new.update(fresh)
        additions[key] = fresh
    require(observed.keys() == base_frames.keys() | all_new, "Unexplained ordinal in composition")
    subsets = []
    names = ("instant", "phoenix", "selection")
    for size in range(len(names) + 1):
        for keep in combinations(names, size):
            expected = dict(base_named)
            for key in keep:
                expected.update(inputs[key][2])
            actual = {i: observed[i] for i in expected}
            assembled = raw_join(actual)
            require(
                assembled == encode_game_events([expected[i] for i in sorted(expected)], protocol),
                "Independent bytes differ after removing branches",
            )
            if not keep:
                require(assembled == base, "Removing all three branches changed the parent")
            if size == len(names):
                require(assembled == full, "Incorrect final bytes")
            subsets.append({"branches": list(keep), "rows": len(expected), "wire": fingerprint(assembled)})
    return {
        "parent_rows": len(base_frames),
        "selection_ordinals_already_in_parent": 4,
        "covered_new_ordinals": {n: len(v) for n, v in additions.items()},
        "conflicting_new_ordinals": 0,
        "all_source_branch_wires_recovered": True,
        "subsets": subsets,
        "producer_evidence": pins,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("manifest", "receipt", "merged"):
        cli.add_argument(arg, type=Path)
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
