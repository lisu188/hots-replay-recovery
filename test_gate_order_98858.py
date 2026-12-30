"""Synthetic tests for the two different omissions in TEN's repeated orders."""
import unittest
from copy import deepcopy

from audit_gate_order_98858 import validate
from gate_order_controls_98858 import scan


def row(k, n, t, **fields):
    return dict(_eventid=k, _userid={"m_userId": 3}, _gameloop=t, m_sequence=n, **fields)


def target():
    return dict(m_targetUnitFlags=175, m_timer=0, m_tag=0, m_snapshotUnitLink=499, m_snapshotControlPlayerId=12,
                m_snapshotUpkeepPlayerId=12, m_snapshotPoint=dict(x=1, y=2, z=3))


def fixture():
    return [row(27, 1, 86, m_abil=None, m_cmdFlags=1048840, m_data={"TargetPoint": dict(x=1, y=2, z=4)}),
            row(105, 27, 795, m_target=target()), row(103, 27, 795, m_state=2),
            row(103, None, 797, m_state=0), row(103, 28, 798, m_state=2)]


def current(t, n):
    return row(27, n, t, m_abil=None, m_cmdFlags=524552, m_vector=None,
               m_data={"TargetUnit": dict(target(), m_snapshotUnitLink=264)})


class GateTest(unittest.TestCase):
    def test_only_consecutive_fresh_press_after_close(self):
        old = fixture()
        visited = set()
        counts, _ = scan(enumerate(old), True, lambda pair: visited.add(pair[0]))
        self.assertEqual(visited, set(range(5)))
        self.assertEqual(counts["repeat_hidden"], 1)
        for group in (old[:3]+old[4:], old[:4]+[dict(old[4], m_sequence=30)],
                      old[:4]+[dict(old[4], m_state=1)], old[:4]+[row(28, None, 797), old[4]],
                      old[:4]+[row(105, 28, 798, m_target=target()), old[4]]):
            counts, _ = scan(enumerate(group), True, lambda pair: None)
            self.assertEqual(counts["repeat_hidden"], 0)

    def test_modern_repeats_match_every_field(self):
        first, release, last = current(795, 27), row(103, 27, 797, m_state=0), current(798, 28)
        def seen(after):
            counts, _ = scan(enumerate([first, release, after]), False, lambda pair: None)
            return counts["previous_is_264"]
        self.assertEqual(seen(last), 1)
        for name in target():
            bad = deepcopy(last)
            q = bad["m_data"]["TargetUnit"]
            if name == "m_snapshotPoint":
                q[name]["z"] += 1
            else:
                q[name] += 1
            self.assertEqual(seen(bad), 0)

    def test_without_a_number_is_another_case(self):
        group = fixture()
        group[-1]["m_sequence"] = None
        group.extend((row(104, None, 799, m_target=dict(x=5, y=1, z=0)), row(103, None, 800, m_state=0),
                      current(808, 28)))
        seen, seq = scan(enumerate(group), True, lambda pair: None)
        self.assertFalse(seen["repeat_hidden"])
        self.assertEqual(seq["no_free_number"], 1)
        self.assertEqual(seq["with_updates_and_release"], 1)

    def test_readback_conserves_hidden_state(self):
        source = [row(0, None, 0)]*3654
        for i, event in zip((426, 3634, 3635, 3649, 3653), fixture()):
            source[i] = event
        mapping = {3634: 0, 3635: 0, 3653: 1}
        new = [current(795, 27), current(798, 28)]
        validate(source, new, mapping)
        for key in ("m_snapshotUnitLink", "m_tag", "m_timer", "m_targetUnitFlags", "m_snapshotControlPlayerId",
                    "m_snapshotUpkeepPlayerId"):
            other = deepcopy(new)
            other[1]["m_data"]["TargetUnit"][key] += 1
            with self.assertRaises(ValueError):
                validate(source, other, mapping)


if __name__ == "__main__":
    unittest.main()
