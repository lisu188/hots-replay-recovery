"""Synthetic tests for a sparse input projection, with no private files."""
from copy import deepcopy
import unittest

from audit_symbiote_bank_98858 import reduce_bank
from match_selections import remove_items
from role_inputs_98858 import translate_pick, widen
from sparse_extension_98858 import interleave


def event(kind, t, u=8):
    return dict(_eventid=kind, _gameloop=t, _userid=dict(m_userId=u))


def fixture():
    source = [event(k, t) for k, t in [(27, 0), (104, 3), (103, 3), (104, 4), (104, 7), (103, 7),
                                      (103, 8), (28, 10), (103, 12)]]
    old = dict(source=source, rows=[event(27, 0), event(27, 7), event(103, 8)],
               mapping=[0, None, None, None, 1, 1, 2, None, None],
               labels=["parent", "selection", "selection", "command_withheld", "order", "merged", "follower",
                       "not_a_command", "no_target_object"],
               names=["parent", "selection", "command_withheld", "order", "merged", "follower", "not_a_command",
                      "no_target_object", "unit_target"])
    records = {1: event(27, 3), 3: event(104, 4), 7: event(28, 10)}
    updates = {1: "order", 2: "merged", 3: "follower", 7: "parent"}
    return old, records, updates, {2: 1}


class Sparse(unittest.TestCase):
    def test_interleave_two_merges_and_reverse(self):
        old, records, updates, paired = fixture()
        frozen = deepcopy(old)
        rows, mapping, retained, labels = interleave(old, records, updates, paired)
        self.assertEqual(mapping, [0, 1, 1, 2, 3, 3, 4, 5, None])
        self.assertEqual([rows[i] for i in retained], old["rows"])
        self.assertEqual(labels[-1], "no_target_object")
        self.assertEqual(frozen, old)

    def test_prior_row_and_objectless_release_are_immutable(self):
        old, records, updates, paired = fixture()
        for i in (0, 4, 5, 6, 8):
            with self.subTest(i=i), self.assertRaises(ValueError):
                interleave(old, {**records, i: old["source"][i]}, {**updates, i: "parent"}, paired)

    def test_no_orphans_or_duplicate_destinations(self):
        old, records, updates, paired = fixture()
        for other in ({2: 3}, {2: 1, 3: 1}, {}, {2: 0}):
            with self.subTest(pair=other), self.assertRaises(ValueError):
                interleave(old, records, updates, other)
        with self.assertRaises(ValueError):
            interleave(old, records, {**updates, 1: "unit_target"}, paired)

    def test_preserve_sender_and_time_of_both_inputs(self):
        for i in (1, 2):
            for row in (event(104, 8), event(104, 3, 4)):
                old, records, updates, paired = fixture()
                old["source"][i] = row
                with self.assertRaises(ValueError):
                    interleave(old, records, updates, paired)

    def test_unmapped_explanation_can_change_without_creating_values(self):
        old, _, _, _ = fixture()
        rows, mapping, retained, labels = interleave(old, {}, {1: "unit_target", 2: "unit_target"}, {})
        self.assertEqual((rows, mapping, retained), (old["rows"], old["mapping"], [0, 1, 2]))
        self.assertEqual(labels[1:3], ["unit_target"]*2)


class Bank(unittest.TestCase):
    def test_indices_refer_to_saved_tags_in_both_widths(self):
        main = (178 << 18) | 1
        for slot, mask in [(76, (1, 1)), (183, (2, 2))]:
            sym = (slot << 18) | 109
            before = {main, sym}
            d = dict(m_removeMask={"Mask": mask}, m_addUnitTags=[], m_addSubgroups=[])
            self.assertEqual(reduce_bank(before, d), {main})
            self.assertEqual(remove_items(sorted(before), d["m_removeMask"]), [main])
            self.assertEqual(reduce_bank(set(map(widen, before)), d), {widen(main)})

    def test_omit_mixed_episode_only_when_it_closes(self):
        before = {178}
        both = reduce_bank(before, dict(m_removeMask={"None": None}, m_addUnitTags=[210, 77]))
        self.assertEqual(reduce_bank(both, dict(m_removeMask={"Mask": (3, 5)}, m_addUnitTags=[])), before)
        self.assertNotEqual(reduce_bank(both, dict(m_removeMask={"Mask": (3, 6)}, m_addUnitTags=[])), before)
        with self.assertRaises(ValueError):
            translate_pick(dict(m_delta=dict(m_addUnitTags=[(77 << 18) | 1, (210 << 18) | 3],
                                             m_addSubgroups=[dict(m_unitLink=36), dict(m_unitLink=302)])))

    def test_bad_mask_and_duplicate_tags(self):
        for mask, adds in [((3, 4), []), ((2, 1), []), ((1, 1), [178]), ((1, 1), [99, 99])]:
            with self.subTest(mask=mask, adds=adds), self.assertRaises(ValueError):
                reduce_bank({77, 178}, dict(m_removeMask={"Mask": mask}, m_addUnitTags=adds))


if __name__ == "__main__":
    unittest.main()
