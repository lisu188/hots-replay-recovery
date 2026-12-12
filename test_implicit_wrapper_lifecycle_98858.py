import unittest

from implicit_command_path_98858 import step
from implicit_wrapper_lifecycle_98858 import ORDINARY, closure, compatible, finish, replace, reuse_gate


class WrapperTest(unittest.TestCase):
    def test_gate_requires_both(self):
        for d4 in (0, 1, 255):
            for target in (0, 1, 0x10, 0x20, 0x40):
                self.assertEqual(reuse_gate(d4, target), d4 != 0 and target in (16, 32))

    def test_class_change_rejected(self):
        for bit in (3, 19):
            changed = ORDINARY ^ (1 << bit)
            self.assertFalse(compatible(ORDINARY, changed))
            with self.assertRaises(ValueError):
                replace(0, ORDINARY, changed, 16)

    def test_reuse_writes_only_selected_bits(self):
        for w in range(256):
            for t in (16, 32):
                for i in range(8):
                    bits = (2 if i & 1 else 0) | (0x8000 if i & 2 else 0) | (0x800000 if i & 4 else 0)
                    updated, flags = replace(w, ORDINARY | (0x808002 ^ bits) | 0x600, ORDINARY | bits, t)
                    self.assertEqual(updated, w | (8 if t == 16 else 0))
                    self.assertEqual(flags, ORDINARY | bits)
        with self.assertRaises(ValueError):
            replace(0, ORDINARY, ORDINARY, 0)

    def test_finish_controls(self):
        self.assertEqual(finish(0, 0, True), 6)
        self.assertEqual(finish(0, 0, False), 2)
        self.assertEqual(finish(1, 0, True), 1)
        for flags in (8, 0x80000, ORDINARY):
            self.assertEqual(finish(0, flags, True), 2)
            self.assertEqual(finish(4, flags, True), 6)

    def test_scope_and_counterexamples(self):
        states, shapes = closure()
        self.assertEqual(states, [i for i in range(32) if not i & 4])
        self.assertEqual(shapes, [(), (27,), (104,), (105,)])
        for mask, event in ((16, 104), (32, 105)):
            self.assertEqual(step(4, False, mask, 0, False), (event, 103))
            self.assertEqual(step(5, False, mask, 0, False), (27,))


if __name__ == "__main__":
    unittest.main()
