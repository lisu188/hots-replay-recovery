"""Verify the additional Sonya inputs against original TEN frames and both frozen streams."""

import argparse
import json
from pathlib import Path

from compose_game_inputs_98785 import assignments
from first_sync_game import game
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from verify_composed_inputs_98785 import physical, raw_join, require, review
from verify_symbiote_removals_98785 import producer_evidence


PARENT = {"bytes": 190249, "sha256": "7b09ddbf2c38b949a24d4499e9b38eb6bd1948b10ee77d730f2aa4dccf4ae756"}
LEDGER = {"bytes": 349123, "sha256": "26a4a05f20258e071ed58ac25ba4378011584744dd702d041bea18aa65ed9f2c"}


def verify(manifest, receipt, source, child, folders, evidence):
    spec = json.loads(manifest.read_bytes())
    report = json.loads(receipt.read_bytes())
    require(set(folders) == {"parent", "spear"}, "Expected only the frozen parent and detached spear issues")
    pins = producer_evidence(spec, evidence)
    audited = review(manifest, receipt, source, child, folders)
    parent_wire, old = physical(folders["parent"], PARENT, LEDGER)
    child_wire, merged = physical(child, report["wire"], report["ledger"])
    branch = report["branches"]["spear"]
    spear_wire, new = physical(folders["spear"], branch["wire"], branch["ledger"])
    require(len(old) == 21237 and 0 < len(new) <= 58 and not (old.keys() & new.keys()), "Invalid branch population")
    require(set(merged) == old.keys() | new.keys(), "Incomplete union")
    require(raw_join({i: merged[i] for i in old}) == parent_wire, "Could not restore the frozen parent")
    require(raw_join({i: merged[i] for i in new}) == spear_wire, "Could not extract the frozen spear stream")
    modern = target_protocol()
    targets = dict(zip(new, modern.decode_replay_game_events(spear_wire), strict=True))
    historical, source_bytes = game(source, SOURCE, 41810)
    matched = 0
    for i, original in enumerate(historical.decode_replay_game_events(source_bytes)):
        if i not in targets:
            continue
        dest = targets[i]
        ability = original["m_abil"]
        require(original["_eventid"] == 27 and original["_userid"] == {"m_userId": 9}
                and ability == {"m_abilLink": 148, "m_abilCmdIndex": 0, "m_abilCmdData": None}
                and set(original["m_data"]) == {"TargetPoint"} and original["m_cmdFlags"] == 0x200100,
                "Unexpected source ability or issue shape")
        expected = {**original, "m_abil": {**ability, "m_abilLink": 258}, "m_cmdFlags": 0x100100, "m_vector": None}
        require({k: v for k, v in dest.items() if k != "_bits"} ==
                {k: v for k, v in expected.items() if k != "_bits"}, "An unrelated target field changed")
        matched += 1
    require(matched == len(new) == report["additional_rows_vs_baseline"], "Source ordinal coverage differs")
    return {
        "parent_rows": len(old), "added_point_issues": matched, "game_rows": len(merged),
        "parent_wire": PARENT, "added_wire": branch["wire"], "child_wire": report["wire"],
        "parent_and_detached_wires_byte_exact": True, "source_points_and_sequences_unchanged": True,
        "producer_receipts": pins, "original_source_audit": audited["source_audit"],
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest", "receipt", "source", "child"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--input", action="append", default=[])
    cli.add_argument("--evidence", action="append", default=[])
    args = cli.parse_args()
    print(json.dumps(verify(args.manifest, args.receipt, args.source, args.child,
                            assignments(args.input), assignments(args.evidence)), indent=2))
