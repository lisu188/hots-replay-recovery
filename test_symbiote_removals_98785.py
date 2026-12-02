import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from native_game_events import GameEvent, encode_game_events
from verify_composed_inputs_98785 import fingerprint
from verify_symbiote_removals_98785 import verify


def fixture(folder, indices):
    folder.mkdir()
    ticks = (57, 65, 66, 1000)
    last = 0
    records = []
    for i in indices:
        records.append(GameEvent(ticks[i] - last, i, 5, ()))
        last = ticks[i]
    data = encode_game_events(records)
    ledger = json.dumps([[i, ticks[i], 5] for i in indices]).encode()
    (folder / "game-inputs.private.bin").write_bytes(data)
    (folder / "ordinals.private.json").write_bytes(ledger)
    return {
        "name": folder.name,
        "rows": len(indices),
        "wire": fingerprint(data),
        "ledger": fingerprint(ledger),
    }


class PhysicalBranchRemovalTests(unittest.TestCase):
    def run_case(self, overlap):
        with TemporaryDirectory() as location:
            root = Path(location)
            parent = fixture(root / "followup", [0, 3])
            release = fixture(root / "release", [1])
            stab = fixture(root / "stab", [0, 1, 2, 3] if overlap else [0, 2, 3])
            merged = fixture(root / "result", [0, 1, 2, 3])
            (root / "manifest.json").write_text(json.dumps({"inputs": [parent, release, stab]}))
            (root / "receipt.json").write_text(json.dumps(merged))
            directories = {s["name"]: root / s["name"] for s in (parent, release, stab)}
            return verify(root / "manifest.json", root / "receipt.json", root / "result", directories)

    def test_detached_release_and_full_stab(self):
        report = self.run_case(False)
        self.assertEqual(report["after_removing_stab"]["rows"], 3)
        self.assertEqual(report["after_removing_release"]["rows"], 3)
        self.assertEqual(report["parent_rows"], 2)
        self.assertTrue(report["all_three_removals_byte_exact"])

    def test_a_shared_new_ordinal_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "same new ordinal"):
            self.run_case(True)


if __name__ == "__main__":
    unittest.main()
