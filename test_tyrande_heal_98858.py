"""Regression cases for the allied role and the missing empty-target command mode."""
from collections import Counter
import json
from pathlib import Path
from unittest import TestCase

from audit_tyrande_heal_98858 import identify, STOCK
from tyrande_heal_98858 import confirm, ordinary
from tyrande_heal_controls_98858 import actor, classify, summarize, translate, SOURCE


def fixture():
    here = Path(__file__).parent
    name = "tyrande-heal-controls-98858.json"
    return json.loads(((here/"observations"/name) if (here/"observations").is_dir() else here/name).read_bytes())


class HealTests(TestCase):
    def test_exact_shape(self):
        row = dict(m_data={"TargetUnit":{}}, m_cmdFlags=256,
                   m_abil=dict(m_abilLink=351, m_abilCmdData=None, m_abilCmdIndex=0))
        self.assertTrue(ordinary(row))
        for change in (dict(m_cmdFlags=0x200100), dict(m_vector={}), dict(m_otherUnit=7),
                       dict(m_abil=dict(row["m_abil"], m_abilLink=115)),
                       dict(m_abil=dict(row["m_abil"], m_abilCmdIndex=1)), dict(m_data={"None":None})):
            self.assertFalse(ordinary(dict(row, **change)))

    def test_ally_only_alternate_and_mark(self):
        counts = Counter({(674,"ally"):127, (674,"self"):11, (669,"ally"):17, (668,"enemy"):27})
        self.assertEqual(identify(counts, True), 674)
        counts[669, "self"] += 1
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            identify(counts, True)
        counts[669,"self"] = 0
        counts[674,"enemy"] += 1
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            identify(counts, True)

    def test_selection_owner_and_lifetime(self):
        row = {"_userid":{"m_userId":7}, "_gameloop":29}
        states = {(13,1):[(12,"HeroTyrande",8,True), (29,"HeroTyrande",8,False)]}
        selected = {7:{13*2**22+1}}
        self.assertIsNone(actor(row, selected, states, {7:8}, 22))
        row["_gameloop"] = 28
        self.assertEqual(actor(row, selected, states, {7:8}, 22), (13,1))
        self.assertIsNone(actor(row, selected, states, {7:4}, 22))
        self.assertIsNone(actor(row, selected, states, {7:8}, 18))
        self.assertIsNone(actor(row, {7:None}, states, {7:8}, 22))

    def test_empty_is_not_explicit_self(self):
        self.assertEqual(classify({"m_data":{"None":None}}, None, None, None, None, None, 18), "empty")
        self.assertEqual(translate("None", 0x80100), 0x40100)
        self.assertEqual(translate("None", 0x280100), 0x140100)
        self.assertEqual(translate("TargetUnit", 0x100), 0x100)
        for tag, flags in (("TargetUnit",0x80100), ("None",0x100), ("TargetPoint",0x100), ("None",-1)):
            with self.assertRaises(ValueError):
                translate(tag,flags)

    def test_physical_is_not_selected(self):
        data = fixture()
        self.assertEqual(confirm(data), (127,11))
        self.assertEqual(data["cases"][STOCK]["physical"]["TargetUnit/256"], 140)
        data["cases"][STOCK]["unselected"].clear()
        with self.assertRaisesRegex(ValueError, "physical totals"):
            summarize(data["cases"])

    def test_prior_build_does_not_confirm_empty_mode(self):
        data = fixture()
        row, = [v for v in data["comparisons"] if v["original"] == 7]
        self.assertEqual((row["previous"],row["current"]), (18,0))
        row["current"] = 1
        with self.assertRaisesRegex(ValueError,"Altered totals"):
            confirm(data)

    def test_distinct_game_members(self):
        cases = fixture()["cases"]
        cases[STOCK]["game_sha256"] = cases[SOURCE]["game_sha256"]
        with self.assertRaisesRegex(ValueError, "control set"):
            summarize(cases)

    def test_remove_all_selected_ordinary_rows(self):
        data = fixture()
        case = data["cases"][STOCK]
        case["unselected"]["TargetUnit/256"] += case["selected"].pop("allied_hero/256")
        with self.assertRaises(ValueError):
            confirm(data)
