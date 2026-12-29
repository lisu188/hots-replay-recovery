"""Synthetic orders without a recorded target. No recording or private file is needed."""
from copy import deepcopy
import unittest

import audit_stored_targets_98858 as audit
import stored_target_evidence_98858 as evidence
import stored_targets_98858 as stage
from audit_offline_checkpoint_98858 import independently_index
from test_fire_records_98858 import MOVE, NEW_MOVE, current, event, order, point, select, state, unit, update
from test_recorder_form_98858 import translated

FORMS = {"0x80108/None/None/TargetPoint": {"recordings": 80}}


def recording():
    """One player: a move, a repeat without a target, a repeat with one, and repeats after a unit target."""
    return [
        select(0, 5 << 18 | 1),                       # 0
        order(10, 1, {"TargetPoint": point(4096)}),    # 1
        update(11, point(5000)),                       # 2 moves the target of 1
        state(12, 0),                                  # 3
        state(20, 2, 2),                               # 4 repeats the order without a target
        update(21, point(9500)),                       # 5 moves the target of 2
        state(22, 0),                                  # 6
        update(30, point(12000), 3),                   # 7 the target of 3
        state(30, 2, 3),                               # 8
        state(40, 2, 4),                               # 9 without a target, still open when the next one starts
        update(50, unit(7, 40), 5),                    # 10 the target of 5
        state(50, 2, 5),                               # 11
        state(60, 2, 6),                               # 12 without a target, after a unit
        state(61, 0),                                  # 13
        event(101, 70, m_leaveReason=0),               # 14
    ]


def projection(source=None):
    """An earlier projection that leaves out every repeat without a target and every unit target."""
    source = source or recording()
    omitted, held = {4: "target_omitted", 9: "target_omitted", 12: "target_omitted", 10: "unit_target", 11: "unit_target"}, {}
    omitted.update({i: "command_withheld" for i in (5, 6, 13)})
    rows, mapping, labels = [], [], []
    for i, e in enumerate(source):
        kind, label = e["_eventid"], omitted.get(i)
        if label is None:
            label, row = "parent", e
            if kind == 27:
                row = current(e, flags=NEW_MOVE)
            elif kind == 28:
                row = select(e["_gameloop"], 5 << 22 | 1)
            elif kind == 104 and e["m_sequence"]:
                label, row = "order", dict(current(source[1], flags=NEW_MOVE), _gameloop=e["_gameloop"],
                                           m_sequence=e["m_sequence"], m_data={"TargetPoint": e["m_target"]})
            elif kind == 103 and e["m_state"]:
                label, row = "merged", None
            elif kind in (103, 104):
                label, row = "follower", dict(e, m_sequence=1)
            if row is not None:
                rows.append(translated(deepcopy(row)))
            mapping.append(len(rows) - 1)
        else:
            mapping.append(None)
        labels.append(label)
    commands, _ = independently_index(source, mapping, labels)
    return dict(source=source, rows=rows, mapping=mapping, labels=labels, ledger=dict(commands=commands))


class Stage(unittest.TestCase):
    def test_the_last_recorded_target_stays_in_place(self):
        found = stage.stored_targets(recording())
        self.assertEqual({i: (kind, value["m_tag"] if kind == "TargetUnit" else value["x"]) for i, (kind, value) in found.items()},
                         {4: ("TargetPoint", 5000), 9: ("TargetPoint", 12000), 12: ("TargetUnit", 7 << 18 | 1)})

    def test_nothing_is_stored_after_leaving(self):
        rows = [order(1, 1, {"TargetPoint": point(1)}), event(101, 2, m_leaveReason=0), state(3, 2, 2)]
        self.assertEqual(stage.stored_targets(rows), {})

    def test_players_have_their_own_targets(self):
        rows = [order(1, 1, {"TargetPoint": point(1)}), order(1, 1, {"TargetPoint": point(2)}, user=2), state(2, 2, 2)]
        self.assertEqual(stage.stored_targets(rows), {2: ("TargetPoint", point(1))})

    def test_orders_updates_and_releases_are_added(self):
        records, updates, counts = stage.additions(projection(), FORMS)
        self.assertEqual({i: (r["_eventid"], r["m_sequence"]) for i, r in records.items()},
                         {4: (27, 2), 5: (104, 2), 6: (103, 2), 9: (27, 4)})
        self.assertEqual(records[4]["m_data"], {"TargetPoint": point(5000)})
        self.assertEqual((records[4]["m_cmdFlags"], records[4]["_gameloop"]), (NEW_MOVE, 20))
        self.assertEqual(updates, {4: "order", 5: "follower", 6: "follower", 9: "order"})
        self.assertEqual(counts, {"left open: the stored target is a unit": 1, "orders": 2, "point updates": 1, "releases": 1})

    def test_a_used_number_or_an_unknown_form_is_refused(self):
        source = recording()
        source[4]["m_sequence"] = 1
        with self.assertRaisesRegex(ValueError, "repeated ordinary order"):
            stage.additions(projection(source), FORMS)
        with self.assertRaisesRegex(ValueError, "current recording"):
            stage.additions(projection(), {})


