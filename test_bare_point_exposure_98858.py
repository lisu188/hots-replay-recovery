from collections import Counter, defaultdict
from math import isqrt
import unittest

from bare_point_exposure_98858 import RADIUS, historical


def window(pair=False,key=2,first=600):
    p = lambda x: dict(x=x,y=1024,z=0)
    order = dict(_eventid=27,m_sequence=1,m_cmdFlags=0x100108,m_data={"TargetPoint":p(1000)},
                 m_abil=None,m_unitGroup=None,m_otherUnit=None)
    close = dict(_eventid=103,m_sequence=None,m_state=0)
    active = dict(_eventid=103,m_sequence=key,m_state=2)
    point = dict(_eventid=104,m_sequence=None,m_target=p(first))
    rows = [order,close,active,point,dict(close),dict(order,m_sequence=3)]
    if pair:
        rows.insert(2,dict(point,m_sequence=key))
    for i,r in enumerate(rows):
        r.update(i=i,_gameloop=i*3)
    if pair:
        rows[2]["_gameloop"] = rows[3]["_gameloop"]
    return rows


def score(rows):
    stats = defaultdict(Counter)
    historical(rows,41810,stats,{},None)
    return stats


class BareExposure(unittest.TestCase):
    def test_radius_partition(self):
        for x,equal,far in ((744,1,0),(743,0,0),(488,0,0),(487,0,1)):
            c = score(window(first=x))["three"]
            self.assertEqual((c["first_within_radius"],c["first_over_two_radii"]),(equal,far))

    def test_does_not_count_paired_activations(self):
        self.assertFalse(score(window(pair=True))["population"])

    def test_keep_unknown_key_but_do_not_infer_freshness(self):
        c = score(window(key=None))
        self.assertEqual(c["population"]["keyless_activation"],1)
        self.assertNotIn("consecutive",c)

    def test_order_on_later_key(self):
        rows = window()
        rows.append(dict(rows[-1],i=6,m_sequence=2))
        c = score(rows)
        self.assertEqual(c["population"]["physical_order_on_key"],1)
        self.assertNotIn("consecutive",c)

    def test_keyed_update_not_eligible(self):
        rows = window()
        rows[3]["m_sequence"] = 2
        self.assertEqual(score(rows)["population"]["windows"],0)

    def test_last_point_differs_from_prior_order(self):
        rows = window(first=1010)
        rows.insert(1,dict(rows[3],m_target=dict(x=400,y=1024,z=0)))
        c = score(rows)
        self.assertEqual(c["population"]["issuer_shortcut_short"],1)
        self.assertEqual(c["prior_point"]["first_over_two_radii"],1)

    def test_integer_disk(self):
        self.assertEqual(sum(2*isqrt(RADIUS**2-x*x)+1 for x in range(-RADIUS,RADIUS+1)),205861)
