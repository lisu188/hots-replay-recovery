import unittest
from xml.etree import ElementTree as ET

from build_locust_swarm_98785 import ABILITIES, EFFECTS, Q, overrides


class LocustSwarmTests(unittest.TestCase):
    def setUp(self):
        self.files={ABILITIES:b"<Catalog><Other /></Catalog>",EFFECTS:b"<Catalog><Other /></Catalog>"}

    def test_only_cast_energy_and_two_impact_fields(self):
        edited=overrides(self.files)
        ability=ET.fromstring(edited[ABILITIES])
        effects=ET.fromstring(edited[EFFECTS])
        self.assertEqual([(n.tag,n.get("id")) for n in ability],[("Other",None),("CAbilEffectInstant",Q)])
        self.assertEqual(ability[1][0][0].attrib,{"index":"Energy","value":"100"})
        self.assertEqual([(n.tag,n.get("id")) for n in effects],[
            ("Other",None),("CEffectDamage",Q+"Damage"),("CEffectCreateHealer",Q+"Heal")])
        self.assertEqual([(n[0].tag,n[0].attrib) for n in list(effects)[1:]],[
            ("Amount",{"value":"66"}),("RechargeVitalRate",{"value":"18"})])

    def test_existing_swarm_override_rejected(self):
        for member,data in overrides(self.files).items():
            with self.subTest(member=member),self.assertRaises(ValueError):
                overrides({**self.files,member:data})


if __name__=="__main__":
    unittest.main()
