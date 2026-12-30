"""Synthetic tests of complete and partial summaries and byte-level removal."""
from collections import defaultdict
import json
from unittest import TestCase

from audit_ten_terminal_talents_98858 import separate
from clocked_objective_stats import item, stat
from encoders import encode_tracker_events
from match_end_score_98858 import DEAD, TALENTS
from match_objectives_98858 import number
from opening_birth_wire import target_protocol
from ten_terminal_talents_98858 import render
from terminal_talents_98858 import json_bytes, terminal_frame
from verify_signed_tracker import frames


MAP = b"DragonShire"
NOW = 19634
SEVEN = list("ABCDEFG")
SLOTS = {n: (f"Hero{n}", 20, "Win" if n <= 5 else "Loss") for n in range(1, 11)}


def sample(complete, passive=False):
    codec = target_protocol()
    rows = []
    for n in SLOTS:
        if not passive:
            rows.append(stat(NOW, DEAD, [item(b"PlayerID", n)], [item(b"Time", 4096*n)], None))
        if n in complete:
            rows.append(terminal_frame(n, SLOTS, MAP, SEVEN, NOW))
    wire = encode_tracker_events(rows, codec)
    index = [dict(player=number(r, "m_intData", b"PlayerID"), offset=at, length=size,
                  event=r["m_eventName"].decode()) for r, _, at, size in frames(wire, codec)]
    return wire, index


class Stage(TestCase):
    def test_partial_never_emitted(self):
        codec = target_protocol()
        wire, partial, players = render(SLOTS, defaultdict(list, {2: SEVEN[:5], 5: SEVEN}), MAP, NOW)
        self.assertEqual(players, [5])
        self.assertEqual(len(frames(wire, codec)), 1)
        withheld = json.loads(partial)
        self.assertEqual([p["player"] for p in withheld], [n for n in SLOTS if n != 5])
        self.assertEqual(withheld[1]["unresolved_tiers"], [6, 7])
        self.assertEqual(withheld[0]["assigned_tiers"], [])

    def test_overfull_or_early(self):
        for level, picks in ((19, SEVEN), (20, SEVEN+["Z"])):
            with self.subTest(level=level), self.assertRaises(ValueError):
                render({1: ("Hero1", level, "Win")}, {1: picks}, MAP, NOW)

    def test_wire_and_offsets_are_reversible(self):
        old, present = [3, 5, 6], [2, 3, 5, 6, 9, 10]
        raw, ix = sample(present)
        a, b, clean = separate(raw, ix, NOW, old, present, target_protocol())
        before, offsets = sample(old)
        self.assertEqual((a, b), (before, json_bytes(offsets)))
        self.assertEqual(clean, sample(present, True)[0])

    def test_no_reordered_or_missing_record(self):
        old, present = [3], [3, 4]
        raw, ix = sample(present)
        for offset, players, clock in ((ix[:-1], present, NOW), (ix, old, NOW), (ix, [4, 5], NOW),
                                       (ix, [3, 7], NOW), (ix, present, 1), (ix[::-1], present, NOW)):
            with self.subTest(players=players, clock=clock), self.assertRaises(ValueError):
                separate(raw, offset, clock, old, players, target_protocol())
