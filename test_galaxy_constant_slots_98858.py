import unittest

from galaxy_constant_slots_98858 import apply_strings, projected_state
from sound_object_registry import ObjectRegistry


class StringRegistryTests(unittest.TestCase):
    def test_equal_values_use_distinct_wrappers(self):
        reg=ObjectRegistry()
        result=apply_strings(reg,[(b"first",b"same"),(b"next",b"same")])
        self.assertEqual(list(result.values()),[0x10002,0x10003])
        self.assertEqual(reg.live,{2:17,3:17})

    def test_preserve_free_list_and_generation(self):
        reg=ObjectRegistry()
        for kind in (11,16,19):
            reg.allocate(kind)
        reg.retire_slot(2)
        reg.retire_slot(3)
        result=apply_strings(reg,[(b"A",b"cat"),(b"B",b"dog")])
        self.assertEqual(result,{b"A":0x20003,b"B":0x20002})
        self.assertEqual(reg.allocate(15),0x10005)
        self.assertEqual(reg.live[4],19)

    def test_reserved_and_truncated_values(self):
        for v in (b"",b"\x00",b"abc\0rest"):
            with self.assertRaisesRegex(ValueError,"Bad or duplicate"):
                apply_strings(ObjectRegistry(),[(b"a",v)])

    def test_duplicate_symbol(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            apply_strings(ObjectRegistry(),[(b"a",b"x"),(b"a",b"y")])

    def test_ordinary_exhaustion(self):
        reg=ObjectRegistry()
        reg.generations=[0]*65536
        with self.assertRaisesRegex(ValueError,"exhausted"):
            apply_strings(reg,[(b"a",b"x")])

    def test_no_soundlink_or_trigger_in_minimum(self):
        got=projected_state([(b"a",b"x")],[("timer","timer"),("s","soundlink")])
        self.assertEqual(got["conditional_live"],2)
        self.assertEqual(got["first_possible_virgin_slot"],4)
        self.assertEqual(got["minimum_allocations_through_wrapped_generation_one_sound"],65538)

    def test_live_slot_one_after_wrap(self):
        reg=ObjectRegistry()
        reg.allocate(17)
        reg.allocate(19)
        for _ in range(65535):
            reg.retire_slot(2)
            reg.allocate(16)
        self.assertEqual(reg.generations[2],0)
        reg.retire_slot(2)
        self.assertEqual(reg.allocate(15),0x10002)


if __name__=="__main__":
    unittest.main()
