import unittest

from ordinary_command_census_98858 import measure_user, merge
from ordinary_interval_controls_98858 import classify


def metrics(seq):
    rows = [(i,t,k,q) for i,(t,k,q,ok) in enumerate(seq)]
    marks = [(k,q,ok) for t,k,q,ok in seq]
    return measure_user(marks), classify(rows, marks)


A = (1,27,5,True)
B = (4,27,6,True)
C = (3,103,5,False)
P = (2,104,5,False)
U = (2,105,5,False)


class Windows(unittest.TestCase):
    def test_complete(self):
        counts, score = metrics([A,P,U,C,B])
        self.assertEqual((counts["max_open"],counts["closed"],counts["open_at_end"]),(1,1,1))
        self.assertEqual((score["next"]["anchored"],score["next"]["updates"]),(1,2))
        self.assertEqual(metrics([A,C,B])[1]["next"]["no_updates"],1)

    def test_mask_does_not_read_child_keys(self):
        for k in (104,105):
            _,score = metrics([A,(2,k,3,False),C,B])
            self.assertEqual(score["next"]["other_update"],1)
            self.assertEqual(score["next"]["anchored"],0)
            self.assertEqual(score["next"]["wrong_eligible_close"],0)
        counts,score = metrics([A,P,(3,103,4,False),B])
        self.assertEqual(counts["wrong_single"],1)
        self.assertEqual(score["next"]["wrong_eligible_close"],1)

    def test_same_loop_overlap(self):
        counts, score = metrics([A,(1,27,6,True),C,(4,103,6,False)])
        self.assertEqual(counts["max_open"],2)
        self.assertEqual(counts["closed"],2)
        self.assertFalse(score)

    def test_boundaries(self):
        for k in (25,28,29,101,102):
            counts, score = metrics([A,(2,k,None,False),C,B])
            self.assertFalse(score)
            self.assertEqual(counts["open_at_boundary"],int(k not in (28,29)))

    def test_timing_and_consecutive_keys(self):
        self.assertFalse(metrics([A,C,(3,27,6,True)])[1])
        self.assertEqual(metrics([A,C,(4,27,7,True)])[1]["jump"]["intervals"],1)
        self.assertFalse(metrics([A,C,P,B])[1])
        self.assertFalse(metrics([A,C,C,B])[1])

    def test_duplicate_keys(self):
        counts, score = metrics([A,C,A,C,B])
        self.assertFalse(score)
        self.assertEqual(counts["reissued_after_close"],1)
        self.assertEqual(metrics([A,A,C])[0]["reissued_while_open"],1)
        self.assertFalse(metrics([A,C,B,B])[1])

    def test_closure_and_max(self):
        c = metrics([A,C,P,C])[0]
        self.assertEqual(c["close_after_close"],1)
        self.assertEqual(c["update_after_close"],1)
        joined = merge([c,c])
        self.assertEqual(joined["max_open"],1)
        self.assertEqual(joined["ordinary"],2)


if __name__ == "__main__":
    unittest.main()
