from dataclasses import replace
from unittest import TestCase
from xml.etree import ElementTree as ET

from audit_ten_locust_map_98858 import CELLS, NEST, content, trees
from build_ten_locust_map_98858 import ABILITY, BEHAVIOR, EFFECT, HERO, UNIT, patches
from talent_path_98785 import Choice
from ten_locust_data_98858 import slots, timed_life
from ten_locust_trace_98858 import PLACE, SIEGE, SWARM, schedules
from ten_locust_trace_98858 import NEST as STRUCTURE


def member_fixture():
    empty = b'<Catalog>\r\n</Catalog>\r\n'
    return {**{k: empty for k in (HERO, UNIT, ABILITY, BEHAVIOR, EFFECT)}, **{str(i): b"x" for i in range(68)}}


def tree_fixture():
    prior = {str(i): [Choice(str(i), 1, 1, ())]*22 for i in range(6)}
    prior["seventh"] = [Choice("T", 1, 1, ())]*21
    key = "HeroAbathur"
    current = [Choice("T"+str(i), 1, 1, ()) for i in range(24)]
    current[23] = Choice(NEST, 7, 4, ())
    current[18] = Choice("old", 6, 3, ())
    for idx, (before, _) in CELLS.items():
        current[idx] = replace(current[idx], talent=before)
    prior[key] = current
    after = {**prior, key: list(current)}
    for idx, (_, new) in CELLS.items():
        after[key][idx] = replace(current[idx], talent=new)
    return prior, after


class LocustMap(TestCase):
    def test_exact_five_catalogs(self):
        old = member_fixture()
        new = {**old, **patches(old)}
        self.assertEqual(len(content(old, new)), 5)
        for k in (HERO, ABILITY, BEHAVIOR, EFFECT, UNIT):
            with self.subTest(k=k), self.assertRaises(ValueError):
                content(old, {**new, k: old[k]})
        with self.assertRaises(ValueError):
            patches(new)

    def test_talent_set_and_other_heroes(self):
        old, new = tree_fixture()
        trees(old, new)
        for i in (0, 3, 18, 19, 23):
            wrong = {**new, "HeroAbathur": list(new["HeroAbathur"])}
            wrong["HeroAbathur"][i] = old["HeroAbathur"][1]
            with self.subTest(i=i), self.assertRaises(ValueError):
                trees(old, wrong)
        with self.assertRaises(ValueError):
            trees(old, {**new, "seventh": []})

    def test_wrong_parent_and_expiry(self):
        a = ET.fromstring('<Catalog><CBehaviorBuff id="LocustTimedLife" parent="Other"/></Catalog>')
        b = ET.fromstring('<Catalog><CBehaviorBuff id="StormTimedLife"/></Catalog>')
        with self.assertRaises(ValueError):
            timed_life(a, b, b)
        with self.assertRaises(ValueError):
            slots(ET.fromstring('<Catalog><CHero id="Abathur"/></Catalog>'))

    def test_triples_nest_replacements_and_end_boundary(self):
        groups = [11970, 12878, 13605, 14336, 15598, 16371, 17190, 18108, 19368]
        orders = [11965, 12873, 13600, 14325, 15574, 16361, 17185, 18103, 19363]
        nests = [15887, 16772, 17567, 19372]
        game = [dict(_gameloop=t, m_data={"TargetPoint": dict(x=0, y=0)}) for t in orders+nests]
        selections = {SWARM: list(range(9)), PLACE: list(range(9, 13))}
        births = {}
        deaths = {}
        for tick in groups:
            for _ in range(3):
                births[len(births)] = dict(m_unitTypeName=SIEGE, _gameloop=tick, m_x=1, m_y=2)
        for t in range(9000, 9040):
            births[len(births)] = dict(m_unitTypeName=SIEGE, _gameloop=t, m_x=100, m_y=100)
        for start, finish in zip(nests, [16773, 17568, 18377, 19521]):
            if finish != 19521:
                deaths[len(births)] = dict(_gameloop=finish)
            births[len(births)] = dict(m_unitTypeName=STRUCTURE, _gameloop=start, m_x=0, m_y=0)
            for t in range(start+17, finish, 240):
                births[len(births)] = dict(m_unitTypeName=SIEGE, _gameloop=t, m_x=0, m_y=0)
        observed = schedules(game, selections, births, deaths, 19521)
        self.assertEqual(observed["nest_counts"], [4, 4, 4, 1])
        self.assertEqual(observed["order_intervals_under_75s"], 6)
        with self.assertRaises(ValueError):
            schedules(game, selections, births, deaths, 19680)
        with self.assertRaises(ValueError):
            schedules(game, selections, {**births, 0: dict(births[0], m_x=30)}, deaths, 19521)
        game[1]["_gameloop"] = orders[0]+300
        with self.assertRaises(ValueError):
            schedules(game, selections, births, deaths, 19521)
