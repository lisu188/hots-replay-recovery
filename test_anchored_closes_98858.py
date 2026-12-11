import unittest

from anchored_closes_98858 import predictors


def issue(tick,seq):
    return dict(_eventid=27,_gameloop=tick,m_sequence=seq,m_abil=None,m_data={"TargetUnit":{}})


def update(tick,seq):
    return dict(_eventid=105,_gameloop=tick,m_sequence=seq)


def close(tick,seq,state=0):
    return dict(_eventid=103,_gameloop=tick,m_sequence=seq,m_state=state)


def forecasts(rows,old=False):
    return [(e[0],issue[0],anchor[0],seq,labels) for e,issue,anchor,seq,labels in
            predictors([(i,row,0,b"") for i,row in enumerate(rows)],old)]


class AnchoredCloseTests(unittest.TestCase):
    def test_blind_to_close_value_and_requires_matching_modern_anchor(self):
        baseline=forecasts([issue(2,7),update(2,7),close(4,7),issue(8,8)])
        self.assertEqual(baseline,forecasts([issue(2,7),update(2,7),close(4,99),issue(8,8)]))
        self.assertTrue(baseline)
        self.assertFalse(forecasts([issue(2,7),update(2,8),close(4,7),issue(8,8)]))
        self.assertFalse(forecasts([issue(2,7),update(2,None),close(4,7),issue(8,8)]))
        self.assertEqual(baseline,forecasts([issue(2,7),update(2,None),close(4,None),issue(8,8)],True))

    def test_selection_and_an_earlier_manager_end_the_open_gesture(self):
        self.assertFalse(forecasts([issue(2,7),update(3,7),dict(_eventid=28,_gameloop=3),close(4,7)]))
        self.assertFalse(forecasts([issue(2,7),update(3,7),close(3,8,2),close(4,7)]))

    def test_nonterminal_closes_cannot_use_consecutive_terminal_rules(self):
        row,=forecasts([issue(2,7),update(2,7),close(4,7),update(6,7),issue(7,8)])
        self.assertTrue(any(label.endswith("first_close_after_updates") for label in row[-1]))
        self.assertFalse(any(label.endswith("next_consecutive") for label in row[-1]))


if __name__=="__main__":
    unittest.main()
