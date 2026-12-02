import unittest

from followup_unit_commands_98785 import eligible


def command(tick, tag):
    return {"_eventid": 27, "_gameloop": tick, "m_sequence": 41, "m_data": {"TargetUnit": {"m_tag": tag}}}


def update(tick, tag, sequence):
    return {"_eventid": 105, "_gameloop": tick, "m_sequence": sequence, "m_target": {"m_tag": tag}}


class CausalBoundaries(unittest.TestCase):
    def test_change_in_next_loop_hides_its_own_number(self):
        source = (10, command(40, 7), 38, b"")
        for value in (None, 41, 38):
            candidate = (14, update(41, 9, value), 40, b"")
            self.assertEqual(
                list(eligible(source, [candidate], None, 1)), [("next_loop_new_instance", candidate)]
            )

    def test_two_issuers_or_two_updates_are_ambiguous(self):
        source = (10, command(40, 7), 38, b"")
        candidate = (14, update(41, 9, None), 40, b"")
        again = (15, update(41, 11, None), 41, b"")
        self.assertEqual(list(eligible(source, [candidate], None, 2)), [])
        self.assertEqual(list(eligible(source, [candidate, again], None, 1)), [])
        self.assertEqual(list(eligible(source, [candidate], command(41, 17), 1)), [])

    def test_unchanged_target_or_delayed_change_is_withheld(self):
        source = (10, command(40, 7), 38, b"")
        self.assertEqual(list(eligible(source, [(26, update(41, 7, None), 40, b"")], None, 1)), [])
        self.assertEqual(list(eligible(source, [(26, update(43, 9, None), 41, b"")], None, 1)), [])


if __name__ == "__main__":
    unittest.main()
