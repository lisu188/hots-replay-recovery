from collections import Counter
import unittest

from audit_stop_orders_98858 import identify
from stop_orders_98858 import exact, evidence, OLD, CURRENT


class StopOrdersTest(unittest.TestCase):
    def test_only_ordinary_primary(self):
        r=dict(m_abil=dict(m_abilLink=23,m_abilCmdIndex=0,m_abilCmdData=None),
               m_data={"None":None},m_cmdFlags=256,m_sequence=13,m_unitGroup=None,m_otherUnit=None)
        self.assertTrue(exact(r))
        for name,value in (("m_abilLink",22),("m_abilCmdIndex",1),("m_abilCmdIndex",3),
                           ("m_abilCmdIndex",4),("m_abilCmdData",0)):
            self.assertFalse(exact(dict(r,m_abil=dict(r["m_abil"],**{name:value}))))
        for name,value in (("m_cmdFlags",260),("m_cmdFlags",33554688),("m_sequence",0),("m_sequence",None),
                           ("m_unitGroup",1),("m_vector",{}),("m_otherUnit",1),("m_data",{"Data":0})):
            self.assertFalse(exact(dict(r,**{name:value})))

    def test_role_needs_unique_split(self):
        for old,indices,extra in ((True,[0,3,4],(4,260)),(False,[0,1],(1,33554688))):
            def case(n):
                return old,Counter((n,i,True) for i in indices),Counter([(n,0,256),(n,*extra)])
            self.assertEqual(identify([case(91)],old),(91,1))
            with self.assertRaises(ValueError):
                identify([case(91),case(23)],old)
            sample=case(91)
            sample[1][91,0,False]+=1
            with self.assertRaises(ValueError):
                identify([sample],old)
            sample=case(91)
            del sample[2][91,0,256]
            with self.assertRaises(ValueError):
                identify([sample],old)

    def test_controls_require_same_actor_and_distinct_indices(self):
        entries={key:dict(physical=Counter(),greymane=Counter()) for key in OLD|CURRENT}
        old=entries[next(iter(OLD))]
        new=entries[next(iter(CURRENT))]
        old["physical"].update(("23/0/256","23/3/260","23/4/260"))
        new["physical"].update(("23/0/256","23/1/33554688","22/3/256","22/4/33554688"))
        old["greymane"].update(("23/0/256","23/4/260"))
        new["greymane"].update(("23/0/256","23/1/33554688"))
        evidence(entries)
        new["greymane"]["23/0/256"]=0
        with self.assertRaises(ValueError):
            evidence(entries)
        new["greymane"]["23/0/256"]=1
        new["physical"]["23/4/260"]=1
        with self.assertRaises(ValueError):
            evidence(entries)


if __name__=="__main__":
    unittest.main()
