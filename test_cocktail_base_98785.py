import unittest
from xml.etree import ElementTree as ET

from build_cocktail_base_98785 import ABILITIES, EFFECTS, Q, replacement


class CocktailPatchTests(unittest.TestCase):
    def setUp(self):
        self.ability=(f'<Catalog>\r\n<CAbilEffectTarget id="{Q}"><Cost><Cooldown TimeUse="8" /></Cost>'
                      '</CAbilEffectTarget>\r\n</Catalog>\r\n').encode()
        self.other=b'<CEffectDamage id="Unrelated"><Amount value="9" /></CEffectDamage>'
        self.files={ABILITIES:self.ability,EFFECTS:b'<Catalog>'+self.other+b'</Catalog>\r\n'}

    def test_only_three_scalar_values_added(self):
        result=replacement(self.files)
        self.assertEqual(self.files[ABILITIES],self.ability)
        self.assertEqual(result[ABILITIES].replace(b'<Vital index="Energy" value="70" />',b''),self.ability)
        self.assertIn(self.other,result[EFFECTS])
        effects=ET.fromstring(result[EFFECTS])
        self.assertEqual([(node.get("id"),node.find("Amount").get("value")) for node in effects],
                         [("Unrelated","9"),(Q+"Damage","59"),(Q+"SpreadDamage","177")])

    def test_refuses_a_second_cost_or_damage_override(self):
        changed=replacement(self.files)
        for member in changed:
            with self.subTest(member=member),self.assertRaises(ValueError):
                replacement({**self.files,member:changed[member]})

    def test_refuses_an_existing_hero_scaling_override(self):
        self.files[r"Base.StormData\GameData\HeroData.xml"]=(
            b'<Catalog><CHero id="Greymane"><LevelScalingArray index="1" /></CHero></Catalog>')
        with self.assertRaises(ValueError):
            replacement(self.files)


if __name__=="__main__":
    unittest.main()
