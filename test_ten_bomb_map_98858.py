"""The variant is valid only on the observed path through the original commands."""
from itertools import combinations_with_replacement
from types import SimpleNamespace
import unittest
from xml.etree import ElementTree as ET

from audit_ten_bomb_map_98858 import EFFECTS, cost_schedule, diff, resolve
from ten_bomb_cost_98858 import COOLDOWN, ENERGY, RESET, limits, projected, single_activation


class BombTests(unittest.TestCase):
    def test_exact_cooldown_boundary(self):
        for ticks in ([1, 160, 161, 320, 321], [3, 3, 3]):
            self.assertEqual(limits(ticks, 0), len(ticks))
        self.assertEqual(limits([1, 160, 161, 320, 321], 160), 3)
        self.assertEqual(limits([3, 3, 3], 160), 1)
        for n in range(7):
            for vals in combinations_with_replacement(range(6), n):
                for step in (0, 1, 2, 5):
                    self.assertEqual(limits(list(vals), step), cost_schedule(vals, step))
        with self.assertRaises(ValueError):
            limits([20, 15], 160)

    def test_activation_conditions(self):
        ok = dict(born=10, died=26, revived=71, uses=[25], attempts=[72, 86],
                  explicit_through_revival=[(25, 577)])
        self.assertEqual(single_activation(**ok)["attempts"], 2)
        for changes in (dict(uses=[]), dict(uses=[25, 100]), dict(died=25), dict(revived=72),
                        dict(attempts=[15, 72]), dict(explicit_through_revival=[(25, 577), (26, 570)])):
            with self.assertRaises(ValueError):
                single_activation(**{**ok, **changes})

    def test_current_order_must_be_the_same_attempt(self):
        base = dict(_userid={"m_userId": 3}, _gameloop=36, _eventid=27, m_unitGroup=None,
                    m_otherUnit=None, m_sequence=72,
                    m_abil=dict(m_abilLink=572, m_abilCmdIndex=0, m_abilCmdData=None))
        def operand(bits):
            return {"TargetUnit": dict(m_tag=5*2**bits+18, m_snapshotPoint=dict(x=1, y=2, z=3))}
        old = [dict(base, m_cmdFlags=2097408, m_data=operand(18))]
        row = dict(base, m_cmdFlags=1048832, m_vector=None, m_data=operand(22),
                   m_abil=dict(base["m_abil"], m_abilLink=387))
        order = SimpleNamespace(template=0, issue=0, target=None, key=72)
        self.assertIsNone(projected(order, 3, old, [0], [row]))
        self.assertEqual(projected(order, 3, old, [None], []), (5, 18))
        for changes in (dict(m_cmdFlags=256), dict(m_abil=base["m_abil"]), dict(m_data=operand(18)),
                        dict(_gameloop=37), dict(m_sequence=71), dict(_userid={"m_userId": 4})):
            with self.assertRaises(ValueError):
                projected(order, 3, old, [0], [dict(row, **changes)])

    def test_change_only_named_caster_fields(self):
        prefix = b"<Catalog>"
        end = b"</Catalog>\r\n"
        edit = ('<CEffectModifyPlayer id="'+RESET+'"><EffectArray index="0" Value="0"/>'
                '<EffectArray index="1" Value="0.000"/></CEffectModifyPlayer>').encode()
        before = {EFFECTS: prefix+end}
        overlay = diff(before, {EFFECTS: prefix+edit+end})
        effect = ('<Catalog><CEffectModifyPlayer id="'+RESET+'"><WhichPlayer Value="Caster"/>'
                  '<EffectArray Reference="'+ENERGY+'" Operation="Set" Value="50"/>'
                  '<EffectArray Reference="'+COOLDOWN+'" Operation="Set" Value="10"/>'
                  '</CEffectModifyPlayer></Catalog>')
        self.assertEqual(resolve(ET.fromstring(effect), overlay)["Cost[0].Vital[Energy]"], ["50", "0"])
        for a,b in (("Caster", "Target"), ("Energy", "Health"), ("Set", "Add"), ("50", "40")):
            with self.assertRaises(ValueError):
                resolve(ET.fromstring(effect.replace(a, b)), overlay)
        for raw in (edit.replace(b'index="0"', b'index="1"'), edit+edit, edit.replace(b'0.000', b'10')):
            with self.assertRaises(ValueError):
                diff(before, {EFFECTS: prefix+raw+end})


if __name__ == "__main__":
    unittest.main()
