from unittest import TestCase

from merc_laner_births_98858 import BEACON, GIANT, HELPER, SIEGE, masked, measure, predict


def event(kind,t,slot,name=b"",x=0,y=0,owner=15):
    return dict(_eventid=kind,_gameloop=t,m_unitTagIndex=slot,m_unitTagRecycle=1,
                _event="T.SUnitBornEvent" if kind==1 else "T.Other",m_unitTypeName=name,
                m_x=x,m_y=y,m_controlPlayerId=owner,m_upkeepPlayerId=owner)


def siege():
    camps={1:("SiegeGiants",(12,20),None)}
    slots={(GIANT,10,20):1,(GIANT,14,20):1}
    rows=[event(1,0,1,BEACON,12,20),event(1,2,2,GIANT.encode(),10,20),event(1,2,3,GIANT.encode(),14,20),
          event(2,5,3,x=11,y=19),event(1,5,4,HELPER,11,19),event(2,8,2,x=10,y=20),
          event(1,8,5,HELPER,10,20),event(3,10,1,owner=11),event(1,11,7,SIEGE.encode(),10,20,11),
          event(2,11,5,x=10,y=20),event(1,11,8,SIEGE.encode(),11,19,11),event(2,11,4,x=11,y=19)]
    return rows,camps,slots


class MercenaryBirths(TestCase):
    def test_move_and_permutation(self):
        rows,camps,slots=siege()
        result=measure(rows,camps,slots)
        self.assertEqual(result["predicted"],dict(matched=2,extra=0,missing=0))
        self.assertEqual(result["fixed_only"],dict(matched=1,extra=1,missing=1))
        self.assertTrue(result["exact_helpers"])
        self.assertEqual(result["matched_ordered_removals"],2)
        self.assertEqual([r["m_unitTagIndex"] for r in masked(rows)],[1,2,3,3,2,1])
        self.assertEqual(predict(list(masked(rows[:-4])),camps,slots),
                         predict(list(masked(rows)),camps,slots))
        rows[9],rows[11]=rows[11],rows[9]
        uncertain=measure(rows,camps,slots)
        self.assertEqual(uncertain["predicted"],result["predicted"])
        self.assertFalse(uncertain["exact_helpers"])

    def test_split_owner_and_generation(self):
        for i,k in ((7,"m_upkeepPlayerId"),(3,"m_unitTagRecycle")):
            rows,camps,slots=siege()
            rows[i][k]+=1
            with self.assertRaises(ValueError):
                predict(list(masked(rows)),camps,slots)

    def test_same_tile_preserves_multiplicity(self):
        rows,camps,slots=siege()
        rows[3].update(m_x=10,m_y=20)
        computed,n=predict(list(masked(rows)),camps,slots)
        self.assertEqual(n,1)
        self.assertEqual(computed,{(11,SIEGE,10,20,11,11):2})

    def test_team_and_clock_are_earlier_evidence(self):
        rows,camps,slots=siege()
        for key in ("m_x","_gameloop","m_controlPlayerId","m_upkeepPlayerId"):
            altered=rows.copy()
            altered[8]=dict(rows[8],**{key:rows[8][key]+1})
            self.assertEqual(measure(altered,camps,slots)["predicted"],dict(matched=1,extra=1,missing=1))

    def test_knights_use_author_positions(self):
        camps={1:("Knights",(12,20),None)}
        slots={("MercDefenderMeleeKnight",i,20):1 for i in range(3)}
        slots["MercDefenderRangedMage",3,20]=1
        inputs=[event(1,0,1,BEACON,12,20),event(3,6,1,owner=12)]
        result,count=predict(inputs,camps,slots)
        self.assertEqual((count,result.total()),(1,4))
        self.assertEqual(result[7,"MercLanerRangedMage",3,20,12,12],1)
