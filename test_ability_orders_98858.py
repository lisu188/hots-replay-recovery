"""Synthetic catalogs, recordings and one synthetic match. No recording or private file is needed."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import unittest
from xml.etree import ElementTree

import ability_numbers_98858 as numbers
import ability_orders_98858 as stage
import ability_use_98858 as use
import audit_ability_orders_98858 as audit
import audit_unit_orders_98858 as rows_audit
import unit_orders_98858 as unit_stage
from match_selections import timeline
from test_fire_records_98858 import CAST, event, order, point, state, update
from test_unit_orders_98858 import NEW, SITUATIONS, SLOTS, TIMES, case, pick, projection, tag, tracker, unit

HELD, SELF, QUICK = 0x100100, 0x80100, 0x200100
SHARED = """<Catalog>
  <CAbilEffectInstant default="1"><CmdButtonArray index="Execute"><Flags index="Continuous" value="1"/></CmdButtonArray></CAbilEffectInstant>
  <CAbilMove id="move"/><CAbilEffectInstant id="Rewind"/>
  <CAbilEffectInstant id="Mount"><CmdButtonArray index="Execute"><Flags index="Continuous" value="0"/></CmdButtonArray></CAbilEffectInstant>
  <CUnit id="Dragon"><AbilArray Link="Breath"/><AbilArray Link="Bite"/></CUnit><CActorAction id="NotCounted" abil="Ghost"/>
  <CEffectModifyPlayer id="Give"><EffectArray Reference="Abil,Later,Cost"/><EffectArray Reference="Unit,Ghost,Cost"/></CEffectModifyPlayer>
