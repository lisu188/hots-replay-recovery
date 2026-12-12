import unittest

from implicit_command_path_98858 import predicate, step, enumerate_shapes


class ImplicitPath(unittest.TestCase):
    def test_scoped_predicate(self):
        for mask in (0x10,0x20,0x6f):
            self.assertIs(predicate(0x80108,False,mask),True)
        self.assertIs(predicate(0x80108,False,0),False)
        self.assertIs(predicate(0xc0108,False,0),True)
        self.assertIsNone(predicate(0x80108,True,16))
        self.assertIsNone(predicate(0x80100,False,16))

    def test_inactive_shadow_usually_issues(self):
        for wrapper in (0,1,5):
            self.assertEqual(step(wrapper,False,16,0,False),(27,))
            self.assertEqual(step(wrapper,False,32,32,True),(27,))

    def test_inactive_shadow_with_bypass(self):
        self.assertEqual(step(4,False,16,32,False),(104,103))
        self.assertEqual(step(4,False,32,0,False),(105,103))
        self.assertEqual(step(4,False,16,16,True),(103,))

    def test_active_shadow_after_update(self):
        for wrapper in (0,1,4,5):
            self.assertEqual(step(wrapper,True,16,0,False),(104,))
            self.assertEqual(step(wrapper,True,32,16,False),(105,))
            self.assertEqual(step(wrapper,True,16,16,True),())
        with self.assertRaises(ValueError):
            step(4,True,32,16,True)

    def test_pairs_have_one_route(self):
        results = enumerate_shapes()
        self.assertEqual(sum(sum(v.values()) for v in results.values()),64)
        self.assertEqual([k for k,v in results.items() if v["104+103"] or v["105+103"]],["4/0"])
