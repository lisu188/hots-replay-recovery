import unittest

from point_runs_98858 import forecast


def issue(t,seq):
    return dict(_eventid=27,_gameloop=t,m_sequence=seq,m_abil=None,m_cmdFlags=0x80108,
                m_data={"TargetPoint":{"x":1,"y":1,"z":0}},m_otherUnit=None,m_unitGroup=None,
                _userid={"m_userId":3})


def point(t,seq):
    return dict(_eventid=104,_gameloop=t,m_sequence=seq,_userid={"m_userId":3})


def predict(rows,parent=None):
    return [(i,issuer,seed,previous,seq,depth) for i,r,pr,f,issuer,seed,previous,seq,depth
            in forecast([(i,r,0,b"") for i,r in enumerate(rows)],False,parent)]


class HiddenPointSequenceTests(unittest.TestCase):
    def test_internal_values_cannot_change_predictions(self):
        baseline=predict([issue(2,7),point(2,7),point(4,7),point(6,7),point(8,7)])
        self.assertEqual(baseline,predict([issue(2,7),point(2,7),point(4,0),point(6,100),point(8,None)]))
        self.assertEqual(baseline[-1],(4,0,1,3,7,3))

    def test_an_existing_anchor_is_required_for_source_projection(self):
        src=[issue(2,7),point(2,7),point(4,7),point(6,None)]
        self.assertFalse(predict(src,{0:src[0]}))
        self.assertEqual(predict(src,{0:src[0],2:src[2]}),[(3,0,2,2,7,1)])

    def test_same_loop_conflict_stops_unseeded_source_run(self):
        src=[issue(2,7),point(2,7),point(4,None),point(4,None),point(6,None)]
        self.assertFalse(predict(src,{0:src[0],1:src[1]}))


if __name__=="__main__":
    unittest.main()
