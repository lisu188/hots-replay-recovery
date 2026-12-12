"""Focused shape, selection, timing and sequence regressions for hero attachments."""
import unittest
from abathur_attach_98858 import follow, fresh_keys, mode


def order(link=166):
    return dict(m_abil=dict(m_abilLink=link,m_abilCmdIndex=0,m_abilCmdData=None),
                m_cmdFlags=256,m_data={"TargetUnit":{}},m_unitGroup=None,m_otherUnit=None)


def delta(bits=18):
    return dict(m_removeMask={"None":None},m_subgroupIndex=0,m_addUnitTags=[(17<<bits)|2],
                m_addSubgroups=[dict(m_unitLink=438 if bits==22 else 302,
                                     m_subgroupPriority=9,m_intraSubgroupPriority=1,m_count=1)])


class Attach(unittest.TestCase):
    def test_exact_modes(self):
        for link in (166,199):
            self.assertTrue(mode(order(link),link))
            self.assertFalse(mode(order(link+1),link))
            self.assertFalse(mode(dict(order(link),m_cmdFlags=0x100100),link))

    def test_shape(self):
        for field,value in (("m_vector",{}),("m_otherUnit",1),("m_unitGroup",1),("m_data",{"None":None})):
            self.assertFalse(mode(dict(order(),**{field:value}),166))

    def test_subcommands(self):
        for key in ("m_abilCmdIndex","m_abilCmdData"):
            r=order()
            r["m_abil"][key]=1
            self.assertFalse(mode(r,166))

    def test_latency(self):
        for d in range(5):
            for bits in (18,22):
                self.assertEqual(follow(100,(17,2),100+d,delta(bits),bits),d in (2,3))

    def test_generation(self):
        self.assertFalse(follow(100,(17,3),102,delta(),18))
        self.assertFalse(follow(100,(18,2),102,delta(),18))
        self.assertFalse(follow(100,(17,2),102,delta(22),18))

    def test_subgroup_identity(self):
        for name in ("m_unitLink","m_count","m_subgroupPriority","m_intraSubgroupPriority"):
            choice=delta()
            choice["m_addSubgroups"][0][name]+=1
            self.assertFalse(follow(100,(17,2),102,choice,18))

    def test_single_addition(self):
        for field,value in (("m_removeMask",{"Mask":(1,1)}),("m_subgroupIndex",1),
                            ("m_addUnitTags",[(17<<18)|2,999])):
            self.assertFalse(follow(100,(17,2),102,dict(delta(),**{field:value}),18))

    def test_reference_history(self):
        events=[(27,1),(105,1),(27,2),(27,5),(103,None),(27,4),(27,7),(104,7)]
        items=[(i,dict(_eventid=k,m_sequence=n)) for i,(k,n) in enumerate(events)]
        self.assertEqual(list(fresh_keys(items)),[2,3])


if __name__=="__main__":
    unittest.main()
