from copy import deepcopy
from struct import pack_into
import unittest

import audit_brightwing_altitude_98858 as bw
import audit_hero_snapshot_orders_98858 as hero


def plane():
    data = bytearray(80)
    pack_into("<II", data, 8, 2, 2)
    for i, sample in enumerate((0, 256, 512, 768)):
        pack_into("<H", data, 64 + 4*i, sample)
    return data


def select(word, link=470):
    delta = dict(m_addUnitTags=[word],m_addSubgroups=[dict(m_unitLink=link,m_count=1)])
    return dict(_eventid=28, m_delta=delta)


class BrightwingTests(unittest.TestCase):
    def test_exact_offset_only(self):
        grid = plane()
        self.assertEqual(hero.height(grid,2048,1024),4096)
        for offset in (0,4095,4096,4097,4114):
            self.assertEqual(hero.height_agrees(grid,(2048,1024,4096+offset),bw.NAME,4096),
                             offset == 4096)

    def test_no_out_of_bounds_or_other_hero_exception(self):
        grid = plane()
        self.assertFalse(hero.height_agrees(grid,(4096,1024,4096),bw.NAME,4096))
        self.assertFalse(hero.height_agrees(grid,(2048,-1,4096),bw.NAME,4096))
        self.assertFalse(hero.height_agrees(grid,(2048,1024,8192),"HeroGreymane",4096))
        self.assertTrue(hero.height_agrees(grid,(2048,1024,4096),"HeroGreymane",0))
        self.assertFalse(hero.height_agrees(grid,(2048,1024,4096),bw.NAME,0))

    def test_implicit_physical_order_only(self):
        row = dict(_eventid=27,m_cmdFlags=0x100108,m_abil=None,m_unitGroup=None,
                   m_otherUnit=None,m_data={"TargetUnit":{}})
        self.assertTrue(hero.ordinary_unit_issue(row))
        for key,bad in (("_eventid",105),("m_cmdFlags",0x80108),("m_abil",{}),
                        ("m_unitGroup",0),("m_otherUnit",1),("m_data",{"TargetPoint":{}})):
            self.assertFalse(hero.ordinary_unit_issue(dict(row, **{key:bad})))

    def test_timer_flags_owners(self):
        snap = dict(m_snapshotControlPlayerId=1,m_snapshotUpkeepPlayerId=2,m_timer=0,
                    m_targetUnitFlags=111)
        self.assertTrue(hero.snapshot_agrees(snap,(1,2)))
        self.assertFalse(hero.snapshot_agrees(snap,(2,1)))
        for key,bad in (("m_timer",None),("m_timer",1),("m_targetUnitFlags",110)):
            self.assertFalse(hero.snapshot_agrees(dict(snap, **{key:bad}),(1,2)))

    def test_selection_binding(self):
        tag = (4,3)
        word = (4 << 22) | 3
        parent = {0:select(word),1:select(word)}
        self.assertEqual(bw.selected(parent,[tag]),(word,2))
        for changed in ({0:select(word)},dict(parent,other=select(word+1)),
                        dict(parent,other=select(word,468))):
            with self.assertRaises(ValueError):
                bw.selected(changed,[tag])
        with self.assertRaises(ValueError):
            bw.selected(parent,[tag,tag])

    def setUp(self):
        def implicit(count):
            return dict(implicit=count,implicit_flags111_timer0=count)
        self.slam = dict(build=98858,root=hero.ROOT,
                         targets={bw.NAME:dict(link=470,roles=implicit(111))},
                         references={k:{bw.NAME:implicit(n)} for k,n in (("a",84),("b",27))})
        self.clicks = dict(build=98858,root=hero.ROOT,controls=[
            dict(sha256=k,tag_split=22,exact_ordinary_lives={bw.NAME:1},different_ordinary_lives={},
                 strict_prior_live_clicks_by_type={bw.NAME:n}) for k,n in (("a",58),("b",21))])

    def test_control_type_and_mode(self):
        self.assertEqual(bw.controls(self.slam,self.clicks)["ordinary_targets"],111)
        for key,bad in (("implicit",83),("implicit_flags111_timer0",0)):
            slam = deepcopy(self.slam)
            slam["references"]["a"][bw.NAME][key] = bad
            with self.assertRaises(ValueError):
                bw.controls(slam,self.clicks)
        self.slam["targets"]["different"] = dict(link=470)
        with self.assertRaises(ValueError):
            bw.controls(self.slam,self.clicks)

    def test_unrelated_or_conflicting_clicks(self):
        for key,bad in (("sha256","c"),("sha256","a"),("tag_split",18),
                        ("different_ordinary_lives",{bw.NAME:1}),("exact_ordinary_lives",{})):
            clicks = deepcopy(self.clicks)
            clicks["controls"][1][key] = bad
            with self.assertRaises(ValueError):
                bw.controls(self.slam,clicks)


if __name__ == "__main__":
    unittest.main()
