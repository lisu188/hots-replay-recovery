"""Check valid-handle boundaries separately from stricter lossless repeat treatment."""
import unittest

from paired_unit_starts_98858 import suffix
from unit_target_equality_98858 import same_tag


def tag(value=1,flags=111):
    return dict(m_tag=value,m_targetUnitFlags=flags)


def history():
    return [(0,dict(_eventid=103,m_state=0,m_sequence=None,_gameloop=1)),
            (2,dict(_eventid=105,m_sequence=7,m_target=tag(),_gameloop=3)),
            (3,dict(_eventid=103,m_sequence=7,m_state=2,_gameloop=3)),
            (6,dict(_eventid=105,m_sequence=None,m_target=tag(),_gameloop=4)),
            (7,dict(_eventid=103,m_state=0,m_sequence=None,_gameloop=5)),
            (9,dict(_eventid=27,m_sequence=8,_gameloop=6))]


class UnitTests(unittest.TestCase):
    def test_handles(self):
        for v in (1,0xfffffffe):
            self.assertIs(same_tag(tag(v),tag(v)),True)
            self.assertIs(same_tag(tag(v),tag(2)),False)
        for v in (0,0xffffffff):
            self.assertIsNone(same_tag(tag(v),tag(v)))
        for flags in (111 | 16,111 & ~32,111 & ~64):
            self.assertIsNone(same_tag(tag(),tag(flags=flags)))

    def test_same_tag_with_changed_snapshot_is_not_a_repeat(self):
        items = history()
        items[3][1]["m_target"]["m_timer"] = 1
        self.assertIs(same_tag(items[1][1]["m_target"],items[3][1]["m_target"]),True)
        self.assertIsNone(suffix(items,1,{},{}))

    def test_accept_exact_or_empty(self):
        items = history()
        self.assertEqual(suffix(items,1,{},{}),([items[3]],7,items[4][1],9))
        del items[3]
        self.assertEqual(suffix(items,1,{},{}),([],7,items[3][1],9))

    def test_gaps_and_keys(self):
        for n,k,v in ((0,"_gameloop",2),(3,"m_sequence",7),(3,"_eventid",104),(4,"m_state",2),
                      (4,"m_sequence",7),(5,"_gameloop",5),(5,"m_sequence",9)):
            with self.subTest(n=n,key=k):
                items = history()
                items[n][1][k] = v
                self.assertIsNone(suffix(items,1,{},{}))

    def test_unlinked_next_order(self):
        items = history()
        items[5][1]["_eventid"] = 105
        self.assertIsNone(suffix(items,1,{},{}))
        self.assertIsNotNone(suffix(items,1,{9:True},{}))
        items[5][1]["_eventid"] = 104
        self.assertIsNotNone(suffix(items,1,{},{9}))
