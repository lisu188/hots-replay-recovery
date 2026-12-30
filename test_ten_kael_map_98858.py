"""Synthetic negative checks on the Kael'thas derivative and original item command path."""
from copy import deepcopy
from unittest import TestCase
from xml.etree import ElementTree as ET

from audit_ten_kael_map_98858 import content, trees
from build_ten_kael_map_98858 import ABILITY, EFFECT, FOLDER, HERO, TALENT, VALIDATOR, patches
from talent_path_98785 import Choice
from ten_kael_data_98858 import CRUSH, FURY, LIVING, MARK, POWER, SLOTS, VICTIM
from ten_kael_trace_98858 import ORDERS, item_attempts


def source():
    game = [dict(_eventid=12, _userid={"m_userId": 1})]*104257
    for i, t, s in zip(ORDERS, (16849, 16851, 18384, 19352), (2126, 2127, 2202, 2371), strict=True):
        if i == 90171:
            r = dict(_eventid=103, m_state=2)
        else:
            r = dict(_eventid=27, m_cmdFlags=1048832, m_otherUnit=2883659, m_data={"None": None},
                     m_abil=dict(m_abilLink=365, m_abilCmdIndex=3, m_abilCmdData=None))
        game[i] = dict(r, _gameloop=t, m_sequence=s, _userid={"m_userId": 3})
    tracker = [dict(_eventid=1, m_unitTagIndex=11, m_unitTagRecycle=75, m_controlPlayerId=4,
                    m_unitTypeName=b"TalentArcanePower", _gameloop=15549)]
    return game, tracker, dict(player=4, loop=15548, talent=POWER)


def fixture():
    labels = "Hero Abil Behavior Talent Validator Effect Unit".split()
    before = {FOLDER+k+"Data.xml": b'<Catalog>\r\n<CToken id="Previous"/>\r\n</Catalog>\r\n' for k in labels}
    before.update({str(n): b"unchanged" for n in range(66)})
    return before, {**before, **patches(before)}


def rosters():
    original = {"Hero"+str(n): (Choice("Other", 1, 1, ()),)*n for n in (19, 20, 21, 22, 23, 24, 27)}
    a, b = [], []
    for i in range(21):
        level, col, old, target = SLOTS.get(i, (i//3+1, 1, f"Keep{i}", f"Keep{i}"))
        a.append(Choice(old, level, col, ()))
        b.append(Choice(target, level, col, ()))
    return {**original, "HeroKaelthas": a}, {**original, "HeroKaelthas": b}


class Kael(TestCase):
    def test_confirm_press_and_repeat_only(self):
        action, item = item_attempts(*source(), set())
        self.assertEqual(list(action.values()), [90155, 90155, 99589, 103405])
        self.assertIsNone(item["successful_casts"])
        self.assertEqual(item["intervals"], [2, 1533, 968])

    def test_cannot_invent_a_cast(self):
        for kind in ("repeat", "ability", "tag", "player", "sequence", "birth", "other", "expired"):
            g, tr, last = source()
            if kind == "repeat":
                g[90171]["m_state"] = 1
            elif kind == "ability":
                g[99589]["m_abil"]["m_abilCmdIndex"] = 4
            elif kind == "tag":
                tr[0]["m_unitTagRecycle"] -= 1
            elif kind == "player":
                g[103405]["_userid"]["m_userId"] = 6
            elif kind == "sequence":
                g[90171]["m_sequence"] -= 1
            elif kind == "birth":
                last["loop"] -= 1
            elif kind == "other":
                g[90169] = dict(g[90155], m_otherUnit=None)
            else:
                tr.append(dict(_eventid=2, m_unitTagIndex=11, m_unitTagRecycle=75))
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                item_attempts(g, tr, last, set())

    def test_cost_is_a_singleton(self):
        _, revised = fixture()
        unit = ET.fromstring(revised[ABILITY]).find("CAbilEffectTarget[@id='KaelthasGravityLapse']")
        pay, = unit.findall("Cost")
        self.assertEqual(pay.attrib, {})
        self.assertIsNone(pay.find("Cost"))
        self.assertEqual(pay.find("Vital[@index='Energy']").get("value"), "85")
        self.assertEqual(pay.find("Cooldown").get("TimeUse"), "13")

    def test_map_scope(self):
        old, revised = fixture()
        self.assertEqual(len(content(old, revised)), 7)
        for k, variant in (("9", b"changed"), (ABILITY, old[ABILITY]), (HERO, revised[HERO].replace(
                b"Previous", b"Changed")), (EFFECT, revised[EFFECT].replace(b"TENApplyGravityCrush", b"Missing"))):
            with self.subTest(k=k), self.assertRaises(ValueError):
                content(old, {**revised, k: variant})

    def test_tree_slots_and_prerequisites(self):
        a, b = rosters()
        trees(a, b)
        for i in (0, 7, 15, 20):
            other = deepcopy(b)
            c = other["HeroKaelthas"][i]
            other["HeroKaelthas"][i] = Choice(c.talent, c.tier, c.column, ("Additional",))
            with self.assertRaises(ValueError):
                trees(a, other)
        b["Hero19"] = ()
        with self.assertRaises(ValueError):
            trees(a, b)

    def test_ownership_and_removed_damage(self):
        _, revised = fixture()
        v = ET.fromstring(revised[VALIDATOR])
        self.assertEqual(v.find(f"./*[@id='{VICTIM}']/RequireOriginPlayer").get("Value"), "Caster")
        changed = ET.fromstring(revised[EFFECT])
        names = [e.get("id") for e in changed if e.find(f"MultiplicativeModifierArray[@index='{MARK}']") is not None]
        self.assertEqual(len(names), 9)
        self.assertTrue(all("Phoenix" not in name for name in names))
        for name in LIVING:
            hit = changed.find(f"CEffectDamage[@id='{name}']")
            self.assertEqual(hit.find("MultiplicativeModifierArray").get("removed"), "1")
            self.assertEqual(hit.find(f"MultiplicativeModifierArray[@index='{MARK}']").get("Validator"), VICTIM)
        self.assertEqual(ET.fromstring(revised[TALENT]).find("CTalent").get("id"), CRUSH)
        self.assertEqual([row.get("Talent") for row in ET.fromstring(revised[HERO]).findall("./CHero/TalentTreeArray")],
                         [CRUSH, FURY, POWER])
