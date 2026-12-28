from copy import deepcopy
from unittest import TestCase
from unittest.mock import Mock, patch

from lane_targets_98858 import decision, project_order
from test_defender_targets_98858 import order


class LaneAttempts(TestCase):
    def test_explicit_must_have_one_prior_translation_and_a_current_example(self):
        src=order(572,256)
        original=deepcopy(src)
        target={"m_snapshotUnitLink":200}
        modes={(3,(572,256)):{(387,256)}}
        proof={"matches":{"Kaelthas/387/256":1}}
        r=project_order(src,3,"HeroKaelthas",target,modes,proof)
        self.assertEqual(r,dict(original,m_abil=dict(src["m_abil"],m_abilLink=387),m_vector=None,
                                m_data={"TargetUnit":target}))
        self.assertEqual(src,original)
        for user,hero,examples in [(3,"HeroGreymane",proof),(5,"HeroKaelthas",proof),
                                    (3,"HeroKaelthas",{"matches":{}})]:
            with self.assertRaises(ValueError):
                project_order(src,user,hero,target,modes,examples)
        for target_modes in ({(387,1048832)}, {(387,256),(389,256)}):
            with self.assertRaises(ValueError):
                project_order(src,3,"HeroKaelthas",target,{(3,(572,256)):target_modes},proof)

    def test_unknown_attack_and_extra_data(self):
        self.assertIsNone(project_order(order(31,256),2,"HeroKaelthas",{}, {},{}))
        row=order(31,256)
        proof={"matches":{"Greymane/26/256":1}}
        mapped={(2,(31,256)):{(26,256)}}
        self.assertEqual(project_order(row,2,"HeroGreymane",{},mapped,proof)["m_abil"]["m_abilLink"],26)
        altered=dict(row,m_abil=dict(row["m_abil"],m_abilCmdData=0))
        with self.assertRaises(ValueError):
            project_order(altered,2,"HeroGreymane",{},mapped,proof)

    def test_implicit_flag_and_width(self):
        row=order()
        modes={(7,(None,1048840)):{(None,524552)}}
        self.assertEqual(project_order(row,7,"HeroBarbarian",{},modes,{}),
                         dict(row,m_cmdFlags=524552,m_vector=None,m_data={"TargetUnit":{}}))
        with self.assertRaises(ValueError):
            project_order(row,7,"HeroBarbarian",{},{(7,(None,1048840)):{(26,524552)}},{})

    def test_birth_owner_and_position_are_independent_requirements(self):
        slot=(55,3)
        label="FootmanMinion"
        pair=(12,12)
        src=dict(m_tag=(55<<18)+3,m_snapshotUnitLink=421,m_targetUnitFlags=111,m_timer=0,
                 m_snapshotControlPlayerId=12,m_snapshotUpkeepPlayerId=12,m_snapshotPoint=dict(x=1,y=2,z=3))
        owner=Mock()
        owner.lookup.return_value=(pair,"alive")
        points={0:[(1,2,3)]}
        geometry=(owner,{(slot,6):points},{label:{421}},{421:{label}},None,None,None,{},10,None)
        def run(s=src,t=6,who=pair,groups=({slot},set(),set()),born=5):
            return decision(s,(slot,label,who),t,{slot:[(born,label,12,True)]},
                            geometry,groups,{label:201},12)
        self.assertEqual(run(t=10),("outside_match",None))
        self.assertEqual(run(groups=(set(),{slot},set())),("first_wave",None))
        self.assertEqual(run(groups=(set(),set(),{slot})),("displaced_spawn",None))
        self.assertEqual(run(who=(11,11)),("allied",None))
        for bad in (dict(m_tag=(55<<18)+4),dict(m_timer=3),dict(m_snapshotUpkeepPlayerId=11)):
            with self.assertRaises(ValueError):
                run(s={**src,**bad})
        with self.assertRaises(ValueError):
            run(born=6)
        with patch("lane_targets_98858.grounded",return_value="different_height") as test:
            self.assertEqual(run(),("different_height",None))
            test.return_value="fractional"
            self.assertEqual(run(),("fractional",dict(src,m_tag=(55<<22)+3,m_snapshotUnitLink=201)))
            points[1]=[(1,2,4)]
            self.assertEqual(run(),("same_tick",None))
        owner.lookup.return_value=(pair,"dead")
        with self.assertRaises(ValueError):
            run()
