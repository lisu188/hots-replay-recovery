import unittest

from unit_update_refs_98858 import hypotheses


def issue(tick,seq):
    return dict(_eventid=27,_gameloop=tick,m_sequence=seq,m_data={"TargetUnit":{}},m_abil=None)


def update(tick,seq):
    return dict(_eventid=105,_gameloop=tick,m_sequence=seq)


def predictions(rows):
    return [(i, issuer, seq, labels) for i,r,prev,frame,issuer,seq,labels,issuers
            in hypotheses([(j,r,0,b"") for j,r in enumerate(rows)])]


class SequenceWindows(unittest.TestCase):
    def test_prediction_independent_of_reported_optional_sequence(self):
        forecast=predictions([issue(4,8),update(4,None),update(7,None),issue(11,9)])
        self.assertEqual(forecast,predictions([issue(4,8),update(4,0),update(7,189),issue(11,9)]))
        self.assertTrue(all(issuer==0 and seq==8 for _,issuer,seq,_ in forecast))
        self.assertIn("ordinary_TargetUnit/same_loop_pair",forecast[0][3])
        self.assertIn("ordinary_TargetUnit/consecutive_units",forecast[1][3])

    def test_no_bracket_after_group_change_or_manager_closure(self):
        self.assertFalse(predictions([issue(4,8),dict(_eventid=28,_gameloop=6),
                                      update(7,None),issue(11,9)]))
        closed=predictions([issue(4,8),dict(_eventid=103,_gameloop=6,m_state=0),update(7,None),issue(11,9)])
        self.assertEqual(closed[0][3],["ordinary_TargetUnit/latest"])

    def test_same_loop_pair_requires_two_family_events(self):
        overlapping=predictions([issue(4,8),update(4,None),update(4,None),issue(7,10)])
        self.assertTrue(all(labels==["ordinary_TargetUnit/latest"] for _,_,_,labels in overlapping))


if __name__=="__main__":
    unittest.main()
