from collections import Counter
from copy import deepcopy
from unittest import TestCase

from december_unit_endings_98858 import predict
from historical_unit_endings_98858 import score as historical_score
from ordinary_closures_98858 import unit_endings
from unit_next_controls_98858 import score


def sample():
    src = dict(m_tag=(19<<18)|1,m_targetUnitFlags=111,m_timer=0,m_snapshotUnitLink=80,
               m_snapshotControlPlayerId=2,m_snapshotUpkeepPlayerId=2,m_snapshotPoint=dict(x=1,y=2,z=3))
    order = dict(_eventid=27,m_data={"TargetUnit":src},m_cmdFlags=0x100108,m_abil=None,
                 m_unitGroup=None,m_otherUnit=None,m_sequence=11,_gameloop=18)
    rows = [
        (2,dict(_eventid=103,m_sequence=None,m_state=0,_gameloop=15)),
        (3,order),
        (4,dict(_eventid=105,m_sequence=None,m_target=deepcopy(src),_gameloop=19)),
        (5,dict(_eventid=103,m_sequence=None,m_state=0,_gameloop=19)),
        (6,dict(_eventid=104,m_sequence=12,_gameloop=20)),
        (7,dict(_eventid=103,m_sequence=12,m_state=2,_gameloop=20))]
    target = dict(src,m_tag=(19<<22)|1,m_snapshotUnitLink=93)
    parent = {3:dict(order,m_data={"TargetUnit":target},m_cmdFlags=0x80108,m_vector=None)}
    return rows,parent


def accepted(rows,parent):
    return list(unit_endings(rows,parent,{11:[3]},Counter()))


class ClosingTests(TestCase):
    def test_exact_or_moving(self):
        rows,parent = sample()
        for x in (1,900):
            rows[2][1]["m_target"]["m_snapshotPoint"]["x"] = x
            (window,offset), = accepted(rows,parent)
            self.assertEqual(window[offset][0],5)
            self.assertEqual(window[0][1]["m_sequence"],11)
            self.assertIsNone(rows[2][1]["m_sequence"])

    def test_historical_counts_expose_missing_extra_and_early(self):
        rows,_ = sample()
        mutations = {"missing":rows[:3]+rows[4:],"multiple":rows[:4]+[rows[3]]+rows[4:],
                     "premature":rows[:2]+[rows[3],rows[2]]+rows[4:]}
        for k,r in mutations.items():
            self.assertEqual(historical_score(r)["spaced_same_metadata"][k],1)
            self.assertFalse(accepted(r,sample()[1]))

    def test_reject_different_tag_or_owner(self):
        rows,parent = sample()
        rows[2][1]["m_target"]["m_tag"] += 1
        self.assertFalse(accepted(rows,parent))
        rows,parent = sample()
        parent[3]["m_data"]["TargetUnit"]["m_snapshotUpkeepPlayerId"] += 1
        self.assertFalse(accepted(rows,parent))

    def test_key_gap_and_reuse(self):
        for j,k,v in ((0,"_gameloop",16),(2,"m_sequence",11),(3,"_gameloop",20),
                      (5,"m_state",1),(4,"m_sequence",14)):
            rows,parent = sample()
            rows[j][1][k] = v
            self.assertFalse(accepted(rows,parent))
        rows,parent = sample()
        self.assertFalse(accepted(rows+[rows[1]],parent))

    def test_masked_scoring(self):
        for actual,label in ((None,"unlabelled_close"),(22,"wrong_close"),(11,"labelled_close")):
            full = [(1,10,103,10,None,0),(2,13,27,11,None,None),
                    (3,14,105,11,None,None),(4,14,103,actual,None,0),(5,16,27,12,None,None)]
            c = score(full,lambda x:("U",None,(111,0,100+x[0])),lambda _:None,endings=True)
            self.assertEqual(c["only105_spaced_"+label],1)
            self.assertEqual(c["only105_spaced_wrong_close"],int(actual==22))

    def test_reverse_scan(self):
        rows = [(10,103,None,None,0),(13,27,11,"TargetUnit",None),(14,105,None,None,None),
                (15,103,None,None,0),(16,27,12,"TargetPoint",None)]
        self.assertEqual(list(predict(rows)),[(1,3,4,11,3)])
        rows[2] = (14,104,None,None,None)
        self.assertFalse(list(predict(rows)))
