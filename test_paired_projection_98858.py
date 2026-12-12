"""Exercise filters that distinguish conditional pair replacement from ordinary field edits."""
from collections import Counter
import unittest

from paired_point_starts_98858 import candidates, reconstruct, invert
from paired_followers_98858 import rule, windows


class Schema:
    game_event_types = {103:(0,"manager"), 104:(0,"update")}


def event(kind, tick, q, **fields):
    return dict(_eventid=kind, _event={27:"command", 104:"update", 103:"manager"}.get(kind, "marker"),
                _gameloop=tick, _userid={"m_userId":3}, m_sequence=q, **fields)


def fixture():
    issue = event(27, 8, 41, m_cmdFlags=0x100108, m_abil=None, m_otherUnit=None, m_unitGroup=None,
                  m_data={"TargetUnit":{"m_tag":83}})
    before = event(103, 10, None, m_state=0)
    update = event(104, 13, 42, m_target={"x":10261, "y":5325, "z":-3})
    state = event(103, 13, 42, m_state=2)
    order = dict(issue, m_cmdFlags=0x80108, m_vector=None)
    return list(enumerate((issue, before, update, state))), {0:order}


class TestPairs(unittest.TestCase):
    def test_invert(self):
        items, parent = fixture()
        i, x, j, y, (a, _) = next(candidates(items, parent, Counter()))
        out = reconstruct(parent[a], x, y)
        self.assertEqual((i,j,a), (2,3,0))
        self.assertEqual(out["m_data"], {"TargetPoint":x["m_target"]})
        self.assertEqual(invert(out, Schema), (x, y))
        self.assertNotEqual(out["m_sequence"], parent[a]["m_sequence"])

    def test_mismatch(self):
        for j, field, value in ((0,"m_abil",{"m_abilLink":172}), (0,"m_cmdFlags",0x110108),
                               (0,"m_sequence",40), (1,"m_sequence",41), (1,"_gameloop",13),
                               (3,"m_state",1), (3,"m_sequence",43), (3,"_gameloop",14)):
            items, parent = fixture()
            items[j][1][field] = value
            self.assertFalse(list(candidates(items, parent, Counter())))

    def test_interruption(self):
        for k in (25, 101, 102):
            items, parent = fixture()
            items.insert(1, (1, event(k, 9, None)))
            self.assertFalse(list(candidates(items, parent, Counter())))
        items, parent = fixture()
        items[3] = 4, items[3][1]
        self.assertFalse(list(candidates(items, parent, Counter())))
        items, parent = fixture()
        items.append((4, event(27, 16, 42)))
        self.assertFalse(list(candidates(items, parent, Counter())))

    def test_timing(self):
        self.assertEqual([rule(2,n) for n in range(5)], ["two_empty",None,None,None,"two_long"])
        self.assertEqual(rule(3,1), "three")
        self.assertIsNone(rule(1,5))

    def test_following_order(self):
        items, parent = fixture()
        orders = {2:reconstruct(parent[0], items[2][1], items[3][1])}
        items.extend([(4,event(103, 17, None, m_state=0)), (5,event(27, 18, 43))])
        self.assertEqual(len(list(windows(items, orders, Schema))), 1)
        for diff in ({"m_sequence":44}, {"_gameloop":17}, {"_eventid":104}):
            history = items[:-1] + [(5, dict(items[-1][1], **diff))]
            self.assertFalse(list(windows(history, orders, Schema)))


if __name__ == "__main__":
    unittest.main()
