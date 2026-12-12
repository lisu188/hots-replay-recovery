import unittest

from sparse_closure_census_98858 import intervals


class SparseWindows(unittest.TestCase):
    def test_incomplete_view(self):
        a,b = (5,27,7,True),(30,27,12,True)
        visible = (16,103,10,False)
        omitted = (8,103,7,False)
        self.assertEqual(list(intervals([a,visible,b])),[(5,16,30)])
        self.assertFalse(list(intervals([a,omitted,visible,b])))
        self.assertFalse(list(intervals([a,omitted,b])))

    def test_boundaries(self):
        a,b = (5,27,7,True),(30,27,12,True)
        c = (16,103,10,False)
        for k in (25,101,102):
            self.assertFalse(list(intervals([a,c,(18,k,None,False),b])))
        for k in (27,28,29,104,105):
            self.assertEqual(list(intervals([a,c,(18,k,9,False),b])),[(5,16,30)])


if __name__=="__main__":
    unittest.main()
