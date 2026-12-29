"""Synthetic setups. No recording or private file is needed."""
import unittest

from setup_cohort_98858 import checksum_pairs, fields, without_example


def description(colour=(16, 512), amm=False, **options):
    return dict(m_gameOptions=dict(m_amm=amm, **options), m_randomValue=7, m_gameSpeed=4,
                m_slotDescriptions=[dict(m_allowedColors=list(colour)), dict(m_allowedColors=[16, 256])])


class SetupCohort(unittest.TestCase):
    def test_values_of_one_match_are_left_out(self):
        self.assertEqual(fields(description()), {"m_gameSpeed": 4, "m_gameOptions.m_amm": False,
                                                 "m_slotDescriptions.m_allowedColors": [[16, 512], [16, 256]]})

    def test_reports_origin_of_values_without_an_example(self):
        target = fields(description(colour=(16, 1024), amm=True, m_ammId=50001))
        source = fields(description(colour=(16, 1024), amm=True))
        cohort = [fields(description(m_ammId=None))] * 3
        quick = [(95301, fields(description(amm=True, m_ammId=50001))), (98285, fields(description(amm=True, m_ammId=50051)))]
        rows = {r["field"]: r for r in without_example(target, source, cohort, quick)}
        self.assertEqual(set(rows), {"m_gameOptions.m_amm", "m_gameOptions.m_ammId", "m_slotDescriptions.m_allowedColors"})
        self.assertTrue(rows["m_gameOptions.m_amm"]["kept_from_2016"])
        self.assertTrue(rows["m_slotDescriptions.m_allowedColors"]["kept_from_2016"])
        self.assertEqual((rows["m_gameOptions.m_ammId"]["kept_from_2016"], rows["m_gameOptions.m_ammId"]["in_2016"]), (False, "absent"))
        self.assertEqual({k: r["in_quick_matches"] for k, r in rows.items()}, {
            "m_gameOptions.m_amm": [95301, 98285], "m_gameOptions.m_ammId": [95301], "m_slotDescriptions.m_allowedColors": []})

    def test_one_example_is_enough(self):
        target = fields(description(amm=True))
        self.assertEqual(without_example(target, target, [fields(description()), fields(description(amm=True))]), [])

    def test_each_resource_list_needs_one_pair_of_its_own(self):
        rows = [(("a", "b"), 1, 2, "X"), (("a", "b"), 1, 2, "Y"), (("a", "c"), 3, 4, "Z")]
        self.assertEqual([(r["recordings"], r["titles"], r["mod_checksum"]) for r in checksum_pairs(rows)],
                         [(2, ["X", "Y"], "0x1"), (1, ["Z"], "0x3")])
        with self.assertRaises(ValueError):
            checksum_pairs(rows + [(("a", "b"), 9, 2, "X")])
        with self.assertRaises(ValueError):
            checksum_pairs(rows + [(("b", "a"), 1, 2, "X")])


if __name__ == "__main__":
    unittest.main()
