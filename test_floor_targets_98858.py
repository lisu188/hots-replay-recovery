from copy import deepcopy
from random import Random
from unittest import TestCase
from types import SimpleNamespace
from struct import pack

from audit_floor_targets_98858 import clipped, exact_pair, translate
from floor_targets_98858 import (HISTORICAL_GRID, CURRENT_GRID, SCHEDULE, SOURCE, difference,
                                 hero_attempt, threshold, totals)
from terrain_floor_98858 import blend, vertices


def snapshot(z):
    return {"m_snapshotPoint":dict(x=0,y=0,z=z)}


def issue(a=551, flags=2097408):
    ability=None if a is None else dict(m_abilLink=a,m_abilCmdIndex=0,m_abilCmdData=None)
    return dict(_eventid=27,_gameloop=18,m_sequence=47,m_cmdFlags=flags,m_abil=ability,
                m_unitGroup=None,m_otherUnit=None,m_data={"TargetUnit":snapshot(31744)})


def cell(points):
    grid=pack("<4sIII",b"SMAP",102,2,2)+bytes(48)+b"".join(pack("<HH",*point) for point in points)
    return SimpleNamespace(width=2,height=2,raw=grid)


class FloorTargets(TestCase):
    def test_integer_differences_agree_in_both_slope_directions(self):
        rand=Random(41810)
        for _ in range(1200):
            plane=cell([(rand.randrange(1550,2250),1) for _ in range(4)])
            x,y=rand.randrange(4096),rand.randrange(4096)
            values=vertices(plane,x,y)
            self.assertEqual(clipped(plane.raw,x,y),blend(values,x,y,31744))
        for bad in ((32768,1),(1900,2),(1979,0)):
            for position in range(4):
                parts=[(1930,1)]*4
                parts[position]=bad
                plane=cell(parts)
                self.assertIsNone(vertices(plane,1,1))
                self.assertIsNone(clipped(plane.raw,1,1))

    def test_exact_floor_is_not_a_second_justification_for_an_ordinary_row(self):
        plane=cell([(1984,1),(1970,1),(1985,1),(2000,1)])
        self.assertIsNone(difference(plane,snapshot(31744),"FootmanMinion",31744))
        plane=cell([(1983,1)]*4)
        self.assertTrue(difference(plane,snapshot(31744),"HeroGreymane",31744))
        self.assertFalse(difference(plane,snapshot(31744),"HeroFaerieDragon",31744))
        self.assertTrue(difference(plane,snapshot(35840),"HeroFaerieDragon",31744))
        self.assertFalse(difference(plane,snapshot(31745),"RangedMinion",31744))

    def test_close_repeated_keys_with_different_positions_are_not_duplicates(self):
        pair=[(4,18,27),(9,20,27)]
        a=issue(None,1048840)
        b=dict(a,_gameloop=20)
        self.assertTrue(exact_pair(pair,[4,9],{4:a,9:b}))
        for t in (dict(b,m_data={"TargetUnit":snapshot(31746)}),dict(b,m_sequence=48),issue()):
            self.assertFalse(exact_pair(pair,[4,9],{4:a,9:t}))
        self.assertFalse(exact_pair(pair,[4,9],{4:a}))
        self.assertFalse(exact_pair(pair+[(13,21,105)],[4,9],{4:a,9:b}))

    def test_ability_conversion_depends_on_user_and_flags(self):
        raw=issue()
        old=deepcopy(raw)
        target=snapshot(31744)
        choices={(5,(551,2097408)):{(354,1048832)}}
        self.assertEqual(hero_attempt(raw,5,target,choices),translate(raw,"HeroGreymane",target))
        self.assertIsNone(hero_attempt(raw,3,target,choices))
        self.assertEqual(raw,old)
        for mapped in ({(354,256)},{(354,1048832),(355,1048832)}):
            with self.assertRaises(ValueError):
                hero_attempt(raw,5,target,{(5,(551,2097408)):mapped})

    def test_exclusion_ledger_cannot_underflow(self):
        old={"withheld":{"type_owner_or_height":595,"lane_different_height":492,"other":17}}
        stats={"status":{"105/hero/included":320,"105/soldier/included":491}}
        self.assertEqual(totals(old,stats),{"type_owner_or_height":275,"lane_different_height":1,"other":17})
        stats["status"]["105/soldier/included"]=493
        with self.assertRaises(ValueError):
            totals(old,stats)

    def test_estimates_must_be_independent_and_discriminate_alternatives(self):
        evidence=dict(cases={i:{"build":41810} for i in range(25)},schedule=SCHEDULE[1],source=SOURCE,
                      original=HISTORICAL_GRID,stock=CURRENT_GRID,threshold=31744,
                      control_estimates={i:dict(value=31744,distinct_xy=3) for i in range(3)},
                      scores_by_build={"41810":dict(before=2120,cases=2120,after=745,base=0,
                                                    reverse=1777,late=1643,plus_one=605,minus_one=729),
                                       "98858":dict(before=4,cases=4)})
        self.assertEqual(threshold(evidence),31744)
        for change in ("current","training","source","control"):
            bad=deepcopy(evidence)
            if change=="current":
                bad["scores_by_build"]["98858"]["before"]=3
            elif change=="training":
                bad["scores_by_build"]["41810"]["after"]=2120
            elif change=="source":
                bad["control_estimates"][SOURCE]=bad["control_estimates"].pop(0)
            else:
                bad["control_estimates"][1]["value"]+=1
            with self.assertRaises(ValueError):
                threshold(bad)
