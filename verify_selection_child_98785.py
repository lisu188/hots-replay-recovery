"""Verify the frozen 21,236-row parent and independently restore it from an additive child."""

import argparse
import json
from pathlib import Path

from compose_game_inputs_98785 import assignments
from verify_composed_inputs_98785 import fingerprint, physical, raw_join, require, review
from verify_symbiote_removals_98785 import producer_evidence

PARENT = {"bytes": 190234, "sha256": "93527bb90c5e8cb7fa4455589f78c4c4b6c20e601475d05c32f1bdfb654c9eea"}
LEDGER = {"bytes": 349111, "sha256": "d7066247f85a7e2b7669c6bac8b0e9aaa6dbe91fd7aae1b04bc966bae1994873"}


def verify(manifest, receipt, source, child, folders, evidence):
    spec = json.loads(manifest.read_bytes())
    report = json.loads(receipt.read_bytes())
    pins = producer_evidence(spec, evidence)
    audit = review(manifest, receipt, source, child, folders)
    parent, baseline = physical(folders["parent"], PARENT, LEDGER)
    actual, rows = physical(child, report["wire"], report["ledger"])
    require(len(baseline) == 21236 and baseline.keys() <= rows.keys(), "Frozen baseline differs")
    extra = rows.keys() - baseline.keys()
    declared = {}
    for branch in spec["inputs"]:
        name = branch["name"]
        if name == "parent":
            continue
        wire, values = physical(folders[name], branch["wire"], branch["ledger"])
        require(
            values.keys() <= extra and not (values.keys() & declared.keys()),
            "Detached branch is not additive",
        )
        require(all(rows[i] == value for i, value in values.items()), "New physical payload differs")
        require(raw_join({i: rows[i] for i in values}) == wire, "Cannot extract exact added branch")
        declared.update({i: name for i in values})
    require(set(declared) == extra, "Unexplained child ordinal")
    recovered = raw_join({i: rows[i] for i in rows if i not in extra})
    require(recovered == parent, "Removing new events does not recover the complete protected parent")
    return {
        "parent_rows": len(baseline),
        "parent_wire": fingerprint(recovered),
        "new_rows": len(extra),
        "rows": len(rows),
        "wire": fingerprint(actual),
        "ordinal_ledger": report["ledger"],
        "producer_receipts": pins,
        "parent_and_detached_wires_byte_exact": True,
        "original_source_audit": audit["source_audit"],
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest", "receipt", "source", "child"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--input", action="append", default=[])
    cli.add_argument("--evidence", action="append", default=[])
    args = cli.parse_args()
    print(
        json.dumps(
            verify(
                args.manifest,
                args.receipt,
                args.source,
                args.child,
                assignments(args.input),
                assignments(args.evidence),
            ),
            indent=2,
        )
    )
