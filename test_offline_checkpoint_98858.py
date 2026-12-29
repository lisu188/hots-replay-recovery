"""Only synthetic command records are used here."""
from copy import deepcopy
import json
from unittest import TestCase

from audit_offline_checkpoint_98858 import compare_trace, independently_index
from fire_provenance_98858 import compact, provenance


def fixture():
    def event(kind, **fields):
        return dict(_eventid=kind, _userid={"m_userId": 2}, _gameloop=42, **fields)
    pick = event(28, m_controlGroupId=10)
    issue = event(27, m_sequence=6, m_cmdFlags=1 << 20, m_abil=None, m_otherUnit=None, m_unitGroup=None)
    accepted = dict(issue, m_cmdFlags=1 << 19, m_vector=None)
    old = [pick, issue, event(104, m_sequence=7), event(103, m_sequence=7, m_state=2),
           event(105, m_sequence=None), event(103, m_sequence=None, m_state=0), event(46),
           dict(issue, m_sequence=8), event(104, m_sequence=None)]
    new = [pick, accepted, dict(accepted, m_sequence=7), dict(old[5], m_sequence=7)]
    names = ["parent", "order", "merged", "unit_target", "follower", "not_a_command", "command_withheld"]
    return dict(source=old, parent={0: pick, 1: accepted}, rows=new, mapping=[0, 1, 2, 2, None, 3, None, None, None],
                names=names, fate=[0, 0, 1, 2, 3, 4, 5, 6, 6])


def predict(case):
    return independently_index(case["source"], case["mapping"], [case["names"][i] for i in case["fate"]])


class Attribution(TestCase):
    def test_selects_form_while_preserving_the_current_issue_key(self):
        c = fixture()
        raw, proof = provenance(c)
        expected = predict(c)
        compare_trace(raw, *expected)
        self.assertEqual(expected[0][1], [3, 1, 1, 2, 0, 7, [4, 5], None])
        self.assertEqual(proof["unresolved_by_cause"], {"event_46": 1, "original_order": 2, "follower_target": 1})

    def test_refuse_mutated_ledger(self):
        c = fixture()
        good = json.loads(provenance(c)[0])
        predicted = predict(c)
        for column, value in enumerate([2, 0, None, 0, None, 8, [5, 4], "descriptor"]):
            trial = deepcopy(good)
            trial["commands"][1][column] = value
            with self.subTest(column=column), self.assertRaises(ValueError):
                compare_trace(compact(trial), *predicted)
        good["unresolved"].pop()
        with self.assertRaises(ValueError):
            compare_trace(compact(good), *predicted)

    def test_refuse_unrelated_frame_or_form(self):
        for key, value in (("m_sequence", 8), ("m_cmdFlags", 0), ("m_vector", 17)):
            c = fixture()
            c["rows"][2][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                provenance(c)
        c = fixture()
        c["mapping"][3] = 3
        with self.assertRaises(ValueError):
            provenance(c)
        with self.assertRaises(ValueError):
            predict(c)
        c = fixture()
        c["parent"].pop(0)
        with self.assertRaises(ValueError):
            provenance(c)
