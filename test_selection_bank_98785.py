import unittest

from literal_inputs_98785 import CURRENT, ROOT_KEY
from match_selections import plan
from opening_birth_wire import target_protocol
from selection_lifetime_pairs_98785 import build_pair


class SelectionBankTests(unittest.TestCase):
    def test_attachment_position_uses_both_generations_in_numeric_order(self):
        protocol = target_protocol()
        hero = (180 << 22) | 2
        for generation, width in ((1, 1), (3, 2)):
            attachment = (180 << 22) | generation
            addition, removal = build_pair(hero, attachment, 438, 4, 7, 9, protocol, CURRENT)
            add, = protocol.decode_replay_game_events(addition)
            drop, = protocol.decode_replay_game_events(removal)
            self.assertEqual(add["m_delta"]["m_addUnitTags"], [attachment])
            self.assertEqual(drop["m_delta"]["m_removeMask"], {"Mask": (width, 1 << (width - 1))})
            self.assertEqual((add["_gameloop"], drop["_gameloop"]), (7, 9))
        with self.assertRaises(ValueError):
            build_pair(hero, hero, 438, 4, 7, 9, protocol, CURRENT)

    def test_current_plan_rejects_mixed_build_or_wrong_root_before_reading_source(self):
        for cohort in ([], [{"build": 98348, "content_root": ROOT_KEY}],
                       [{"build": CURRENT, "content_root": ""}]):
            with self.subTest(cohort=cohort), self.assertRaisesRegex(ValueError, "content root"):
                plan(None, None, None, None, cohort, CURRENT)
