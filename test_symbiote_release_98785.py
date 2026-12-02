import unittest

from symbiote_release_98785 import Life, ending, simple


class SymbioteReleaseTests(unittest.TestCase):
    def test_exact_owned_generation_must_be_live_and_end_next_loop(self):
        earlier=Life((64,12),2,7,False)
        current=Life((64,13),11,20,False)
        self.assertEqual(ending([earlier,current],19),current)
        for tick in (7,10,11,18,20):
            with self.subTest(tick=tick):
                self.assertIsNone(ending([earlier,current],tick))

    def test_multiple_live_summons_do_not_identify_a_cancel(self):
        self.assertIsNone(ending([Life((7,1),2,8,False),Life((8,2),1,14,False)],7))

    def test_killer_report_excludes_the_death_as_direct_evidence(self):
        self.assertIsNone(ending([Life((7,1),2,8,True)],7))

    def test_optional_command_fields_and_target_shape(self):
        ability={"m_abilLink":165,"m_abilCmdIndex":0,"m_abilCmdData":None}
        row=dict(m_data={"None":None},m_abil=ability,m_otherUnit=None,m_unitGroup=None,m_sequence=0)
        self.assertTrue(simple(row))
        for changed in ({"m_data":{"TargetPoint":{"x":1,"y":1}}},{"m_otherUnit":12},{"m_unitGroup":0},
                        {"m_sequence":None},{"m_vector":{}},{"m_abil":None},
                        {"m_abil":{**ability,"m_abilCmdData":0}},{"m_abil":{**ability,"m_abilCmdIndex":1}}):
            with self.subTest(changed=changed):
                self.assertFalse(simple({**row,**changed}))


if __name__=="__main__":
    unittest.main()
