import unittest

from footman_domain_98785 import fixed_bits, witness
from wave_birth_shapes_98785 import shape, vint


class FirstFootmanDomains(unittest.TestCase):
    def test_exact_common_bits(self):
        fixed, mask = fixed_bits([bytes([0xA0]), bytes([0xA8]), bytes([0xAB])])
        self.assertEqual((fixed, mask), (b"\xa0", b"\xf4"))
        with self.assertRaises(ValueError):
            fixed_bits([vint(1), vint(64)])

    def test_later_generation_one_slots_can_remain_occupied_in_alternate_histories(self):
        self.assertEqual(witness({1, 3}, 3, 5, 2), (3, 2))
        self.assertEqual(witness({1, 3}, 5, 5, 1), (5, 1))
        self.assertEqual(witness({1, 3}, 1, 5, 3), (1, 3))

    def test_preserving_occupants_can_fix_the_field_separator_without_fixing_the_slot(self):
        frame = shape(1, b"FootmanMinion", 12, 12, 191, 100)
        alternatives = [frame.fill(slot, gen) for slot, gen in [(88, 2), (156, 2), (182, 1), (183, 1)]]
        _, mask = fixed_bits(alternatives)
        begin = len(frame.prefix)
        self.assertNotEqual(mask[begin], 255)
        self.assertEqual(mask[begin + 2 : begin + 4], b"\xff\xff")
        self.assertEqual({value[begin + 2 : begin + 4] for value in alternatives}, {b"\x02\x09"})


if __name__ == "__main__":
    unittest.main()
