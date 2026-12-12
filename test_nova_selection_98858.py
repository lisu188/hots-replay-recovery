from copy import deepcopy
import unittest

from nova_selection_98858 import require_selection, selection_delta, translate_order


class NovaSelection(unittest.TestCase):
    def setUp(self):
        self.src = (211<<18)|1
        self.dst = (211<<22)|1
        self.event = dict(_eventid=28,_userid={"m_userId":3},_gameloop=81,m_controlGroupId=10,
                          m_delta=selection_delta(75,self.src))
        target = dict(m_tag=self.src,m_snapshotUnitLink=75,m_targetUnitFlags=111,m_timer=0,
                      m_snapshotControlPlayerId=2,m_snapshotUpkeepPlayerId=2,
                      m_snapshotPoint=dict(x=250100,y=301004,z=32768))
        self.row = dict(_eventid=27,m_cmdFlags=256,m_sequence=15,m_otherUnit=None,m_unitGroup=None,
                        m_abil=dict(m_abilLink=551,m_abilCmdIndex=0,m_abilCmdData=None),
                        m_data={"TargetUnit":target})
        self.target = dict(target,m_tag=self.dst,m_snapshotUnitLink=112)

    def test_owner_and_birth(self):
        require_selection(self.event,3,80,75,self.src)
        for field,value in (("_gameloop",80),("_userid",{"m_userId":4}),("m_controlGroupId",1),("_eventid",27)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                require_selection(dict(self.event,**{field:value}),3,80,75,self.src)

    def test_delta(self):
        for field,value in (("m_addUnitTags",[self.src+1]),("m_removeMask",{"ZeroIndices":[]}),
                            ("m_subgroupIndex",1),("m_addSubgroups",[])):
            event = dict(self.event,m_delta=dict(self.event["m_delta"],**{field:value}))
            with self.subTest(field=field), self.assertRaises(ValueError):
                require_selection(event,3,80,75,self.src)
        for key in ("m_unitLink","m_count","m_subgroupPriority","m_intraSubgroupPriority"):
            event = deepcopy(self.event)
            event["m_delta"]["m_addSubgroups"][0][key] += 1
            with self.subTest(field=key), self.assertRaises(ValueError):
                require_selection(event,3,80,75,self.src)

    def test_target_identity(self):
        translated = translate_order(self.row,self.target,self.dst)
        self.assertEqual(translated,dict(self.row,m_vector=None,m_data={"TargetUnit":self.target},
                                         m_abil=dict(self.row["m_abil"],m_abilLink=354)))
        for field in ("m_tag","m_snapshotUnitLink","m_timer","m_snapshotControlPlayerId",
                      "m_snapshotUpkeepPlayerId","m_targetUnitFlags"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                translate_order(self.row,dict(self.target,**{field:self.target[field]+1}),self.dst)
        for key in "xyz":
            wrong = deepcopy(self.target)
            wrong["m_snapshotPoint"][key] += 1
            with self.subTest(coordinate=key), self.assertRaises(ValueError):
                translate_order(self.row,wrong,self.dst)

    def test_no_donor_generation_or_heroic(self):
        control_word = (200<<22)|1
        with self.assertRaises(ValueError):
            translate_order(self.row,dict(self.target,m_tag=control_word),control_word)
        heroic = dict(self.row,m_abil=dict(self.row["m_abil"],m_abilLink=555))
        with self.assertRaises(ValueError):
            translate_order(heroic,self.target,self.dst)


if __name__ == "__main__":
    unittest.main()
