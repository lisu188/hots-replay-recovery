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


PARENT = {"bytes": 191583, "sha256": "b570f2c8ae512d3eab28904b2cab86f950291a86fbbb2e2923bcb48d9b376e58"}
LEDGER = {"bytes": 350079, "sha256": "a47ebe316966f4e46212284ccad91b18d8d68b88aec17d5b4c0419cf4da8396f"}


def verify(manifest, receipt, source, child, folders, evidence):
    spec = json.loads(manifest.read_bytes())
    report = json.loads(receipt.read_bytes())
    require(set(folders) == {"parent", "slam"}, "Expected only the frozen parent and detached slam issues")
    pins = producer_evidence(spec, evidence)
    audited = review(manifest, receipt, source, child, folders)
    parent_wire, old = physical(folders["parent"], PARENT, LEDGER)
    child_wire, merged = physical(child, report["wire"], report["ledger"])
    branch = report["branches"]["slam"]
    slam_wire, new = physical(folders["slam"], branch["wire"], branch["ledger"])
    require(len(old) == 21295 and set(new) == {59199,97678,97706,99520} and not (old.keys() & new.keys()), "Invalid branch population")
    require(set(merged) == old.keys() | new.keys(), "Incomplete union")
    require(raw_join({i: merged[i] for i in old}) == parent_wire, "Could not restore the frozen parent")
    require(raw_join({i: merged[i] for i in new}) == slam_wire, "Could not extract the frozen slam stream")
    modern = target_protocol()
    targets = dict(zip(new, modern.decode_replay_game_events(slam_wire), strict=True))
    historical, source_bytes = game(source, SOURCE, 41810)
    matched = 0
    for i, original in enumerate(historical.decode_replay_game_events(source_bytes)):
        if i not in targets:
            continue
        dest = targets[i]
        ability = original["m_abil"]
        require(original["_eventid"] == 27 and original["_userid"] == {"m_userId": 9}
                and ability == {"m_abilLink": 261, "m_abilCmdIndex": 0, "m_abilCmdData": None}
                and set(original["m_data"]) == {"TargetUnit"} and original["m_cmdFlags"] == 0x200100,
                "Unexpected source ability or issue shape")
        unit = original["m_data"]["TargetUnit"]
        expected_index, old_type, new_type, player = {
            59199: (48,569,324,11), 97678: (175,739,468,2),
            97706: (175,739,468,2), 99520: (8,569,324,11),
        }[i]
        index, generation = divmod(unit["m_tag"], 1 << 18)
        require((index, generation, unit["m_snapshotUnitLink"], unit["m_snapshotControlPlayerId"],
                 unit["m_snapshotUpkeepPlayerId"], unit["m_targetUnitFlags"], unit["m_timer"]) ==
                (expected_index, 1, old_type, player, player, 111, 0), "Original target binding differs")
        target = {**unit, "m_tag": index * (1 << 22) + generation, "m_snapshotUnitLink": new_type}
        expected = {**original, "m_data": {"TargetUnit": target}, "m_cmdFlags": 0x100100, "m_vector": None}
        require({k: v for k, v in dest.items() if k != "_bits"} ==
                {k: v for k, v in expected.items() if k != "_bits"}, "An unrelated target field changed")
        matched += 1
    require(matched == len(new) == report["additional_rows_vs_baseline"], "Source ordinal coverage differs")
    return {
        "parent_rows": len(old), "added_unit_issues": matched, "game_rows": len(merged),
        "parent_wire": PARENT, "added_wire": branch["wire"], "child_wire": report["wire"],
        "parent_and_detached_wires_byte_exact": True, "source_target_points_owners_and_sequences_unchanged": True,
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
