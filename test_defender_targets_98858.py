from copy import deepcopy
from unittest import TestCase

from defender_targets_98858 import exact_repeat, mode, reused, translate


def order(link=None,flags=1048840,key=33):
    a=None if link is None else dict(m_abilLink=link,m_abilCmdIndex=0,m_abilCmdData=None)
    return dict(_eventid=27,_gameloop=42,m_abil=a,m_cmdFlags=flags,m_sequence=key,m_unitGroup=None,
                m_otherUnit=None,m_data=dict(TargetUnit=dict(m_snapshotUnitLink=527)))


class DefenderAttempts(TestCase):
    def test_isolated_repeat_requires_exact_pair(self):
        a=order()
        b=dict(a,_gameloop=45)
        pair=[(4,a),(6,b)]
        self.assertEqual(reused(pair),{33:pair})
        self.assertTrue(exact_repeat(pair))
        for bad in (dict(b,_gameloop=46),dict(b,_gameloop=42),dict(b,m_sequence=1),
                    dict(b,m_data={"TargetUnit":{}}),dict(b,m_cmdFlags=0)):
            self.assertFalse(exact_repeat([(4,a),(6,bad)]))
        for kind in (103,104,105,27):
            extra=(7,dict(_eventid=kind,m_sequence=33))
            self.assertFalse(exact_repeat(reused(pair+[extra])[33]))
        self.assertNotIn(33,reused([(4,a),(6,dict(b,m_sequence=2))]))

    def test_attempts_keep_issuer_mapping_and_absence(self):
        raw=order()
        copy=deepcopy(raw)
        mapped={(9,(None,1048840)):{(None,524552)}}
        target={"m_snapshotUnitLink":290}
        r=translate(raw,"HeroBarbarian",9,target,mapped,{})
        self.assertEqual(r,dict(copy,m_cmdFlags=524552,m_vector=None,m_data=dict(TargetUnit=target)))
        self.assertEqual(raw,copy)
        with self.assertRaises(ValueError):
            translate(raw,"HeroBarbarian",8,target,mapped,{})
        mapped[9,(None,1048840)].add((None,256))
        with self.assertRaises(ValueError):
            translate(raw,"HeroBarbarian",9,target,mapped,{})

    def test_missing_attack_and_wrong_ability_modes_stay_out(self):
        self.assertIsNone(translate(order(31,256),"HeroKaelthas",3,{}, {},{}))
        row=order(572,256)
        modes={(3,(572,256)):{(387,256)}}
        current={"Kaelthas/387/256":1}
        self.assertEqual(mode(translate(row,"HeroKaelthas",3,{},modes,current)),(387,256))
        for change in (dict(m_otherUnit=0),dict(m_unitGroup=0),dict(m_vector=0),
                       dict(m_abil=dict(row["m_abil"],m_abilCmdIndex=1)),
                       dict(m_abil=dict(row["m_abil"],m_abilCmdData=1))):
            with self.assertRaises(ValueError):
                translate({**row,**change},"HeroKaelthas",3,{},modes,current)
        with self.assertRaises(ValueError):
            translate(row,"HeroKaelthas",3,{},modes,{})

    def test_current_quick_cast_modes(self):
        for h,a,b in (("Barbarian",261,261),("Greymane",551,354),("Kaelthas",572,387)):
            modes={(2,(a,2097408)):{(b,1048832)}}
            current={f"{h}/{b}/1048832":1}
            self.assertEqual(mode(translate(order(a,2097408),"Hero"+h,2,{},modes,current)),(b,1048832))
