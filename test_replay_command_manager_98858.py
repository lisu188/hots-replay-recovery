import unittest

from replay_command_manager_98858 import issue, manager, state_write, validate


class ReplayManagerTests(unittest.TestCase):
    def test_change_only(self):
        self.assertEqual(state_write(False,False,False,True,True),(False,False,0))
        self.assertEqual(state_write(True,False,True,True,True),(True,False,0))
        self.assertEqual(state_write(True,False,False,True,True),(False,True,0))

    def test_activate_dispatch_or_fail(self):
        self.assertEqual(state_write(False,False,True,True,True),(True,False,1))
        self.assertEqual(state_write(False,False,True,False,True),(True,True,0))
        self.assertEqual(state_write(False,False,True,True,False),(False,True,1))

    def test_manager_transitions(self):
        self.assertEqual([manager(True,s) for s in range(4)],
                         [(None,0),(None,0),(True,0),(True,0)])
        self.assertEqual([manager(False,s) for s in range(4)],
                         [(False,0),(None,1),(True,1),(False,0)])
        self.assertEqual(manager(False,2,True,False),(None,1))
        self.assertEqual(manager(False,2,False,True),(None,0))
        with self.assertRaises(ValueError):
            manager(True,4)

    def test_retirement_survives_reactivation(self):
        self.assertEqual(issue(False,True),(True,1))
        self.assertEqual(issue(True,False),(True,0))
        self.assertEqual(issue(True,True),(None,1))
        with self.assertRaises(ValueError):
            issue(False,False)

    def test_missing_bytes(self):
        with self.assertRaises(ValueError):
            validate(b"")
