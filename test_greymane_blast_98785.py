import unittest
from xml.etree import ElementTree as ET

from build_greymane_blast_98785 import (
    BUFF, BUTTONS, Choice, DAMAGE, EFFECTS, ELIXIR, ENGLISH, FACE, HERO, OWNS, READY, T, TALENTS, VALIDATORS, edits,
)


class ConcentratedBlastTests(unittest.TestCase):
    def setUp(self):
        sizes = (3,3,3,2,3,3,4)
        self.native = [Choice(f"Talent{tier}_{col}",tier,col,("Required",) if tier==7 and col==1 else ())
                       for tier,count in enumerate(sizes,1) for col in range(1,count+1)]
        self.previous = self.native[:6]+[Choice("Draught",2,4,())]+self.native[6:]
        self.record = dict(name="Concentrated Blast", description="documented tooltip", icon="icon.dds")
        self.files = {key:b"<Catalog></Catalog>" for key in (BUTTONS,TALENTS,VALIDATORS)}
        self.files[HERO] = b'<Catalog><CHero id="Greymane"><TalentTreeArray index="1" Talent="Example" /></CHero></Catalog>'
        self.files[ENGLISH] = b"Original=Yes\r\n"
        self.files[EFFECTS] = (f'<Catalog><CEffectDamage id="{DAMAGE[0]}"><Amount value="59" />'
            f'<MultiplicativeModifierArray index="IncendiaryElixir" Validator="{ELIXIR}" Modifier="2" />'
            f'</CEffectDamage><CEffectDamage id="{DAMAGE[1]}"><Amount value="177" /></CEffectDamage></Catalog>').encode()

    def test_damage_requires_two_caster_conditions_and_preserves_existing_modifier(self):
        out = edits(self.files,self.record,self.native,self.previous)
        gates = ET.fromstring(out[VALIDATORS])
        selected = gates.find(f"CValidatorPlayerTalent[@id='{OWNS}']")
        self.assertEqual(selected.find("WhichPlayer").get("Value"),"Caster")
        self.assertEqual(selected.find("Value").get("value"),T)
        both = gates.find(f"CValidatorCombine[@id='{READY}']")
        self.assertEqual(both.find("Type").get("value"),"And")
        self.assertEqual([n.get("value") for n in both.findall("CombineArray")],[OWNS,BUFF])
        effects = ET.fromstring(out[EFFECTS])
        for id_ in DAMAGE:
            row = effects.find(f"CEffectDamage[@id='{id_}']/MultiplicativeModifierArray[@index='ConcentratedBlast']")
            self.assertEqual((row.get("Validator"),row.get("Modifier")),(READY,"0.8"))
        self.assertEqual(effects.find(f"CEffectDamage[@id='{DAMAGE[0]}']/MultiplicativeModifierArray").get("Modifier"),"2")
        self.assertIn(f"Button/Name/{FACE}=Concentrated Blast".encode(),out[ENGLISH])

    def test_insertion_uses_native_order_and_moves_heroic_prerequisite(self):
        out = edits(self.files,self.record,self.native,self.previous)
        tree = ET.fromstring(out[HERO]).find("CHero")
        self.assertEqual(tree.find("TalentTreeArray[@index='15']").get("Talent"),T)
        self.assertEqual(tree.find("TalentTreeArray[@index='16']").get("Column"),"2")
        self.assertEqual(tree.find("TalentTreeArray[@index='19']/PrerequisiteTalentArray").get("value"),"Required")
        self.assertEqual(tree.find("TalentTreeArray[@index='17']/PrerequisiteTalentArray").get("removed"),"1")

    def test_unexpected_primary_or_existing_gate_rejected(self):
        for key,dirty in ((EFFECTS,self.files[EFFECTS].replace(b'Modifier="2"',b'Modifier="3"')),
                          (VALIDATORS,f'<Catalog><CValidatorCombine id="{READY}" /></Catalog>'.encode())):
            with self.subTest(key=key),self.assertRaises(ValueError):
                edits({**self.files,key:dirty},self.record,self.native,self.previous)


if __name__ == "__main__":
    unittest.main()
