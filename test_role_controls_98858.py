"""Exercise ownership and selection boundaries with small synthetic histories."""
from types import SimpleNamespace
from unittest import TestCase

from command_snapshot_owners import Ownership
from role_controls_98858 import (ABA, DRAGON, SYM, classify, owner_at, pilot_selections, symbiote_pairs)


def bank(t, tags, link, mask, priority=9, user=0):
    group = dict(m_unitLink=link, m_subgroupPriority=priority, m_intraSubgroupPriority=1, m_count=1)
    delta = dict(m_addSubgroups=[group] if tags else [], m_addUnitTags=tags, m_subgroupIndex=0, m_removeMask=mask)
    return t, dict(_gameloop=t, _userid=dict(m_userId=user), m_controlGroupId=10, m_delta=delta), t-1, b""


def driver(bits):
    tag = 7, 42
    pilot = 3
    costs = (3, 11) if bits == 22 else (3, 3)
    actor = SimpleNamespace(activated=20, pilot=pilot, team=1)
    stage = {tag: [(1, DRAGON, 0, True), (18, DRAGON, 11, True), (20, DRAGON, pilot, True)]}
    history = SimpleNamespace(times={7: [1, 18, 20]}, states={7: [Ownership(42, p) for p in ((0, 0), (11, 11), costs)]})
    first = bank(22, [(7 << bits)+42], 29 if bits == 22 else 67, {"ZeroIndices": []}, 14)
    return dict(bits=bits, cycles={tag: actor}, players={0: pilot}, gen={7: [(1, 42)]}, states=stage,
                selections=[first], owners=history)


def pair():
    history = SimpleNamespace(times={4: [7, 10]}, states={4: [Ownership(9, (2, 2)), Ownership(9, (2, 2), False)]})
    stage = {(6, 1): [(2, ABA, 2, True)], (4, 9): [(7, SYM, 2, True), (10, SYM, 2, False)]}
    rows = [bank(4, [(6 << 22)+1], 493, {"None": None}, 1),
            bank(8, [(4 << 22)+9], 438, {"None": None}),
            bank(11, [], None, {"Mask": (1, 1)})]
    return dict(bits=22, players={0: 2}, gen={4: [(7, 9)]}, states=stage, selections=rows,
                owners=history, interrupt=[])


class ControlTest(TestCase):
    def test_driver_moves_only_one_owner_field(self):
        for bits, cost in ((18, 3), (22, 11)):
            d = driver(bits)
            self.assertEqual(pilot_selections(d), ({(7, 42): (22, 2)}, 0))
            self.assertEqual(classify(d, (7, 42), 16)[2], (0, 0))
            self.assertEqual(classify(d, (7, 42), 19)[2], (11, 11))
            self.assertEqual(classify(d, (7, 42), 21)[2], (3, cost))
            d["owners"].states[7][-1] = Ownership(42, (3, 12))
            with self.assertRaises(ValueError):
                classify(d, (7, 42), 21)

    def test_controller_observation_and_generation(self):
        d = driver(22)
        other = bank(22, [(7 << 22)+42], 29, {"None": None}, 14, user=6)
        d["selections"].append(other)
        self.assertEqual(pilot_selections(d)[1], 1)
        d["selections"].pop(0)
        with self.assertRaises(ValueError):
            pilot_selections(d)
        d["gen"][7].append((21, 43))
        with self.assertRaises(ValueError):
            owner_at(d, (7, 42), 22)

    def test_paired_return(self):
        d = pair()
        self.assertEqual(symbiote_pairs(d), [(8, 11, 1, 1, 1, "current")])
        for patch in ({"m_removeMask": {"Mask": (2, 2)}}, {"m_subgroupIndex": 1}):
            d = pair()
            d["selections"][-1][1]["m_delta"].update(patch)
            with self.assertRaises(ValueError):
                symbiote_pairs(d)
        d = pair()
        d["interrupt"].append((9, 9, 0, 29))
        with self.assertRaises(ValueError):
            symbiote_pairs(d)
