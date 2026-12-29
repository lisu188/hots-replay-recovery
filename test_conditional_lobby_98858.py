"""Synthetic tests for the declared lobby choices and the unassigned voice word."""
from unittest import TestCase
from unittest.mock import patch

from audit_conditional_lobby_98858 import physical, roles, verify
from conditional_lobby_98858 import (ADDED, CANDIDATE, EXPANDED, MASK, READY, TARGETS, VALUES, VOICE,
                                    code, declared, encode, extend)


def fixture():
    known = [(999, 6000+i, 16, i+1) for i in range(441)]
    choices = {(999, i, s): int.from_bytes(value, "little") for (i, s), value in roles().items()}
    untouched = encode(known)
    entries = [r[:3] for r in known]+list(choices)+[VOICE]
    raw = bytearray(encode(known+[(*k, 0) for k in choices]+[(*VOICE, 0)]))
    mask = bytearray([255])*len(raw)
    # Reserve 1,297 unknown bits across the 141 test positions.
    for i in range(441, 582):
        start = 18+13*i
        free = 10 if i < 441+28 else 9
        known_mask = 0xffffffff ^ ((1<<free)-1)
        raw[start:start+4] = (choices.get(entries[i], 0) & known_mask).to_bytes(4, "little")
        mask[start:start+4] = known_mask.to_bytes(4, "little")
    return untouched, bytes(raw), bytes(mask), entries, choices


class Defaults(TestCase):
    def test_require_every_actual_and_declared_value(self):
        tables, picks, defaults, entries = {}, {}, {}, [(999, 3009, 16, code("Amm"))]
        for i in TARGETS:
            names = ("met", "umet") if i in READY else ("", "Tank", "Heal", "RAsn", "Brus", "Supp", "MAsn"
                                                        ) if i in EXPANDED else ("yes", "no")
            tab = tuple(map(code, names))
            tables[999, i] = tab
            defaults[999, i] = {tab[0]}
            picks[999, i] = (1, [tab[0]]*10, [(0, None)]*10)
            entries.extend((999, i, s, tab[0]) for s in range(1, 11))
        with patch("conditional_lobby_98858.resolve_slots", return_value={s: 10-s for s in range(1, 11)}):
            result, _ = declared(entries, tables, picks, defaults, True)
            self.assertEqual(len(result), 140)
            with self.assertRaises(ValueError):
                declared(entries, tables, picks, defaults, False)
            with self.assertRaises(ValueError):
                declared(entries, tables, picks, {**defaults, (999, 4053): {code("Tank")}}, True)
            picks[999, 4047][2][0] = (1, None)
            with self.assertRaises(ValueError):
                declared(entries, tables, picks, defaults, True)

    def test_sparse_alternative_leaves_one_full_word_position(self):
        prior, raw, mask, ids, choices = fixture()
        with self.assertRaises(ValueError):
            extend(prior, raw, mask, ids, {**choices, VOICE: 0})
        out = extend(prior, raw, mask, ids, choices)
        verify(prior, raw, mask, out)
        self.assertEqual(len(physical(out[ADDED])), 140)
        self.assertEqual(len(physical(out[CANDIDATE])), 581)
        self.assertNotIn((4034, 1), physical(out[CANDIDATE]))
        self.assertEqual(out[VALUES][-4:], raw[-4:])
        self.assertEqual(out[MASK][-4:], mask[-4:])
        self.assertNotIn((4034, 1), roles())
        self.assertEqual(len(roles()), 140)

    def test_bad_namespace_or_count(self):
        for raw in (b"", bytes(9), encode([(999, 1, 1, 1)])+bytes(1), encode([(999, 1, 1, 1)]*2)):
            with self.assertRaises(ValueError):
                physical(raw)
