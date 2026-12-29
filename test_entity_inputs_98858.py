"""Isolated identity, command and tag tests without user recordings."""
from types import SimpleNamespace
import unittest

from entity_controls_98858 import BEETLE, NOVA, owner_form, phase
from entity_inputs_98858 import actor, current_links


def view():
    node = SimpleNamespace(pair=(2, 2), recycle=7, alive=True)
    owner = SimpleNamespace(times={100: [4]}, states={100: [node]})
    return dict(states={(100, 7): [(4, BEETLE, 2, True)]}, gen={100: [(4, 7)]}, owners=owner, players={1: 2})


class IdentityTests(unittest.TestCase):
    def test_require_prior_generation_and_both_lifetime_views(self):
        for bits in (18, 22):
            word = (100 << bits)+7
            ctx = view()
            self.assertIsNone(phase(ctx, word, 4, bits))
            self.assertEqual(phase(ctx, word, 5, bits), (BEETLE, (2, 2), "live"))
            ctx["owners"].states[100][0].alive = False
            self.assertIsNone(phase(ctx, word, 5, bits))
            ctx["states"][100, 7].append((5, BEETLE, 2, False))
            self.assertEqual(phase(ctx, word, 6, bits)[-1], "death+1")
            ctx["gen"][100].append((6, 8))
            self.assertIsNone(phase(ctx, word, 6, bits))

    def test_distinguish_pilot_and_player(self):
        roster = set(range(1, 11))
        self.assertEqual(owner_form((1, 1), roster), "hero")
        self.assertEqual(owner_form((1, 11), roster), "pilot")
        self.assertEqual(owner_form((11, 11), roster), "11.11")
        self.assertEqual(owner_form((1, 2), roster), "1.2")
        self.assertEqual(owner_form((0, 0), roster), "0.0")

    def test_no_link_inference_from_a_click_or_mismatched_owner(self):
        entries = {"HeroNova/hero/live/27/112": [1, 1], "AnubarakBeetleSpitBeetle/hero/live/39": [5, 2],
                   "AnubarakBeetleSpitBeetle/12.12/live/27/980": [1, 1]}
        self.assertEqual(current_links({"roles": entries}), {NOVA: 112})
        entries["AnubarakBeetleSpitBeetle/hero/live/27/500"] = [5, 4]
        self.assertEqual(current_links({"roles": entries})[BEETLE], 500)
        entries["AnubarakBeetleSpitBeetle/hero/live/105/501"] = [2, 1]
        with self.assertRaises(ValueError):
            current_links({"roles": entries})

    def test_preexisting_primary_before_order_and_outside_changed_revive_window(self):
        ctx = view()
        key = (100, 7)
        ctx["states"][key][0] = (4, "HeroAnubarak", 2, True)
        row = dict(_gameloop=15, _userid=dict(m_userId=1))
        old = dict(source=[dict(m_delta=dict(m_addUnitTags=[(100 << 18)+7]))],
                   mapping=[0], rows=[dict(m_delta=dict(m_addUnitTags=[(100 << 22)+7]))])
        self.assertEqual(actor(row, 0, old, ctx, {2: key}, {}), 2)
        self.assertIsNone(actor(row, 0, old, ctx, {2: key}, {key: [(11, 20, "timer", 8, 2)]}))
        self.assertIsNone(actor(row, 0, old, ctx, {2: (100, 8)}, {}))
        self.assertIsNone(actor(row, None, old, ctx, {2: key}, {}))
        self.assertIsNone(actor(row, 0, dict(old, mapping=[None]), ctx, {2: key}, {}))
        old["rows"][0]["m_delta"]["m_addUnitTags"][0] += 1
        with self.assertRaises(ValueError):
            actor(row, 0, old, ctx, {2: key}, {})


if __name__ == "__main__":
    unittest.main()