</Catalog>"""
NOVA = """<Catalog><CUnit id="HeroNova"><CardLayouts><LayoutButtons AbilCmd="Decoy,Execute"/></CardLayouts></CUnit>
  <CAbilEffectTarget id="Snipe"/><CAbilEffectTarget id="Decoy"/><CAbilEffectTarget id="Triple"/><CAbilEffectInstant id="Cloak" parent="Mount"/>
  <CTalent id="TalentTriple"><Active value="1"/><Abil value="Triple"/></CTalent><CTalent id="Passive"><Abil value="Snipe"/></CTalent>
  <CTalent id="TalentCloak"><Active value="1"/><Abil value="Cloak"/></CTalent>
  <CTalent id="Retired"><Active value="1"/><Abil value="Triple"/><Abil value="Decoy"/></CTalent>
  <CHero id="Nova"><TalentTreeArray Talent="TalentTriple" Tier="4"/><TalentTreeArray Talent="Passive"/><TalentTreeArray Talent="TalentCloak"/>
  </CHero></Catalog>"""
TYRANDE = """<Catalog><CUnit id="HeroTyrande"/><CAbilEffectInstant id="Stalk"/><CAbilEffectTarget id="Light" parent="LightBase"/></Catalog>"""
ORDER = ["move", "Rewind", "Mount", "Breath", "Bite", "Later", "Decoy", "Snipe", "Triple", "Cloak", "Stalk", "Light", "LightBase"]


def files(shared=SHARED, nova=NOVA, tyrande=TYRANDE):
    return [(path, ElementTree.fromstring(text)) for path, text in (
        ("mods/x/gamedata/abildata.xml", shared), ("mods/x/gamedata/heroes/novadata/a.xml", nova),
        ("mods/x/gamedata/heroes/tyrandedata/a.xml", tyrande))]


def seen(forms, heroes, talents=()):
    return dict(forms=dict.fromkeys(forms.split(), [9, 5]), heroes=dict.fromkeys(heroes.split(), 2), talents=list(talents))


# The real numbers in this example: a distance of 5, and of 6 from Snipe on.
USES = {5: seen("TargetPoint/0x100100", "HeroNova HeroTyrande"), 6: seen("None/0x80100", "HeroNova HeroTyrande"),
        7: seen("None/0x100", "HeroNova HeroTyrande"), 13: seen("TargetPoint/0x100", "HeroNova HeroAbathur"),
        14: seen("TargetUnit/0x100100", "HeroNova", ["TalentTriple", "Other"]), 15: seen("None/0x100", "HeroNova", ["TalentCloak"]),
        16: seen("None/0x80100 None/0x102", "HeroTyrande"), 17: seen("TargetUnit/0x100 None/0x140100", "HeroTyrande")}


class Numbers(unittest.TestCase):
    def setUp(self):
        self.names, self.facts = numbers.count(files()), numbers.Catalogs(files())

    def test_first_mentions_are_counted(self):
        self.assertEqual(self.names, ORDER)
        self.assertEqual(self.facts.unlocks, {"Triple": {"TalentTriple"}, "Cloak": {"TalentCloak"}})

    def test_flags(self):
        for old, new in audit.FLAGS.items():
            self.assertEqual(numbers.current_flags(old), new)
        with self.assertRaisesRegex(ValueError, "Unknown flag"):
            numbers.current_flags(0x8100)

    def test_the_button_says_whether_an_order_is_held(self):
        self.assertEqual({name for name in ORDER if self.facts.held(name)}, {"Rewind", "Stalk"})
        self.assertFalse(self.facts.held("Cloak"))  # inherited from Mount

    def test_an_ability_must_fit_its_uses(self):
        for name, one, fits in (
                ("Snipe", seen("TargetPoint/0x100", "HeroNova"), True), ("Snipe", seen("TargetPoint/0x100", "HeroTyrande"), False),
                ("Snipe", seen("TargetPoint/0x100", "HeroNova HeroAbathur"), True), ("Snipe", seen("None/0x100", "HeroNova"), False),
                ("Snipe", seen("None/0x40100", "HeroNova"), True), ("Snipe", seen("TargetPoint/0x80100", "HeroNova"), False),
                ("Stalk", seen("None/0x80100", "HeroTyrande"), True), ("Stalk", seen("None/0x100", "HeroTyrande"), False),
                ("Stalk", seen("None/0x102", "HeroTyrande"), True), ("Stalk", seen("TargetUnit/0x80100", "HeroTyrande"), False),
                ("Rewind", seen("None/0x80100", "HeroNova HeroTyrande"), True), ("Mount", seen("None/0x100", "HeroNova"), True),
                ("Triple", seen("TargetUnit/0x100", "HeroNova", ["TalentTriple"]), True), ("Triple", seen("TargetUnit/0x100", "HeroNova", ["Passive"]), False),
                ("Breath", seen("None/0x100", "HeroNova"), False), ("CAbilEffectInstant", seen("None/0x80100", "HeroNova"), False),
                ("move", seen("TargetPoint/0x100100", "HeroNova"), True)):
            with self.subTest(name=name, use=one):
                self.assertEqual(self.facts.fits(name, one), fits)

    def test_the_last_entry_counts(self):
        late = numbers.Catalogs(files(tyrande=TYRANDE.replace('<CAbilEffectInstant id="Stalk"/>', '<CAbilEffectTarget id="Rewind"/>')))
        self.assertTrue(late.fits("Rewind", seen("TargetPoint/0x100", "HeroTyrande")))
        self.assertFalse(late.fits("Rewind", seen("TargetPoint/0x100", "HeroNova")))

    def test_ranges_have_one_distance(self):
        found = numbers.ranges(self.names, USES, self.facts)
        self.assertEqual([(part["first"], part["last"], part["distance"], part["recorded_numbers"]) for part in found], [(5, 7, 5, 3), (13, 17, 6, 5)])
        self.assertEqual([part["unlocked_by_a_talent"] for part in found], [0, 2])
        with self.assertRaisesRegex(ValueError, "More than one distance"):
            numbers.ranges(self.names, {13: USES[13]}, self.facts)
        with self.assertRaisesRegex(ValueError, "No ability fits"):
            numbers.ranges(self.names[1:], {17: seen("TargetUnit/0x80100", "HeroTyrande")}, self.facts)

    def test_a_number_is_placed_between_its_neighbours(self):
        found = numbers.ranges(self.names, USES, self.facts)
        self.assertEqual(numbers.place("Triple", self.names, found, USES),
                         dict(number=14, recorded=True, between={"13": "Snipe", "15": "Cloak"}))
        fewer = {k: v for k, v in USES.items() if k != 15}
        self.assertEqual(numbers.place("Cloak", self.names, numbers.ranges(self.names, fewer, self.facts), fewer),
                         dict(number=15, recorded=False, between={"14": "Triple", "16": "Stalk"}))
        with self.assertRaises(ValueError):  # the distance changes here
            numbers.place("Later", self.names, found, USES)

    def test_another_build(self):
        nova = {k + 3: one for k, one in USES.items() if one["heroes"].keys() == {"HeroNova"}}
        found = numbers.elsewhere(self.names, nova | {90: USES[17]}, "HeroNova", self.facts)
        self.assertEqual((found["distance"], found["numbers"]), (9, {"Triple": 17, "Cloak": 18}))
        with self.assertRaisesRegex(ValueError, "stays unexplained"):
            numbers.elsewhere(self.names, {15: seen("TargetPoint/0x100", "HeroNova"), 16: seen("None/0x100", "HeroNova"),
                                           17: USES[15]}, "HeroNova", self.facts)
        with self.assertRaisesRegex(ValueError, "Two distances"):
            numbers.elsewhere(self.names, {15: seen("TargetPoint/0x100", "HeroNova")}, "HeroNova", self.facts)

    def test_commands_of_one_number_are_joined(self):
        found = numbers.merge({"9/0": seen("None/0x100", "HeroNova", ["A", "B"]), "9/1": seen("None/0x102", "HeroTyrande", ["B"]),
                               "Rewind/3": seen("None/0x100", "HeroNova"), "708/0": seen("None/0x100", "HeroNova")})
        self.assertEqual(found, {9: dict(forms={"None/0x100": [9, 5], "None/0x102": [9, 5]}, heroes={"HeroNova": 2, "HeroTyrande": 2}, talents={"B"})})


def upgrade(loop, player, name):
    return {"_eventid": 10, "_gameloop": loop, "m_eventName": b"TalentChosen", "m_intData": [{"m_key": b"PlayerID", "m_value": player}],
            "m_stringData": [{"m_key": b"PurchaseName", "m_value": name.encode()}]}


ITEM, CLONE = 40, 41


def births():
    first = next(e for e in tracker() if e["_eventid"] == 1)
    extra = [dict(first, m_unitTagIndex=ITEM, _gameloop=500, m_unitTypeName=b"TalentRewind"),
             dict(first, _eventid=6, m_unitTagIndex=CLONE, _gameloop=424, m_unitTypeName=b"NovaHoloCloneCloaked"),
             dict(first, m_unitTagIndex=42, _gameloop=200, m_unitTypeName=b"HeroTyrandeOnOwl")]
    return sorted(tracker() + extra, key=lambda e: e["_gameloop"])


def aimed(loop, key, data, flags=CAST, link=77, command=0, item=None, user=0):
    row = order(loop, key, data, flags, link, user)
    row["m_abil"]["m_abilCmdIndex"], row["m_otherUnit"] = command, item
    return row


class Use(unittest.TestCase):
    def test_one_recording(self):
        game = [aimed(300, 1, {"TargetPoint": point(1)}), aimed(400, 2, {"TargetPoint": point(1)}, 0x2000100), aimed(401, 3, {"None": None}, link=78),
                aimed(600, 4, {"None": None}, HELD, 365, 3, tag(ITEM)), order(700, 5, {"TargetPoint": point(1)}, user=0)]
        found, flags = use.inspect(game, births() + [upgrade(399, 1, "Late"), upgrade(300, 1, "Early"), upgrade(1, 2, "Other")], 18)
        self.assertEqual(found, {"77/0": ({"TargetPoint/0x100": 2}, 1, [("HeroTyrande", ["Early"])]),
                                 "78/0": ({"None/0x100": 1}, 1, [("HeroTyrande", ["Late", "Early"])]),
                                 "TalentRewind/3": ({"None/0x100100": 1}, 0, [("HeroTyrande", ["Late", "Early"])])})
        self.assertEqual(flags["TargetPoint/0x2000100"], 1)
        total = use.summary([found, found], {"HeroTyrande"})
        self.assertEqual(total["77/0"], dict(forms={"TargetPoint/0x100": [4, 2]}, heroes={"HeroTyrande": 2}, talents=["Early"], followed_by_a_clone=2))
        self.assertEqual(use.summary([found], {"HeroNova"}), {})
        other = {"77/0": ({"TargetPoint/0x100": 2, "TargetUnit/0x100": 1}, 0, [("HeroTyrande", ["Late"]), ("HeroNova", [])])}
        self.assertEqual(use.summary([found, other])["77/0"], dict(forms={"TargetPoint/0x100": [4, 2], "TargetUnit/0x100": [1, 1]},
                                                                   heroes={"HeroNova": 1, "HeroTyrande": 2}, talents=[], followed_by_a_clone=1))

    def test_unit_types(self):
        game = [aimed(20, 1, {"TargetUnit": unit(9)}), pick(30, [("HeroTyrande", 1, [1])]), aimed(20, 1, {"TargetUnit": unit(4)}),
                aimed(299, 1, {"TargetUnit": unit(3)}), aimed(300, 1, {"TargetUnit": unit(3)})]
        self.assertEqual(use.types(game, births(), 18, {"HeroNova", "HeroTyrande", "MercLanerSiegeGiant"}),
                         {"HeroNova": Counter({75: 1}), "HeroTyrande": Counter({84: 1}), "MercLanerSiegeGiant": Counter({558: 1})})

    def test_lines(self):
        value = {"b": {"x": [1, {"y": 2}]}, "a": {}}
        self.assertEqual(json.loads(use.lines(value, 2)), value)
        self.assertEqual(use.lines(value, 1), '{\n"a": {},\n"b": {"x": [1, {"y": 2}]}\n}')


def match():
    return [
        pick(0, [("HeroTyrande", 1, [1])]),                                           # 0 converted earlier
        order(10, 1, {"TargetPoint": point(5)}, user=0),                               # 1 converted earlier
        aimed(20, 2, {"TargetPoint": point(5)}),                                       # 2 converted earlier
        aimed(30, 3, {"None": None}, SELF),                                            # 3 the same ability on oneself
        aimed(40, 4, {"TargetUnit": unit(9)}, link=80),                                # 4 a new ability
        update(50, unit(9, 101), 5, user=0),                                           # 5 its repeated order
        state(50, 1, 5, user=0),                                                       # 6 merged
        aimed(60, 6, {"None": None}, HELD, 81),                                        # 7 a held ability
        state(62, 0, user=0),                                                          # 8 its release
        aimed(600, 7, {"None": None}, HELD, 365, 3, tag(ITEM)),                        # 9 an item
        state(602, 2, 8, user=0),                                                      # 10 the item again
        aimed(610, 9, {"TargetPoint": point(6)}, 0x10100, 82),                         # 11 open: too few recordings show this form
        aimed(620, 10, {"TargetPoint": point(7)}, 0x200100, 82),                       # 12 open: old recordings do not show this form
        aimed(630, 11, {"None": None}, link=99),                                       # 13 open: no number
        order(710, 12, {"TargetUnit": unit(4)}, user=0),                               # 14 open: first wave
    ]


TABLE = {"77/0": dict(number=9, recorded=True, forms=["TargetPoint/0x100", "None/0x40100"]),
         "80/0": dict(number=522, recorded=True, forms=["TargetUnit/0x100"]), "81/0": dict(number=257, recorded=False, forms=["None/0x80100"]),
         "82/0": dict(number=672, recorded=False, forms=["TargetPoint/0x8100"]), "TalentRewind/3": dict(number=77, recorded=True, forms=["None/0x80100"])}
SEEN = {"flags": {"TargetUnit/0x100": [9, 5], "None/0x40100": [9, 3], "None/0x80100": [9, 8], "TargetPoint/0x8100": [9, 2], "TargetPoint/0x100100": [9, 8]},
        "abilities": {"98858": {"9/0": seen("TargetPoint/0x100 None/0x140100", "HeroTyrande"), "522/0": seen("TargetUnit/0x100100", "HeroNova"),
                                "77/0": seen("None/0x80100", "HeroNova")}}}
FORMS = {"0x100/9/0/TargetPoint": {"recordings": 5}, "0x80108/None/None/TargetPoint": {"recordings": 5},
         "0x80108/None/None/TargetUnit": {"recordings": 5}}


def build(source, table=TABLE, flags=SEEN["flags"]):
    old = projection(source, (0, 1, 2))
    view = dict(states=timeline(births()), players={p - 1: p for p in range(1, 11)})
    forms, shapes = stage.translations(old, view["states"], table, {k for k, (_, games) in flags.items() if games > 2})
    proof = dict(numbers=NEW, situations=set(SITUATIONS), forms=set(FORMS) | shapes)
    return old, unit_stage.additions(old, view, ({1: (1, 1)}, {}), proof, 1, forms)


class Stage(unittest.TestCase):
    def setUp(self):
        self.old, (self.records, self.updates, self.merged, self.info) = build(match())

    def test_abilities_are_translated(self):
        found = {i: (row["m_cmdFlags"], row["m_abil"], row["m_otherUnit"], row["m_sequence"], *row["m_data"])
                 for i, row in self.records.items() if row["_eventid"] == 27}
        def ability(link):
            return {"m_abilLink": link, "m_abilCmdIndex": 0, "m_abilCmdData": None}
        self.assertEqual(found, {3: (0x40100, ability(9), None, 3, "None"), 4: (0x100, ability(522), None, 4, "TargetUnit"),
                                 5: (0x100, ability(522), None, 5, "TargetUnit"), 7: (0x80100, ability(257), None, 6, "None"),
                                 9: (0x80100, ability(77), None, 7, "None"), 10: (0x80100, ability(77), None, 8, "None")})
        self.assertEqual((self.merged, self.records[8]["m_sequence"]), ({6: 5}, 6))

    def test_reasons(self):
        self.assertEqual(self.info, dict(added={"full orders": 4, "releases": 1, "repeated orders": 2},
                                         left_open={"order: ability without a translation": 1, "order: form without a current recording": 2,
                                                    "order: soldier of the first wave": 1}))

    def test_an_earlier_number_must_agree(self):
        with self.assertRaisesRegex(ValueError, "another number"):
            build(match(), TABLE | {"77/0": dict(TABLE["77/0"], number=10)})

    def test_the_measured_evidence_is_read(self):
        table, flags = stage.abilities(Path(__file__).with_name("observations"))
        self.assertEqual({key: table[key]["number"] for key in ("285/0", "45/0", "TalentRewind/3")}, {"285/0": 523, "45/0": 196, "TalentRewind/3": 77})
        self.assertEqual(sorted(k for k, one in table.items() if not one["recorded"]), [
            "411/0", "44/0", "45/0", "492/0", "61/0", "AbathurLocustNestItem/4", "AbathurLocustSwarm/4", "TalentArcanePower/3", "TalentBucketShrinkRay/4"])
        self.assertTrue(all(form in flags for one in table.values() for form in one["forms"]))
        self.assertNotIn("None/0x140", flags)  # only two recordings


class Audit(unittest.TestCase):
    def setUp(self):
        self.old, built = build(match())
        self.info, self.good = built[3], case(self.old, *built[:3])
        self.world = rows_audit.World(births(), SLOTS, TIMES)

    def check(self, result, table=TABLE, seen=SEEN, world=None):
        pairs, forms, counts = audit.descriptors(self.old, world or self.world, table, seen)
        found = rows_audit.inspect(self.old, world or self.world, dict(numbers=NEW, situations=SITUATIONS, forms=FORMS | forms), result, pairs)
        return found, counts

    def test_it_derives_the_same_result(self):
        found, counts = self.check(self.good)
        self.assertEqual({k: found[k] for k in ("added", "left_open")}, self.info)
        self.assertEqual(counts, {"orders with the same flags": 2})

    def test_changed_rows_are_refused(self):
        for i, row in self.good["extra"].items():
            changes = [dict(m_cmdFlags=row["m_cmdFlags"] ^ 0x80000), dict(m_otherUnit=1), dict(m_abil=dict(row["m_abil"], m_abilLink=1)),
                       dict(m_abil=dict(row["m_abil"], m_abilCmdIndex=3)), dict(m_data={"None": 1})] if row["_eventid"] == 27 else []
            for change in [dict(m_sequence=99), *changes]:
                bad = dict(self.good, extra={**self.good["extra"], i: dict(row, **change)}, rows=[*self.good["rows"]])
                bad["rows"][self.good["mapping"][i]] = bad["extra"][i]
                with self.subTest(i=i, change=change), self.assertRaises((ValueError, KeyError)):
                    self.check(bad)

    def test_wrong_evidence_is_refused(self):
        with self.assertRaisesRegex(ValueError, "missing, unexplained or differs"):
            self.check(self.good, TABLE | {"81/0": dict(TABLE["81/0"], number=258)})
        with self.assertRaisesRegex(ValueError, "Wrong statement"):
            self.check(self.good, TABLE | {"81/0": dict(TABLE["81/0"], recorded=True)})
        for other in ("TargetPoint/0x100", "TargetUnit/0x80100"):
            use_ = deepcopy(SEEN)
            use_["abilities"]["98858"]["522/0"] = seen(other, "HeroNova")
            with self.subTest(other), self.assertRaisesRegex(ValueError, "use the ability differently"):
                self.check(self.good, seen=use_)
        for change in (dict(m_controlPlayerId=2), dict(_gameloop=601)):
            changed = [dict(e, **change) if e.get("m_unitTagIndex") == ITEM else e for e in births()]
            with self.subTest(change), self.assertRaisesRegex(ValueError, "item of another player"):
                self.check(self.good, world=rows_audit.World(changed, SLOTS, TIMES))

    def test_the_flag_table_must_explain_earlier_orders(self):
        for change, message in ((dict(m_cmdFlags=0x80100), "contradicts"), (dict(m_cmdFlags=0x100100), "contradicts")):
            old = deepcopy(self.old)
            old["rows"][2].update(change)
            with self.subTest(change), self.assertRaises((ValueError, KeyError)):
                audit.descriptors(old, self.world, TABLE, SEEN)
        old = deepcopy(self.old)
        old["source"][2].update(m_cmdFlags=HELD, m_abil=dict(old["source"][2]["m_abil"], m_abilLink=348))
        old["rows"][2].update(m_cmdFlags=0x100, m_abil=dict(old["rows"][2]["m_abil"], m_abilLink=111))
        self.assertEqual(audit.descriptors(old, self.world, TABLE, SEEN)[2]["orders that are no longer held"], 1)
        old["rows"][2]["m_cmdFlags"] = 0x40100
        with self.assertRaisesRegex(ValueError, "contradicts"):
            audit.descriptors(old, self.world, TABLE, SEEN)


if __name__ == "__main__":
    unittest.main()
