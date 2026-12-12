from collections import Counter, defaultdict
import unittest

from spaced_point_controls_98858 import windows, score


def example(point=True,shape="U"):
    return [(1,103,None,None),(4,27,42,"P")]+([(4,104,None,None)] if point else [])+[
            (5,103,None,None),(6,27,43,shape)]


def measured(keys):
    rows = example()
    truth = list(enumerate(keys))
    stats = defaultdict(Counter)
    score(rows,truth,stats,{})
    return stats["spaced"]


class SpacingTest(unittest.TestCase):
    def test_child_keys_are_masked(self):
        good = measured([1,42,42,42,43])
        bad = measured([99,42,33,27,43])
        absent = measured([None,42,42,None,43])
        self.assertEqual((bad["wrong_point"],bad["wrong_close"],bad["any_wrong"]),(1,1,1))
        self.assertEqual((absent["complete"],absent["absent_close"]),(0,1))
        self.assertTrue(all(c["windows"]==1 for c in (good,bad,absent)))

    def test_high_both_sides(self):
        for high in (42,43,44):
            self.assertFalse(list(windows([(0,27,high,None)]+example())))
        self.assertFalse(list(windows(example()+[(9,27,43,None)])))
        self.assertFalse(list(windows(example()+[(9,27,42,None)])))

    def test_right_ordinary_and_gap(self):
        for kind in ("U","P"):
            self.assertEqual(list(windows(example(shape=kind))),[(1,3,42,3,kind)])
        self.assertFalse(list(windows(example(shape=None))))
        self.assertFalse(list(windows(example()[:-1]+[(5,27,43,"P")])))
        self.assertFalse(list(windows(example()[:-1]+[(6,27,44,"P")])))

    def test_close_at_left_and_right(self):
        self.assertFalse(list(windows(example()[1:])))
        self.assertFalse(list(windows(example()[:-2]+example()[-1:])))
        self.assertEqual(list(windows([(2,103,None,None)]+example()[1:])),[(1,3,42,2,"U")])

    def test_no_interleaving(self):
        for kind in (25,27,28,29,101,102,103,105):
            q = 6 if kind==27 else None
            self.assertFalse(list(windows(example()[:2]+[(4,kind,q,None)]+example()[2:])))

    def test_empty_is_separate(self):
        stats = defaultdict(Counter)
        score(example(False),list(enumerate([1,42,42,43])),stats,{})
        self.assertEqual(set(stats),{"spaced_empty"})
