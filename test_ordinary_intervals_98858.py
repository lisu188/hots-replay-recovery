from collections import Counter, defaultdict
import unittest

from ordinary_intervals_98858 import score


def issue(key=1,flags=0x100108):
    return dict(_eventid=27,m_sequence=key,m_cmdFlags=flags,m_abil=None,m_unitGroup=None,
                m_otherUnit=None,m_data={"TargetPoint":{}})


def state(value=0,key=None):
    return dict(_eventid=103,m_state=value,m_sequence=key)


def update(key=None,kind=104):
    return dict(_eventid=kind,m_sequence=key)


def measure(*rows):
    stats = defaultdict(Counter)
    for i,r in enumerate(rows):
        r.update(i=i,_gameloop=1)
    score(rows,41810,stats,{})
    return stats


class OrdinaryIntervals(unittest.TestCase):
    def test_no_selection_on_close_multiplicity(self):
        for n,bucket in enumerate(("zero","one","many")):
            c = measure(issue(),*[state() for _ in range(n)],state(2,2))
            self.assertEqual(c["unkeyed_bare"],{bucket:1})

    def test_classify_pair_without_counting_its_update(self):
        for k in (104,105):
            c = measure(issue(),update(),state(),update(2,k),state(2,2))
            self.assertEqual(c["unkeyed_"+str(k)],{"one":1})
            self.assertNotIn("unkeyed_bare",c)

    def test_previous_key_counterexample(self):
        c = measure(issue(11),update(10),update(12),state(2,12))
        self.assertEqual(c["consecutive_high"],{"zero":1})
        self.assertEqual(c["zero_foreign"],{"first_previous_key":1})
        self.assertNotIn("unkeyed_body",c)

    def test_reissue_and_interposed_nonordinary(self):
        c = measure(issue(),issue(2,0x100),issue(),state(),state(2,3))
        self.assertEqual(c["markers"]["N/same/zero"],1)
        self.assertEqual(c["clear_left_return"],{"one":1})

    def test_reset_and_selection(self):
        for k in (25,101,102):
            c = measure(issue(),dict(_eventid=k),state(2,2),issue(3))
            self.assertEqual(c["markers"],{"RA/new/zero":1})
        for k in (28,29):
            c = measure(issue(),dict(_eventid=k),state(),state(2,2))
            self.assertEqual(c["markers"],{"S/new/one":1})

    def test_unrelated_state_one(self):
        c = measure(issue(),state(1,6),state(),state(),state(2,7))
        self.assertEqual(c["markers"],{"A/new/many":1})
        self.assertNotIn("clear",c)

    def test_keyless_state_two_is_a_separate_comparison(self):
        c = measure(issue(),state(),state(2),update(),state(),state(2,2))
        self.assertEqual(c["events"]["keyless_activations"],1)
        self.assertEqual(c["markers"],{"A/new/many":1})
        self.assertEqual(c["including_keyless_clear"],{"one":2})
        self.assertEqual(c["keyless_endpoint"],{"one":2})
        self.assertNotIn("unkeyed_bare",c)

    def test_later_build_flag(self):
        c = defaultdict(Counter)
        rows = [issue(flags=0x80108),state(),state(2,2)]
        for i,r in enumerate(rows):
            r.update(i=i,_gameloop=1)
        score(rows,65006,c,{})
        self.assertEqual(c["unkeyed_bare"],{"one":1})
