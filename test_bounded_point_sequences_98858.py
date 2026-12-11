import unittest

from bounded_point_sequences_98858 import proposed
from validate_point_sequences_98858 import classify


def event(kind, loop, seq=None, point=0):
    row = dict(_gameloop=loop, _eventid=kind, m_sequence=seq)
    coords = dict(x=point, y=4, z=2)
    if kind == 27:
        row.update(m_cmdFlags=0x80108, m_abil=None, m_otherUnit=None, m_unitGroup=None,
                   m_data={"TargetPoint":coords})
    elif kind == 104:
        row["m_target"] = coords
    elif kind == 103:
        row["m_state"] = 0
    return row


def candidates(rows):
    data = [(i,r,0,b"") for i,r in enumerate(rows)]
    return [(i, issuer, seq, labels) for i,_,_,_,issuer,seq,labels in proposed(data,False)]


class BoundedPointTests(unittest.TestCase):
    def test_blind_counterexample_removes_only_the_contradicted_rule(self):
        labels = ["first", "also_first"]
        report = {"scores":{"first":{"match":3},"also_first":{"match":3,"different":1}},
                  "combinations":[{"labels":labels,"counts":{"match":3}},
                                  {"labels":["also_first"],"counts":{"different":1}}]}
        accepted, _, counted = classify([report],labels + ["unwitnessed"])
        self.assertEqual(accepted,{"first"})
        self.assertEqual(counted,{"match":3})

    def test_predictions_do_not_read_update_or_manager_sequence(self):
        events = [event(27,10,7),event(104,10,999,1),event(104,11,None,2),event(103,12,100),event(27,14,8)]
        measured = candidates(events)
        self.assertEqual([(i,src,seq) for i,src,seq,_ in measured],[(1,0,7),(2,0,7),(3,0,7)])
        for row in events[1:-1]:
            row["m_sequence"] = 777
        self.assertEqual(candidates(events),measured)

    def test_ambiguity_stops_before_the_tick_or_selection(self):
        start = [event(27,10,7),event(104,10,None,1)]
        remainder = [event(104,11,None,2),event(104,11,None,3),event(103,12),event(27,14,8)]
        self.assertEqual([x[0] for x in candidates(start+remainder)],[1])
        self.assertEqual(candidates(start+[event(28,11),event(27,14,8)]),[])
        self.assertEqual(candidates([*start,event(104,10,None,2),event(27,14,8)]),[])

    def test_previous_anchor_requires_consecutive_closed_issue(self):
        history = [event(27,1,6), event(103,2)]
        following = [event(27,4,7),event(104,4,None,1),event(27,9,10)]
        self.assertEqual(candidates(history+following)[0][-1],["0x80108/closed_previous_issue/first"])
        history[-1]["m_state"] = 2
        self.assertEqual(candidates(history+following),[])
