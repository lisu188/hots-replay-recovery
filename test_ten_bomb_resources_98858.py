from unittest import TestCase

from ten_bomb_resources_98858 import HANDLE, INITIAL, replace_handle


class Handles(TestCase):
    def test_only_the_last_reference_changes(self):
        stack = [INITIAL[:8]+bytes([k])*32 for k in range(1, 5)]+[INITIAL]
        revised = replace_handle(stack)
        self.assertEqual(stack[-1], INITIAL)
        self.assertEqual(revised, stack[:4]+[HANDLE])
        self.assertEqual(HANDLE[:8], INITIAL[:8])
        self.assertNotEqual(HANDLE, INITIAL)
        for other in (stack[1:], [INITIAL]+stack[1:], stack[::-1], [HANDLE]+stack[1:],
                      [b"junk"+stack[0][4:]]+stack[1:], [stack[0][:-1]]+stack[1:]):
            with self.assertRaises(ValueError):
                replace_handle(other)
