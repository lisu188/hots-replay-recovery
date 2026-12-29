"""Ensure the comparison retains users and command keys separately."""
from unittest import TestCase

from same_loop_targets_98858 import close_test, inspect_points, mask_form
from collections import Counter


def event(kind, user=0, seq=7, x=1000, y=1000, z=120):
    point = dict(x=x, y=y, z=z)
    return dict(_eventid=kind, _userid=dict(m_userId=user), m_sequence=seq, m_cmdFlags=524552,
                m_abil=None, m_state=0, m_data={"TargetPoint": point}, m_target=point)


class Points(TestCase):
    def test_users_and_keys(self):
        self.assertEqual(mask_form([event(27), event(105)]), "27.0.0-105.0.0")
        self.assertEqual(mask_form([event(27), event(105, seq=8)]), "27.0.0-105.0.1")
        self.assertEqual(mask_form([event(27), event(105, user=4)]), "27.0.0-105.1.1")

    def test_threshold_contains_unrecoverable_displacements(self):
        last = event(27)["m_target"]
        self.assertEqual(close_test(last, event(27)), "identical")
        self.assertEqual(close_test(last, event(27, z=122)), "changed_z")
        self.assertEqual(close_test(last, event(27, x=1256)), "near_different")
        self.assertEqual(close_test(last, event(27, x=1256, y=999)), "outside")

    def test_only_same_held_key_before_release(self):
        def measure(keys):
            pending, history, counts = {}, {}, Counter()
            for item in [event(27), *keys, event(27, x=1200, seq=8)]:
                inspect_points(pending, history, item, counts)
            return counts
        self.assertEqual(measure([event(104, x=1200), event(103)]), {"identical": 1})
        self.assertEqual(measure([event(103)]), {"near_different": 1})
        for item in (event(103, seq=8), event(105), event(28), event(29), event(101), event(104, seq=9)):
            self.assertEqual(measure([item, event(103)]), {})
