from unittest import TestCase

from ability_retention_controls_98858 import aggregate, explicit, histories, identify


class IndexedRetentionTests(TestCase):
    def test_masking_and_key_boundaries(self):
        rows=[(0,0,27,1),(1,3,103,1),(2,6,104,4),(3,7,27,2),
              (4,9,27,3),(5,9,27,3),(6,11,27,4),(7,12,27,5),(8,13,105,5)]
        found=list(histories(rows))
        self.assertEqual([(r[3],[s[0] for s in refs]) for r,refs in found],
                         [(1,[1]),(2,[]),(5,[8])])

    def test_presence_in_all_delta_widths(self):
        for start,(tag,byte,selection) in enumerate(((0,5,64),(1,6,64),(2,7,64),(3,9,1))):
            a=bytearray(16)
            a[start]=tag
            self.assertFalse(explicit(a,start))
            a[start+byte]=selection
            self.assertTrue(explicit(a,start))

    def test_command_shape(self):
        ability=dict(m_abilLink=26,m_abilCmdIndex=0,m_abilCmdData=None)
        r=dict(m_abil=ability,m_vector=None,m_otherUnit=None,m_unitGroup=None,
               m_cmdFlags=0x100,m_data={"TargetUnit":{}})
        self.assertEqual(identify(r),(26,256,"TargetUnit"))
        self.assertIsNone(identify(dict(r,m_otherUnit=0)))
        self.assertIsNone(identify(dict(r,m_abil=dict(ability,m_abilCmdIndex=1))))
        self.assertIsNone(identify(dict(r,m_abil=dict(ability,m_abilCmdData=0))))
        with self.assertRaises(ValueError):
            identify(dict(r,m_abil=None))

    def test_games_are_distinct_from_orders(self):
        samples=[dict(totals={"held":5},modes={"a":{"orders":4},"b":{"orders":1}}),
                 dict(totals={"held":3},modes={"a":{"orders":3}})]
        totals=aggregate(samples)
        self.assertEqual(totals["totals"],{"held":8})
        self.assertEqual(totals["modes"]["a"],{"orders":7,"games":2})
        self.assertEqual(totals["modes"]["b"],{"orders":1,"games":1})

    def test_summary_separates_historical_exceptions_from_relevant_modes(self):
        from ability_retention_summary_98858 import reduce_group
        cases={"26/256/TargetUnit":dict(orders=5,games=2),
               "701/256/TargetPoint":dict(orders=3,used=1,games=2),
               "261/524544/TargetUnit":dict(orders=2,used=2,games=1)}
        totals=dict(clear=8,clear_used=1,held=2,held_used=2)
        group=dict(games=2,modes=cases,totals=totals)
        reduced=reduce_group(group)
        self.assertEqual(list(reduced["relevant"]),["26/256/TargetUnit"])
        self.assertEqual(list(reduced["exceptions"]),["701/256/TargetPoint"])
        for bad in (dict(group,games=1),dict(group,totals=dict(totals,held=3))):
            with self.assertRaises(ValueError):
                reduce_group(bad)
        cases["701/256/TargetPoint"]["used"]=4
        totals["clear_used"]=4
        with self.assertRaises(ValueError):
            reduce_group(group)
