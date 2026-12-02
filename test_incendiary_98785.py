import unittest
from xml.etree import ElementTree as ET

from build_incendiary_98785 import DAMAGE, EFFECTS, Q, T, TALENTS, VALIDATOR, replacement


class IncendiaryPatchTests(unittest.TestCase):
    def setUp(self):
        self.files = {
            EFFECTS: (f'<Catalog><CEffectDamage id="{DAMAGE}"><Amount value="59" /></CEffectDamage>'
                      f'<CEffectDamage id="{Q}SpreadDamage"><Amount value="177" /></CEffectDamage></Catalog>').encode(),
            TALENTS: b'<Catalog><CTalent id="Other" /></Catalog>'
        }

    def test_only_direct_damage_has_the_caster_talent_gate(self):
        by_id = {e.attrib["id"]:e for e in ET.fromstring(replacement(self.files)[EFFECTS])}
        bonus, = by_id[DAMAGE].findall("MultiplicativeModifierArray")
        self.assertEqual(bonus.attrib, dict(index="IncendiaryElixir", Validator=VALIDATOR, Modifier="2"))
        self.assertEqual(by_id[DAMAGE].find("Amount").get("value"), "59")
        spread = by_id[Q+"SpreadDamage"]
        self.assertEqual([e.attrib for e in spread], [{"value":"177"}])

    def test_rank_remains_and_quest_grants_are_disabled(self):
        talents = ET.fromstring(replacement(self.files)[TALENTS])
        self.assertIsNotNone(talents.find("CTalent[@id='Other']"))
        actual = talents.find(f"CTalent[@id='{T}']")
        self.assertEqual(actual.find("RankArray/BehaviorArray").attrib, dict(index="0", removed="1"))
        self.assertEqual(actual.find("AbilityModificationArray").attrib, dict(index="0", removed="1"))
        self.assertEqual(actual.find("QuestData").attrib, dict(StackBehavior="", TargetCount="0"))

    def test_refuses_double_application_or_conflicting_parent(self):
        result = replacement(self.files)
        for member in self.files:
            with self.subTest(member=member), self.assertRaises(ValueError):
                replacement({**self.files, member:result[member]})
        with self.assertRaises(ValueError):
            replacement({**self.files, EFFECTS:self.files[EFFECTS].replace(b'"59"', b'"55"')})


if __name__ == "__main__":
    unittest.main()
