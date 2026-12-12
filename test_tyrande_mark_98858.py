"""Synthetic negative controls for Hunter's Mark inference."""
from collections import Counter
from unittest import TestCase,main

from audit_tyrande_mark_98858 import role
from tyrande_mark_98858 import confirm,fresh_keys,primary
from tyrande_mark_controls_98858 import CURRENT,OLD,ROOT


def keys(pairs):
    return list(fresh_keys([(i,dict(_eventid=k,m_sequence=s)) for i,(k,s) in enumerate(pairs)]))


def evidence():
    samples={}
    for k in set(OLD)|set(CURRENT):
        mark,heal=(115,351) if k in OLD else (668,674)
        samples[k]=dict(roles={f"{mark}/enemy":1,f"{heal}/ally":2},hero_modes={"256":1})
    return dict(cases=samples,current_root=ROOT)


class TestMark(TestCase):
    def test_role_is_derived(self):
        self.assertEqual(role(Counter({(115,True):14,(31,True):2,(351,False):21}),31),115)
        self.assertEqual(role(Counter({(668,True):2,(26,True):1,(674,False):4}),26),668)

    def test_active_alias(self):
        with self.assertRaisesRegex(ValueError,"Ambiguous opponent"):
            role(Counter({(668,True):10,(669,True):1}),26)

    def test_side_conflict(self):
        with self.assertRaisesRegex(ValueError,"Mixed"):
            role(Counter({(668,True):10,(668,False):1}),26)

    def test_mode(self):
        data=evidence()
        self.assertEqual(confirm(data),3)
        for k in CURRENT:
            data["cases"][k]["hero_modes"]={"1048832":40}
        self.assertEqual(confirm(data),0)

    def test_classification(self):
        row=dict(m_data={"TargetUnit":{}},m_cmdFlags=256,
                 m_abil=dict(m_abilLink=115,m_abilCmdData=None,m_abilCmdIndex=0))
        self.assertTrue(primary(row))
        for change in (dict(m_cmdFlags=2097408),dict(m_otherUnit=7),dict(m_vector={}),
                       dict(m_abil=dict(row["m_abil"],m_abilCmdIndex=4)),
                       dict(m_abil=dict(row["m_abil"],m_abilLink=365)),
                       dict(m_data={"TargetPoint":{}})):
            self.assertFalse(primary(dict(row,**change)))

    def test_reference_alias(self):
        for other in (27,103,104,105):
            self.assertEqual(keys([(27,1),(other,1)]),[])

    def test_physical_gap(self):
        self.assertEqual(keys([(105,100),(27,102),(27,101),(103,None)]),[1])

    def test_wrong_role_evidence(self):
        data=evidence()
        data["cases"][next(iter(OLD))]["roles"]["115/ally"]=1
        with self.assertRaisesRegex(ValueError,"Target-side"):
            confirm(data)


if __name__=="__main__":
    main()
