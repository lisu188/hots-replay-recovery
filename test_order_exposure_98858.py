import unittest

from order_exposure_98858 import adjacent, bounded, histories, observe, relation


P = ("P",(1,2,-3))
Q = ("P",(2,2,-3))
U = ("U",(1,2,-3),(111,0,45,321,7,7))


def history(*suffix):
    rows = [(0,27,1,None),(3,103,1,0),(6,27,2,None),*suffix]
    return [(i,t,k,key,None,state) for i,(t,k,key,state) in enumerate(rows)]


class ExposureTest(unittest.TestCase):
    def test_multiple_changes_same_tick(self):
        rows = history((6,104,2,None),(6,105,2,None),(7,105,2,None))
        self.assertEqual(list(histories(rows)),[(0,2,3,True,[3,4])])
        labels = observe(rows,2,P,U,[(3,Q),(4,U)])
        self.assertIn("now_cross",labels)
        self.assertIn("any_exact_now",labels)
        self.assertNotIn("now_exact",labels)

    def test_skip_other_keys_stop_at_manager(self):
        rows = history((6,105,1,None),(6,103,1,0),(7,104,2,None),(7,103,2,2),(8,105,2,None))
        self.assertEqual(list(histories(rows)),[(0,2,3,True,[5])])
        labels = observe(rows,2,Q,P,[(5,Q)])
        self.assertIn("later_moved",labels)
        self.assertIn("later_physical_manager2",labels)
        self.assertNotIn("later_next_filtered",labels)

    def test_close_then_update_is_outside(self):
        rows = history((6,103,2,0),(6,105,2,None))
        self.assertEqual(list(histories(rows)),[(0,2,3,True,())])

    def test_reset_and_duplicate(self):
        for kind in (25,101,102):
            rows = history((6,kind,None,None),(6,105,2,None),(8,27,3,None))
            self.assertEqual(list(histories(rows)),[(0,2,3,True,())])
        self.assertFalse(list(histories(history((8,27,2,None)))))

    def test_boundary_does_not_read_update_or_close_key(self):
        for update,close in ((None,None),(321,123),(2,2)):
            self.assertTrue(bounded(history((6,105,update,None),(6,103,close,0),(7,27,3,None)),2))
        self.assertFalse(bounded(history((6,103,2,0),(6,27,3,None)),2))
        self.assertFalse(bounded(history((6,103,2,0),(7,27,4,None)),2))

    def test_full_snapshot_required(self):
        self.assertEqual(relation(P,U),"cross")
        self.assertEqual(relation(P,("P",(1,2,3))),"same_xy")
        self.assertEqual(relation(U,("U",Q[1],U[2])),"same_tag")
        self.assertEqual(relation(U,U),"exact")

    def test_adjacency_after_hiding_issue(self):
        for state in (0,2):
            rows = history((6,105,2,None),(6,103,2,state))
            self.assertTrue(adjacent(rows,2,[3]))
            rows[4] = (6,*rows[4][1:])
            self.assertFalse(adjacent(rows,2,[3]))
        self.assertFalse(adjacent(history((6,105,2,None),(6,103,1,0)),2,[3]))
        self.assertFalse(adjacent(history((6,105,2,None),(7,103,2,0)),2,[3]))
        self.assertFalse(adjacent(history((6,28,None,None),(6,105,2,None),(6,103,2,0)),2,[4]))


if __name__=="__main__":
    unittest.main()
