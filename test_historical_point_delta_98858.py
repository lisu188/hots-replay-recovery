"""Synthetic edge cases for historical XY comparison. No game files required."""
import unittest

from historical_point_delta_98858 import distance2, score


def issue(x=0, flags=0x100108, link=None):
    return dict(_eventid=27, m_cmdFlags=flags, m_abil=None if link is None else dict(m_abilLink=link),
                m_data={"TargetPoint": dict(x=x, y=0, z=0)})


def point(x, y=0, key=None):
    return dict(_eventid=104, _gameloop=18, m_sequence=key, m_target=dict(x=x, y=y, z=7))


def manager(state, key=None, tick=18):
    return dict(_eventid=103, _gameloop=tick, m_state=state, m_sequence=key)


class TestPointDelta(unittest.TestCase):
    def measure(self, *history):
        stats = {}
        score(history, stats, 0x100108)
        return stats

    def test_radius(self):
        for x, y, expected in ((0, 0, "equal"), (255, 0, "below"), (256, 0, "boundary"), (256, 1, "above")):
            s = self.measure(issue(), point(x, y))
            self.assertEqual(s["unkeyed"][expected], 1)
        self.assertEqual(distance2(dict(x=0xffffffff, y=1), dict(x=0, y=1)), 1)

    def test_nearest_point(self):
        s = self.measure(issue(), point(1000), point(1001))
        self.assertEqual(s["unkeyed"]["nearest_above"], 1000000)
        self.assertEqual(s["unkeyed_after_point"]["below"], 1)

    def test_switch_ends_comparison(self):
        for kind in (105, 25, 28, 29, 101, 102):
            self.assertFalse(self.measure(issue(), dict(_eventid=kind), point(1)))

    def test_start_pair_must_match(self):
        prefix = (issue(), manager(0), point(600, key=7))
        for end in (manager(2, 8), manager(0, 7), manager(2, 7, 19)):
            self.assertFalse(self.measure(*prefix, end))
        s = self.measure(*prefix, manager(2, 7))
        self.assertEqual(s["keyed_after_close_ordinary_prior"]["above"], 1)

    def test_explicit_descriptor_is_separate(self):
        s = self.measure(issue(flags=0x300100, link=172), point(0))
        self.assertNotIn("unkeyed_ordinary_prior", s)
        self.assertEqual(s["unkeyed_exception_prior_0x300100_172"]["equal"], 1)


if __name__ == "__main__":
    unittest.main()
