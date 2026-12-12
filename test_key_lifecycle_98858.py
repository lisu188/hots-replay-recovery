import unittest

from key_lifecycle_98858 import Event, audit, starts


def row(i, kind=27, key=1, user=0, state=0):
    return Event(i, 100, user, kind, key, state if kind == 103 else None)


class LifecycleTest(unittest.TestCase):
    def test_return_and_interposed_different_user(self):
        src = [row(0), row(1,104), row(2,key=2), row(3,user=1), row(4)]
        report = audit(src, src[:2] + src[3:])
        self.assertEqual(report["one_prior_issuer"], 1)
        self.assertEqual(report["multiple_prior_issuers"], 0)
        self.assertEqual(report["repeated_order_keys"], 1)
        self.assertEqual(report["references_on_repeated_source_key"], 1)
        self.assertEqual(report["missing_other_key_orders_in_return_windows"], 1)
        self.assertEqual(audit(src,src)["interposed_order"], 1)

    def test_reissue_resets_old_close_without_hiding_ambiguity(self):
        seq = [row(0),row(1,103),row(2),row(3,105),row(4,103)]
        report = audit(seq,seq)
        self.assertEqual(report["closed_order_segments"],2)
        self.assertEqual(report["duplicate_close"],0)
        self.assertEqual(report["update_after_close"],0)
        self.assertEqual(report["multiple_prior_issuers"],2)

    def test_same_tick_physical_order(self):
        seq = [row(0,104),row(1,103),row(2),row(3,103),row(4,103),row(5,105)]
        report = audit(seq,seq)
        for label in ("orphan_close","orphan_update","duplicate_close","update_after_close"):
            self.assertEqual(report[label],1)

    def test_missing_issuer_and_synthetic_collision(self):
        src = [row(0),row(1),row(2,104)]
        report = audit(src,[src[0],src[2]])
        self.assertEqual(report["different_latest_source_issuer"],1)
        self.assertEqual(audit(src[:1],[row(1)])["conditional_order_reuses_source_key"],1)

    def test_other_user_missing_key_and_state(self):
        seq = [row(0),row(1,104,user=1),row(2,103,key=None),row(3,103,state=2),row(4,105)]
        report = audit(seq,seq)
        for label in ("orphan_update","missing_key","nonzero_manager","one_prior_issuer"):
            self.assertEqual(report[label],1)
        self.assertEqual(report["update_after_close"],0)

    def test_many_to_one_ordinal_and_bad_order(self):
        self.assertEqual(starts([None,0,0,1,0,None,2],3),[1,3,6])
        with self.assertRaises(ValueError):
            starts([0,2,1],3)
        with self.assertRaises(ValueError):
            audit([], [row(1),row(0)])


if __name__ == "__main__":
    unittest.main()
