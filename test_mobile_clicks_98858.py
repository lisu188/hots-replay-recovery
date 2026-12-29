"""Regression cases for clicks near unit lifetimes and tag reuse."""
from collections import Counter
import unittest

from audit_mobile_clicks_98858 import describe, lifetimes
from click_lifetimes_98858 import births, next_generation
from command_snapshot_owners import OwnerHistory
from match_selections import at, timeline
from mobile_clicks_98858 import allowed, phase


def event(kind, loop, gen=3, owner=11):
    name = {1: "Born", 2: "Died", 3: "OwnerChange", 12: "Revived"}[kind]
    return dict(_eventid=kind, _event="NNet.Replay.Tracker.SUnit"+name+"Event", _gameloop=loop,
                m_unitTagIndex=8, m_unitTagRecycle=gen, m_unitTypeName=b"WizardMinion",
                m_upkeepPlayerId=owner, m_controlPlayerId=owner)


class ClickAges(unittest.TestCase):
    def setUp(self):
        self.events = [event(1, 10), event(2, 20), event(1, 22, gen=4)]
        self.roles = {("WizardMinion", 11, age) for age in (None, 0, 1)}
        self.life = ("WizardMinion", 11, 10, 20, 22)

    def evaluate(self, loop, ends=True):
        tag = (8, 3)
        history = timeline(self.events)
        row = dict(_gameloop=loop, m_unitTag=(8 << 18) + 3)
        note = at(history[tag], loop)
        return phase(row, note, history, OwnerHistory(self.events), {(8, 3, 20)} if ends else set(),
                     births(self.events))

    def test_exact_lag_and_unchanged_generation(self):
        for tick, age, status in ((19, None, "live"), (20, 0, "death"), (21, 1, "one_later")):
            self.assertEqual(self.evaluate(tick), age)
            self.assertEqual(describe(self.life, tick, self.roles)[0], status)
        self.assertEqual(next_generation(births(self.events), (8, 3), 9), "unknown")
        self.assertEqual(next_generation(births(self.events), (8, 3), 22), "reused")
        for tick in (10, 22, 23):
            with self.assertRaises(ValueError):
                self.evaluate(tick)
            with self.assertRaises(ValueError):
                describe(self.life, tick, self.roles)

    def test_ownership_change_or_unconfirmed_death(self):
        with self.assertRaises(ValueError):
            self.evaluate(20, False)
        self.events.insert(1, event(3, 18, owner=12))
        for loop in (19, 20, 21):
            with self.assertRaises(ValueError):
                self.evaluate(loop)

    def test_witness_must_match_owner_type_and_exact_age(self):
        live = Counter({"WizardMinion/11": 1})
        deaths = Counter({"WizardMinion/11/1": 2, "WizardMinion/11/2": 1})
        for side, age, expected in ((11, None, True), (11, 0, False), (11, 1, True),
                                    (12, 1, False), (11, 2, False)):
            self.assertEqual(allowed("WizardMinion", side, age, live, deaths), expected)
        self.assertFalse(allowed("FootmanMinion", 11, 1, live, deaths))
        self.assertIsNone(describe(self.life, 21, self.roles - {("WizardMinion", 11, 1)})[0])

    def test_independent_lifetime_rejects_revival_and_ownership_changes(self):
        camps = [dict(event(1, 1, owner=15), m_unitTagIndex=i+30, m_unitTypeName=b"MercDefenderSiegeGiant")
                 for i in range(46)]
        valid = {(8, 3)}
        self.assertEqual(lifetimes(camps+self.events, valid)[8, 3], self.life)
        for extra in (event(12, 21), event(3, 21), event(2, 21), event(1, 22)):
            with self.assertRaises(ValueError):
                lifetimes(camps+self.events+[extra], valid)
