import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from compose_game_inputs_98785 import assignments, decode_current, extend, fingerprint, pinned, pinned_receipt
from native_game_events import GameEvent, encode_game_events
from opening_birth_wire import target_protocol
from verify_composed_inputs_98785 import prefix, raw_join


class CompositionTests(unittest.TestCase):
    def test_public_receipt_line_endings_recover_exact_expected_bytes(self):
        lf = b'{\n  "count": 7\n}\n'
        crlf = lf.replace(b"\n", b"\r\n")
        with TemporaryDirectory() as root:
            path = Path(root) / "receipt.json"
            for checkout, original in ((lf, crlf), (crlf, lf)):
                path.write_bytes(checkout)
                self.assertEqual(pinned_receipt(path, fingerprint(original)), original)
                with self.assertRaises(ValueError):
                    pinned(path, fingerprint(original))
            path.write_bytes(lf.replace(b"7", b"8"))
            with self.assertRaises(ValueError):
                pinned_receipt(path, fingerprint(crlf))

    def test_exact_duplicates_and_conflicting_payloads(self):
        source = {4: {"sequence": 81}}
        extend(source, {4: {"sequence": 81}, 7: {"sequence": 82}})
        self.assertEqual(source, {4: {"sequence": 81}, 7: {"sequence": 82}})
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            extend(source, {4: {"sequence": 82}})

    def test_original_player_and_unique_source_order(self):
        p = target_protocol()
        wire = encode_game_events([GameEvent(0, 0, 5, ()), GameEvent(0, 1, 5, ())])
        truth = [(0, 5, 0), (0, 5, 1)]
        self.assertEqual(list(decode_current(wire, [[0, 0, 5], [1, 0, 5]], truth, p)), [0, 1])
        with self.assertRaisesRegex(ValueError, "ordinal"):
            decode_current(wire, [[0, 0, 5], [0, 0, 5]], truth, p)
        with self.assertRaisesRegex(ValueError, "identity"):
            decode_current(wire, [[0, 0, 5], [1, 0, 5]], [(0, 5, 0), (0, 5, 0)], p)

    def test_raw_join_orders_tied_clocks_and_changes_delta_width(self):
        rows = {3: (70, 5, 1, b"\x01\x05"), 2: (65, 5, 0, b"\x00\x05"), 1: (65, 5, 1, b"\x01\x05")}
        expected = encode_game_events(
            [GameEvent(65, 1, 5, ()), GameEvent(0, 0, 5, ()), GameEvent(5, 1, 5, ())]
        )
        self.assertEqual(raw_join(rows), expected)
        for value in (0, 1, 63, 64, 255, 16383, 16384, (1 << 22) - 1):
            with self.subTest(value=value):
                self.assertEqual(
                    prefix(value) + b"\x00\x05", encode_game_events([GameEvent(value, 0, 5, ())])
                )

    def test_ambiguous_directory_name(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            assignments(["points=a", "points=b"])


if __name__ == "__main__":
    unittest.main()
