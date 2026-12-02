import unittest
from xml.etree import ElementTree as ET

from build_greymane_talent_map import ABILITIES, EFFECTS
from build_locust_swarm_98785 import Q, overrides
from talent_path_98785 import verify_swarm_catalogs


class SwarmCatalogTests(unittest.TestCase):
    def setUp(self):
        blank = b"<Catalog></Catalog>"
        self.files = overrides({ABILITIES:blank, EFFECTS:blank})
        self.stock = ET.fromstring(f'<Catalog><CEffectDamage id="{Q}Damage" parent="StormSpell"/></Catalog>')

    def test_existing_swarm_and_independent_cocktail_changes(self):
        extra = b'<CEffectDamage id="GreymaneGilneanCocktailDamage"><MultiplicativeModifierArray Modifier="0.8"/></CEffectDamage>'
        updated = self.files[EFFECTS].replace(b"</Catalog>",extra+b"</Catalog>")
        verify_swarm_catalogs(self.files.items(), self.stock)
        verify_swarm_catalogs({**self.files,EFFECTS:updated}.items(), self.stock)

    def test_anub_damage_healing_and_mana_changes_are_rejected(self):
        for member, old, new in ((EFFECTS,b'value="66"',b'value="67"'),
                                 (EFFECTS,b'value="18"',b'value="17"'),
                                 (ABILITIES,b'value="100"',b'value="75"')):
            with self.subTest(field=old), self.assertRaisesRegex(ValueError,"Locust Swarm"):
                self.assertEqual(self.files[member].count(old),1)
                verify_swarm_catalogs({**self.files,member:self.files[member].replace(old,new)}.items(), self.stock)

    def test_new_swarm_route_or_shared_parent_override_is_rejected(self):
        for extra in (f'<CEffectSet id="{Q}ImpactSet"/>', '<CEffectDamage id="StormSpell"/>'):
            with self.subTest(record=extra), self.assertRaisesRegex(ValueError,"Locust Swarm"):
                verify_swarm_catalogs([*self.files.items(), ("another.xml","<Catalog>"+extra+"</Catalog>")], self.stock)

    def test_missing_or_duplicate_subtree_is_rejected(self):
        with self.assertRaisesRegex(ValueError,"Locust Swarm"):
            verify_swarm_catalogs([(EFFECTS,self.files[EFFECTS])], self.stock)
        with self.assertRaisesRegex(ValueError,"Locust Swarm"):
            verify_swarm_catalogs([*self.files.items(), (EFFECTS,self.files[EFFECTS])], self.stock)


if __name__ == "__main__":
    unittest.main()
