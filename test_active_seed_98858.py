import unittest

from active_order_98348 import advance, initialize
from active_seed_98858 import normal_state, profile, schema_check


def sample():
    return dict(m_gameDescription=dict(m_randomValue=77, m_maxPlayers=10, m_slotDescriptions=[
        dict(m_allowedRaces=(3, 4 if i < 10 else 0)) for i in range(16)]),
        m_lobbyState=dict(m_randomSeed=77, m_slots=[
            dict(m_observe=int(i >= 10), m_control=2 if i < 10 else 0,
                 m_colorPref=dict(m_color=0), m_racePref=dict(m_race=None)) for i in range(16)]))


class DrawInputs(unittest.TestCase):
    def test_native_layout_and_lobby(self):
        schema_check()
        seed, rows = profile(sample())
        self.assertEqual(seed, 77)
        self.assertEqual(rows, ((2, None),) * 10 + ((0, None),) * 6)

    def test_draw_even_for_one_race_and_an_observer(self):
        roster = sample()
        roster["m_lobbyState"]["m_slots"][14]["m_control"] = 2
        data = bytes(range(248))
        controls, bank = normal_state(*profile(roster), data)
        self.assertEqual(controls, (*range(10), 14))
        expected = initialize(77)
        words = [int.from_bytes(data[i:i + 4], "little") for i in range(0, 244, 4)]
        for _ in range(12):
            expected = advance(expected, words)
        self.assertEqual(bank, initialize(expected[0]))
        self.assertNotEqual(bank, expected)
        self.assertNotEqual(bank, normal_state(*profile(sample()), data)[1])

    def test_option_and_control_gates(self):
        data = bytes(range(248))
        entries = [(0, None), (1, None), (2, 0), (2, None), (3, None), (3, 1)]
        selected, _ = normal_state(7, entries, data)
        self.assertEqual(selected, (3, 4))

    def test_unqualified_controls(self):
        for key, value in (("m_observe", 1), ("m_control", 1), ("m_colorPref", dict(m_color=None)),
                           ("m_racePref", dict(m_race=1)), ("m_tandemLeaderUserId", 1)):
            data = sample()
            data["m_lobbyState"]["m_slots"][0][key] = value
            with self.assertRaises(ValueError):
                profile(data)
        for key, value in (("m_randomValue", 78), ("m_slotDescriptions", []), ("m_maxPlayers", 9)):
            data = sample()
            data["m_gameDescription"][key] = value
            with self.assertRaises(ValueError):
                profile(data)


if __name__ == "__main__":
    unittest.main()