class Audit(unittest.TestCase):
    def test_the_stage_passes(self):
        old = projection()
        records, _, counts = stage.additions(old, FORMS)
        self.assertEqual(audit.inspect(old, records), counts)

    def test_changed_missing_and_extra_rows_are_refused(self):
        old = projection()
        good = stage.additions(old, FORMS)[0]
        audit.inspect(old, good)
        other = {"the first target": (4, "m_data", {"TargetPoint": point(4096)}), "height": (4, "m_data", {"TargetPoint": point(5000, z=101)}),
                 "flags": (4, "m_cmdFlags", MOVE), "number": (5, "m_sequence", 1), "tick": (6, "_gameloop", 23),
                 "state": (6, "m_state", 2), "player": (9, "_userid", {"m_userId": 2})}
        for name, (i, field, value) in other.items():
            with self.subTest(name), self.assertRaises(ValueError):
                audit.inspect(old, {**good, i: dict(good[i], **{field: value})})
        for i in good:
            with self.subTest("missing", i=i), self.assertRaises(ValueError):
                audit.inspect(old, {j: row for j, row in good.items() if j != i})
        with self.assertRaises(ValueError):
            audit.inspect(old, {**good, 12: dict(good[9], _gameloop=60, m_sequence=6)})

    def test_another_selection_is_refused(self):
        old = projection()
        good = stage.additions(old, FORMS)[0]
        old["rows"][0]["m_delta"]["m_addUnitTags"] = [6 << 22 | 1]
        with self.assertRaisesRegex(ValueError, "same units"):
            audit.inspect(old, good)

    def test_selection_changes(self):
        bank = {3, 5, 9}
        for mask, kept in [({"None": None}, {3, 5, 9}), ({"Mask": (3, 0b101)}, {5}), ({"ZeroIndices": []}, set()), ({"ZeroIndices": [1]}, {5})]:
            self.assertEqual(audit.select(bank, {"m_removeMask": mask, "m_addUnitTags": [7]}), kept | {7})
        with self.assertRaises(ValueError):
            audit.select(bank, {"m_removeMask": {"OneIndices": [0]}, "m_addUnitTags": []})


class Evidence(unittest.TestCase):
    def test_old_gestures(self):
        kinds = [(gesture, target if not isinstance(target, dict) else target["x"]) for _, gesture, target in evidence.old_gestures(recording())]
        self.assertEqual(kinds, [("new", 4096), ("update", 5000), ("repeat", "omitted"), ("update", 9500), ("repeat", 12000),
                                 ("repeat", "omitted"), ("repeat", None), ("repeat", "omitted"), ("reset", None)])

    def test_new_gestures_and_silent_moves(self):
        clicks = [order(n, n, {"TargetPoint": point(x)}, NEW_MOVE) for n, x in enumerate((1000, 1200, 1400, 1010, 5000), 1)]
        clicks.insert(3, update(3, point(1500), 3))
        found = [(gesture, target if target == "omitted" else target["x"]) for _, gesture, target in
                 evidence.silently_moving(evidence.new_gestures(clicks))]
        self.assertEqual(found, [("new", 1000), ("repeat", "omitted"), ("repeat", "omitted"), ("update", 1500),
                                 ("repeat", 1010), ("repeat", 5000)])
        # The stored point is still 1000, so the update stays away from it and the point behind it is not compared.
        seen = evidence.later_points(evidence.silently_moving(evidence.new_gestures(clicks)))
        self.assertEqual({k: v for k, v in seen.items() if v}, {"omitted": 2, "update/points": 1})
        # A click close to the stored point can only be recorded if the game has moved away from it.
        back = [order(n, n, {"TargetPoint": point(x)}, NEW_MOVE) for n, x in enumerate((1000, 1250, 1500, 1010), 1)]
        seen = evidence.later_points(evidence.silently_moving(evidence.new_gestures(back)))
        self.assertEqual({k: v for k, v in seen.items() if v}, {"omitted": 2, "repeat/points": 1, "repeat/within_256": 1})

    def test_a_stop_counts_once(self):
        def seen_at(loop, x):
            hero = dict(unit(5, 60), m_snapshotPoint=point(x))
            return order(loop, loop, {"TargetUnit": hero}, user=2)
        tracker = [{"_eventid": 9, "m_playerId": 1, "m_userId": 1},
                   {"_eventid": 1, "m_unitTypeName": b"HeroNova", "m_unitTagIndex": 5, "m_unitTagRecycle": 1, "m_controlPlayerId": 1}]
        game = [order(10, 1, {"TargetPoint": point(5000)}), state(11, 0), seen_at(15, 4990), seen_at(19, 5000), seen_at(25, 5000),
                state(30, 2, 2), state(31, 0), seen_at(39, 5000), seen_at(45, 9000),
                order(50, 3, {"TargetPoint": point(7000)}), state(51, 0), seen_at(57, 7000)]  # may still be moving
        self.assertEqual(evidence.resting_places(game, tracker), {"recorded/exact": 1, "omitted/exact": 1})
        game[7] = seen_at(39, 5100)
        self.assertEqual(evidence.resting_places(game, tracker), {"recorded/exact": 1, "omitted/within_256": 1})


if __name__ == "__main__":
    unittest.main()
