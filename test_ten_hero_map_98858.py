"""Synthetic fixtures for the two-hero map and independent readback."""
from dataclasses import replace
from unittest import TestCase
from xml.etree import ElementTree as ET

import audit_ten_hero_map_98858 as verify
import build_ten_hero_map_98858 as builder
from talent_path_98785 import Choice
from ten_bomb_resources_98858 import HANDLE, HERO_HANDLE, INITIAL, replace_handle

HERO = (b'<Catalog><CHero id="Barbarian"><TalentTreeArray index="9" Talent="BarbarianBattleRage" '
        b'Tier="3" Column="3" /></CHero><CHero id="Anubarak"></CHero></Catalog>\r\n')
OLD = b'<Catalog><CEffectModifyPlayer id="Previous" /></Catalog>\r\n'


def fixture():
    files = {str(n): b"keep" for n in range(68)}
    files[builder.HERO] = HERO
    for name in (builder.ABILITY, builder.BEHAVIOR, builder.EFFECT, builder.TALENT):
        files[name] = OLD
    return files, {**files, **builder.patch(files)}


class TwoHeroes(TestCase):
    def test_only_five_members(self):
        a, b = fixture()
        self.assertEqual(len(verify.changed_content(a, b)), 5)
        self.assertEqual(a[builder.HERO], HERO)
        self.assertEqual(a[builder.EFFECT], OLD)
        self.assertIn(b'index="11" Talent="GenericTalentBurningRage"', b[builder.HERO])
        self.assertIn(b'index="9" Talent="GenericTalentFollowThrough"', b[builder.HERO])

    def test_hidden_changes_and_other_slots(self):
        a, b = fixture()
        for filename, old, bad in [
                ("3", b"keep", b"oops"),
                (builder.HERO, b'index="9"', b'index="5"'),
                (builder.HERO, b'Column="3"', b'Column="1"'),
                (builder.EFFECT, b"Previous", b"Changed"),
                (builder.EFFECT, b"ApplySlowBehavior", b"ApplySlow"),
                (builder.TALENT, b"MysticalSpear", b"AncientSpear")]:
            with self.subTest(filename=filename, field=old), self.assertRaises(ValueError):
                verify.changed_content(a, {**b, filename: b[filename].replace(old, bad)})
        with self.assertRaises(ValueError):
            verify.changed_content(a, {**b, "extra": OLD})

    def test_reject_occupied_tree_slot(self):
        for xml in (HERO.replace(b"BattleRage", b"Alternate"), HERO.replace(b'Column="3"', b'Column="2"'),
                    HERO.replace(b'Anubarak">', b'Anubarak"><TalentTreeArray index="11" />'),
                    HERO.replace(b"</CHero>", b"<TalentTierArray /></CHero>")):
            with self.assertRaises(ValueError):
                builder.two_positions(xml)

    def test_no_double_overlay(self):
        a, b = fixture()
        with self.assertRaises(ValueError):
            builder.patch(b)
        for k in (builder.EFFECT, builder.TALENT, builder.BEHAVIOR, builder.ABILITY):
            with self.assertRaises(ValueError):
                builder.patch({**a, k: b[k]})

    def test_different_representations_of_one_field(self):
        node = ET.fromstring('<A><Value value="0"/><Value value="0"/></A>')
        verify.field(node, "Value", "0")
        for idx in (0, 1):
            node[idx].set("value", "1")
            with self.assertRaises(ValueError):
                verify.field(node, "Value", "0")
            node[idx].set("value", "0")
        with self.assertRaises(ValueError):
            verify.field(node, "Missing", "0")

    def test_only_exact_substitutions_without_prerequisites(self):
        a = {str(i): [] for i in range(6)}
        b = a.copy()
        for (hero, idx), (before, after, tier, col) in verify.DELTA.items():
            a[hero] = [Choice("T", 1, 1, ())]*idx+[Choice(before, tier, col, ())]
            b[hero] = a[hero][:-1]+[Choice(after, tier, col, ())]
        verify.compare_trees(a, b)
        for change in (dict(requires=("Extra",)), dict(column=2), dict(talent="Other")):
            wrong = {**b, hero: b[hero][:-1]+[replace(b[hero][-1], **change)]}
            with self.assertRaises(ValueError):
                verify.compare_trees(a, wrong)

    def test_separate_resource_bindings(self):
        handles = [INITIAL[:8]+bytes([i])*32 for i in range(4)]+[INITIAL]
        first, second = replace_handle(handles), replace_handle(handles, HERO_HANDLE)
        self.assertEqual((handles[-1], first[-1], second[-1]), (INITIAL, HANDLE, HERO_HANDLE))
        self.assertEqual(first[:-1], second[:-1])
        self.assertEqual(HERO_HANDLE[8:].hex(), verify.PACKAGE[1])
        for bad in (INITIAL, b"", handles[1], INITIAL[:8]+b"z"*32):
            with self.assertRaises(ValueError):
                replace_handle(handles, bad)
        with self.assertRaises(ValueError):
            replace_handle(second, HANDLE)
