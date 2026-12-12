import unittest
from copy import deepcopy

from darkflight_targets_98858 import ability_mode, translated


class DarkflightTargets(unittest.TestCase):
    def setUp(self):
        self.src = dict(m_tag=(231<<18)|1,m_targetUnitFlags=111,m_timer=0,m_snapshotUnitLink=64,
                        m_snapshotControlPlayerId=6,m_snapshotUpkeepPlayerId=6,
                        m_snapshotPoint=dict(x=181731,y=270985,z=36512))
        self.new = dict(self.src,m_tag=(231<<22)|1,m_snapshotUnitLink=470)
        self.row = dict(_eventid=27,m_cmdFlags=256,m_sequence=18,m_otherUnit=None,m_unitGroup=None,
                        m_abil=dict(m_abilLink=551,m_abilCmdIndex=0,m_abilCmdData=None),
                        m_data={"TargetUnit":self.src})
        self.controls = {"case":{"forms":{"Darkflight/256":48,"GoForTheThroat/1048832":4}}}
        self.modes = {(551,256):{(354,256)},(555,2097408):{(357,1048832)}}

    def test_exact_translation(self):
        original = deepcopy(self.row)
        self.assertEqual(ability_mode(self.row,self.modes,self.controls),(354,256))
        self.assertEqual(translated(self.row,self.new),
                         dict(original,m_vector=None,m_abil=dict(original["m_abil"],m_abilLink=354),
                              m_data={"TargetUnit":self.new}))
        self.assertEqual(self.row,original)

    def test_both_witnesses_required(self):
        self.assertIsNone(ability_mode(self.row,{},self.controls))
        self.assertIsNone(ability_mode(self.row,self.modes,{}))
        self.modes[551,256].add((357,256))
        self.assertIsNone(ability_mode(self.row,self.modes,self.controls))

    def test_heroic_flag_is_not_transferable(self):
        heroic = dict(self.row,m_abil=dict(self.row["m_abil"],m_abilLink=555))
        self.modes[555,256] = {(357,256)}
        self.assertIsNone(ability_mode(heroic,self.modes,self.controls))
        self.assertEqual(ability_mode(dict(heroic,m_cmdFlags=2097408),self.modes,self.controls),(357,1048832))
        with self.assertRaises(ValueError):
            translated(heroic,self.new)

    def test_changes_rejected(self):
        for field in ("m_snapshotControlPlayerId","m_snapshotUpkeepPlayerId","m_targetUnitFlags",
                      "m_timer","m_snapshotUnitLink","m_tag"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                translated(self.row,dict(self.new,**{field:self.new[field]+1}))
        for c in "xyz":
            corrupted = deepcopy(self.new)
            corrupted["m_snapshotPoint"][c] += 1
            with self.subTest(c=c), self.assertRaises(ValueError):
                translated(self.row,corrupted)
        for field,value in (("m_sequence",0),("m_cmdFlags",2097408),("m_unitGroup",0),("m_otherUnit",1)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                translated(dict(self.row,**{field:value}),self.new)


if __name__ == "__main__":
    unittest.main()
