"""Synthetic commands of one or two players. No recording or private file is needed."""
from collections import Counter
from copy import deepcopy
import unittest

import audit_fire_records_98858 as audit
import fire_record_evidence_98858 as evidence
import fire_records_98858 as fire
from encoders import encode_game_events
from opening_birth_wire import target_protocol

NAMES = {27: "NNet.Game.SCmdEvent", 28: "NNet.Game.SSelectionDeltaEvent", 101: "NNet.Game.SGameUserLeaveEvent",
         103: "NNet.Game.SCommandManagerStateEvent", 104: "NNet.Game.SCmdUpdateTargetPointEvent",
         105: "NNet.Game.SCmdUpdateTargetUnitEvent", 39: "NNet.Game.SUnitClickEvent"}
MOVE, NEW_MOVE, CAST = 0x100108, 0x80108, 0x100
WITNESS = {"0x80108/None/None/TargetPoint": 80, "0x80108/None/None/TargetUnit": 80, "0x100/9/0/TargetPoint": 3}


def event(kind, loop, user=1, **fields):
    return {"_event": NAMES[kind], "_eventid": kind, "_gameloop": loop, "_userid": {"m_userId": user}, **fields}


def point(x, y=8192, z=100):
    return {"x": x, "y": y, "z": z}


def unit(index, link, generation=1, split=18):
    return {"m_targetUnitFlags": 111, "m_timer": 0, "m_tag": index << split | generation, "m_snapshotUnitLink": link,
            "m_snapshotControlPlayerId": 2, "m_snapshotUpkeepPlayerId": 2, "m_snapshotPoint": point(40960)}


def order(loop, key, data, flags=MOVE, link=None, user=1):
    ability = None if link is None else {"m_abilLink": link, "m_abilCmdIndex": 0, "m_abilCmdData": None}
    return event(27, loop, user, m_cmdFlags=flags, m_abil=ability, m_data=data, m_sequence=key,
                 m_otherUnit=None, m_unitGroup=None)


def update(loop, target, key=None, user=1):
    return event(105 if "m_tag" in target else 104, loop, user, m_sequence=key, m_target=target)


def state(loop, value, key=None, user=1):
    return event(103, loop, user, m_state=value, m_sequence=key)


def select(loop, tag, mask=None, user=1):
    return event(28, loop, user, m_controlGroupId=10, m_delta={
        "m_subgroupIndex": 0, "m_removeMask": mask or {"None": None}, "m_addSubgroups": [], "m_addUnitTags": [tag]})


def recording():
    """Selection, a held move, a repeated move, a repeated move onto a unit, a cast and a repeated cast."""
    return [
        select(0, 5 << 18 | 1),                           # 0 parent
        order(10, 1, {"TargetPoint": point(4096)}),        # 1 parent
        update(11, point(5000)),                           # 2 follows key 1
        state(12, 0),                                      # 3 releases key 1
        update(20, point(9000), 2),                        # 4 becomes the order for key 2
        state(20, 2, 2),                                   # 5 merged
        update(21, point(9500)),                           # 6 follows key 2
        state(22, 0),                                      # 7 releases key 2
        update(30, unit(7, 40), 3),                        # 8 becomes the order for key 3
        state(30, 2, 3),                                   # 9 merged
        update(31, unit(7, 40)),                           # 10 follows key 3
        state(32, 0),                                      # 11 releases key 3
        order(40, 4, {"TargetPoint": point(7000)}, CAST, 5),  # 12 parent
        update(50, point(7100), 5),                        # 13 becomes the order for key 5
        state(50, 1, 5),                                   # 14 merged
        event(39, 55, m_unitTag=1),                        # 15 not a command
        event(101, 60, m_leaveReason=0),                   # 16 parent
    ]


def current(e, link=None, flags=None):
    row = dict(deepcopy(e), m_vector=None)
    if flags is not None:
        row["m_cmdFlags"] = flags
    if link is not None:
        row["m_abil"] = {"m_abilLink": link, "m_abilCmdIndex": 0, "m_abilCmdData": None}
    return row


def converted(source=None, drop=(), units=None, witness=WITNESS):
    source = source or recording()
    parent = {0: select(0, 5 << 22 | 1), 1: current(source[1], flags=NEW_MOVE), 12: current(source[12], 9), 16: source[16]}
    parent = {i: row for i, row in parent.items() if i not in drop}
    units = {8: unit(7, 60, split=22), 10: unit(7, 60, split=22)} if units is None else units
    return source, parent, units, fire.convert(source, parent, units, witness)


class CommandGrammar(unittest.TestCase):
    def test_one_current_command_per_user(self):
        found = fire.commands(recording())
        self.assertEqual([(c.issue, c.template, c.key, c.hold, c.target, c.followers, c.released) for c in found],
                         [(1, 1, 1, True, None, [2, 3], True), (5, 1, 2, True, 4, [6, 7], True),
                          (9, 1, 3, True, 8, [10, 11], True), (12, 12, 4, False, None, [], False),
                          (14, 12, 5, False, 13, [], False)])

    def test_users_are_independent(self):
        first, second = recording(), recording()
        for e in second:
            e["_userid"] = {"m_userId": 2}
        mixed = [e for pair in zip(first, second) for e in pair]
        found = fire.commands(mixed)
        self.assertEqual(Counter(c.user for c in found), {1: 5, 2: 5})
        self.assertTrue(all(mixed[n]["_userid"]["m_userId"] == c.user for c in found for n in c.followers))

    def test_refusals(self):
        move = order(1, 1, {"TargetPoint": point(1)})
        cast = order(1, 1, {"TargetPoint": point(1)}, CAST, 5)
        cases = {
            "fire record before any order": [state(1, 2, 1)],
            "state contradicts the last order": [move, state(2, 1, 2)],
            "other key on the target": [move, update(2, point(2), 3), state(2, 2, 2)],
            "other tick on the target": [move, update(2, point(2), 2), state(3, 2, 2)],
            "two pending targets": [move, update(2, point(2), 2), update(2, point(3), 2)],
            "order after a pending target": [move, update(2, point(2), 2), order(2, 3, {"None": None})],
            "pending target at the end": [move, update(2, point(2), 2)],
            "release after a fire-once order": [cast, state(2, 0)],
            "update after the release": [move, state(2, 0), update(3, point(2))],
            "second release": [move, state(2, 0), state(3, 0)],
            "release with a key": [move, state(2, 0, 1)],
            "update without a command": [update(2, point(2))],
            "update after leaving": [move, event(101, 2, m_leaveReason=0), update(3, point(2))],
            "unnumbered target before an unnumbered fire record": [move, update(2, point(2)), state(2, 2)],
        }
        for name, rows in cases.items():
            with self.subTest(name), self.assertRaises(ValueError):
                fire.commands(rows)


class Conversion(unittest.TestCase):
    def test_every_record_reaches_its_command(self):
        source, parent, units, (added, fate, home, used) = converted()
        self.assertEqual([fate[i] for i in range(17)], [
            "parent", "parent", "follower", "follower", "order", "merged", "follower", "follower", "order", "merged",
            "follower", "follower", "parent", "order", "merged", "not_a_command", "parent"])
        self.assertEqual([home.get(i) for i in (4, 5, 8, 9, 13, 14, 15)], [4, 4, 8, 8, 13, 13, None])
        self.assertEqual(added[4], dict(current(source[1], flags=NEW_MOVE), _gameloop=20, m_sequence=2,
                                        m_data={"TargetPoint": point(9000)}))
        self.assertEqual(added[8]["m_data"], {"TargetUnit": units[8]})
        self.assertEqual((added[13]["m_abil"]["m_abilLink"], added[13]["m_cmdFlags"], added[13]["m_sequence"]), (9, CAST, 5))
        self.assertEqual([added[i]["m_sequence"] for i in (2, 3, 6, 7, 10, 11)], [1, 1, 2, 2, 3, 3])
        rows = [row for _, row in sorted({**parent, **added}.items())]
        counts = fire.lifecycle(rows)
        self.assertEqual((counts["orders"], counts["held_orders"], counts["releases"], counts["held_at_boundary"]), (5, 3, 3, 0))
        p = target_protocol()
        back = [audit.bare(r) for r in p.decode_replay_game_events(encode_game_events(rows, p))]
        self.assertEqual(back, rows)

    def test_gates_withhold_without_guessing(self):
        everything = ("fate of the unit order", 8)
        self.assertEqual(converted(units={})[3][1][everything[1]], "unit_target")
        self.assertEqual(converted(units={})[3][1][10], "command_withheld")
        narrow = {k: v for k, v in WITNESS.items() if not k.startswith("0x100/")}
        self.assertEqual([converted(witness=narrow)[3][1][i] for i in (13, 14)], ["order_shape"] * 2)
        _, _, _, (added, fate, _, _) = converted(drop=(0,))
        self.assertEqual({fate[i] for i in (4, 5, 8, 9, 13, 14)}, {"selection"})
        self.assertEqual(fate[6], "command_withheld")
        self.assertEqual((fate[2], added[2]["m_sequence"]), ("follower", 1))
        _, _, _, (_, fate, _, _) = converted(drop=(12,))
        self.assertEqual((fate[12], fate[13]), ("command_withheld", "descriptor"))
        source = recording()
        source[4] = event(39, 20, m_unitTag=1)
        self.assertEqual([converted(source)[3][1][i] for i in (4, 5, 6)],
                         ["not_a_command", "target_omitted", "command_withheld"])
        source = recording()
        source[4]["m_sequence"] = source[5]["m_sequence"] = None
        with self.assertRaises(ValueError):
            converted(source)

    def test_descriptors_belong_to_one_player_and_one_form(self):
        # Player 2 repeats a cast that only player 1 has in the accepted parent.
        source = recording() + [select(70, 5 << 18 | 1, user=2), order(71, 1, {"TargetPoint": point(1)}, CAST, 5, user=2),
                                update(72, point(9), 2, user=2), state(72, 1, 2, user=2)]
        parent = {**converted()[1], 17: select(70, 5 << 22 | 1, user=2)}
        fate = fire.convert(source, parent, {}, WITNESS)[1]
        self.assertEqual([fate[i] for i in (18, 19, 20)], ["command_withheld", "descriptor", "descriptor"])
        # The same flags and ability with another unit or unit group are another descriptor.
        for name in ("m_otherUnit", "m_unitGroup"):
            source = recording()
            source[12] = dict(source[12], **{name: 7})
            source.insert(15, order(51, 6, {"TargetPoint": point(7000)}, CAST, 5))
            source[16:16] = [update(52, point(1), 7), state(52, 1, 7)]
            parent = {0: select(0, 5 << 22 | 1), 1: current(source[1], flags=NEW_MOVE), 12: current(source[12], 9)}
            fate = fire.convert(source, parent, {}, WITNESS)[1]
            with self.subTest(name):
                self.assertEqual([fate[i] for i in (13, 14, 15, 16, 17)],
                                 ["order", "merged", "command_withheld", "descriptor", "descriptor"])

    def test_control_groups_and_other_banks_invalidate_a_selection(self):
        rows = [select(0, 1), event(39, 1, m_unitTag=1), select(2, 2)]
        self.assertEqual(fire.selections(rows, {0, 2}), [True, True, True])
        group = {"_event": "NNet.Game.SControlGroupUpdateEvent", "_eventid": 29, "_gameloop": 1, "_userid": {"m_userId": 1}}
        self.assertEqual(fire.selections([rows[0], group, rows[2]], {0, 1, 2}), [True, False, False])
        other = select(1, 3)
        other["m_controlGroupId"] = 2
        self.assertEqual(fire.selections([rows[0], other, rows[2]], {0, 1, 2}), [True, False, False])
        cleared = select(3, 4, {"ZeroIndices": []})
        self.assertEqual(fire.selections([rows[0], group, cleared], {0, 1, 2}), [True, False, True])

    def test_release_without_a_target_object(self):
        source = recording()
        parent = {0: select(0, 5 << 22 | 1), 1: current(source[1], flags=0x108), 12: current(source[12], 9), 16: source[16]}
        source[2] = event(39, 11, m_unitTag=1)
        witness = {**WITNESS, "0x108/None/None/TargetPoint": 1, "0x108/None/None/TargetUnit": 1}
        added, fate, _, _ = fire.convert(source, parent, {8: unit(7, 60, split=22), 10: unit(7, 60, split=22)}, witness)
        self.assertEqual((fate[3], fate[7], 3 in added), ("no_target_object", "no_target_object", False))

    def test_selection_chain(self):
        rows = [select(0, 1), select(1, 2), select(2, 3, {"ZeroIndices": []}), select(3, 4)]
        self.assertEqual(fire.selections(rows, {0, 1, 2, 3}), [True] * 4)
        self.assertEqual(fire.selections(rows, {0, 2, 3}), [True, False, True, True])
        self.assertEqual(fire.selections(rows, {0, 1, 3}), [True, True, False, False])
        self.assertEqual(fire.selections([event(39, 0, m_unitTag=1)], set()), [False])

    def test_parent_conflicts(self):
        source, parent, units, _ = converted()
        wrong = {**parent, 2: dict(source[2], m_sequence=9)}
        with self.assertRaisesRegex(ValueError, "another command"):
            fire.convert(source, wrong, units, WITNESS)
        with self.assertRaisesRegex(ValueError, "already contains"):
            fire.convert(source, {**parent, 5: source[5]}, units, WITNESS)
        second = recording()[:3] + [order(12, 8, {"TargetPoint": point(1)})]
        table = {0: parent[0], 1: parent[1], 3: current(second[3], flags=0x88108)}
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            fire.convert(second, table, {}, WITNESS)

    def test_lifecycle_refuses_loose_references(self):
        move = current(order(1, 1, {"TargetPoint": point(1)}), flags=NEW_MOVE)
        for rows in ([state(1, 0, 1)], [move, state(2, 0, 2)], [move, state(2, 0, 1), update(3, point(2), 1)],
                     [move, state(2, 2, 1)]):
            with self.assertRaises(ValueError):
                fire.lifecycle(rows)


class Audit(unittest.TestCase):
    def case(self):
        source, parent, units, (added, fate, home, _) = converted()
        ordered = sorted({**parent, **added})
        place = {n: k for k, n in enumerate(ordered)}
        names = ["parent", "order", "merged", "follower", "no_target_object", *fire.WITHHELD]
        return dict(source=source, parent=parent, rows=[{**parent, **added}[n] for n in ordered],
                    mapping=[place[home[i]] if i in home else None for i in range(len(source))], names=names,
                    fate=[names.index(fate[i]) for i in range(len(source))],
                    links=audit.links_from_parent(source, parent, {8: units[8], 10: units[10]}), eligible=units,
                    witnessed={k: {"recordings": n} for k, n in WITNESS.items()})

    def test_accepts_the_conversion_and_refuses_changes(self):
        case = self.case()
        result = audit.inspect(**case)
        self.assertEqual((result["output_rows"], result["source_rows_with_destination"], result["keys_never_released"]), (13, 16, 0))
        case["links"][61] = 41  # a second type, so that a wrong link can be proposed
        names = []
        for name, changed in audit.mutations(case):
            with self.subTest(name), self.assertRaises((ValueError, KeyError, IndexError)):
                audit.inspect(**changed)
            names.append(name)
        self.assertEqual(len(names), 22)

    def test_a_withheld_record_needs_a_true_reason(self):
        def without(case, gone, name):
            """Take the rows of these source ordinals out and give the ordinals another fate."""
            rows = {case["mapping"][i] for i in gone}
            left = [k for k in range(len(case["rows"])) if k not in rows]
            place = {k: n for n, k in enumerate(left)}
            fate = [case["names"].index(name) if i in gone else n for i, n in enumerate(case["fate"])]
            return dict(case, rows=[case["rows"][k] for k in left], mapping=[place.get(k) for k in case["mapping"]], fate=fate)

        case = self.case()
        for name in fire.WITHHELD:
            for gone in ({6}, {7}, {10}, {13, 14}, {4, 5, 6, 7}):
                with self.subTest(name, gone=gone), self.assertRaises(ValueError):
                    audit.inspect(**without(case, gone, name))
        # The true reasons of a converter with less evidence are accepted.
        source, parent, _, _ = converted()
        for units, witness in (({}, WITNESS), ({8: unit(7, 60, split=22)}, WITNESS),
                               ({}, {k: v for k, v in WITNESS.items() if not k.startswith("0x100/")})):
            added, fate, home, _ = fire.convert(source, parent, units, witness)
            ordered = sorted({**parent, **added})
            place = {n: k for k, n in enumerate(ordered)}
            less = dict(case, rows=[{**parent, **added}[n] for n in ordered], eligible=units,
                        mapping=[place[home[i]] if i in home else None for i in range(len(source))],
                        fate=[case["names"].index(fate[i]) for i in range(len(source))],
                        witnessed={k: {"recordings": n} for k, n in witness.items()})
            audit.inspect(**less)
            for i, name in fate.items():
                if name in fire.WITHHELD:
                    for other in set(fire.WITHHELD) - {name}:
                        wrong = [case["names"].index(other) if n == i else v for n, v in enumerate(less["fate"])]
                        with self.subTest("other reason", i=i, name=name, other=other), self.assertRaises(ValueError):
                            audit.inspect(**dict(less, fate=wrong))

    def test_conflicting_detached_rows_are_not_full_orders(self):
        source, parent, units, _ = converted()
        eligible = fire.eligible_units(units, parent, [8])
        added, _, home, _ = fire.convert(source, parent, eligible, WITNESS)
        self.assertTrue(set(range(8, 12)).isdisjoint(added.keys() | home.keys()))
        self.assertEqual(set(units), {8, 10})
        eligible = fire.eligible_units(units, parent, [10])
        added, _, home, _ = fire.convert(source, parent, eligible, WITNESS)
        self.assertEqual({8, 9, 11}, set(range(8, 12)).intersection(home))
        self.assertNotIn(10, added)
        for excluded in ([8], [10]):
            with self.assertRaisesRegex(ValueError, "Unit field"):
                audit.inspect(**dict(self.case(), eligible=fire.eligible_units(units, parent, excluded)))

    def test_reference_collector_still_receives_three_values(self):
        from unittest.mock import patch
        with patch.object(fire, "_read_parent", return_value=({1: {}}, b"wire", {3: {}}, 1)):
            parent, raw, eligible = fire.read_parent(None, None, None)
        self.assertEqual((parent, raw, eligible), ({1: {}}, b"wire", {3: {}}))

    def test_exclusion_integrity(self):
        source, parent, units, _ = converted()
        for bad in ([8, 8], [10, 8], [12], [8.0], [False]):
            with self.subTest(bad), self.assertRaises(ValueError):
                fire.eligible_units(units, parent, bad)
        with self.assertRaises(ValueError):
            fire.eligible_units(units, {**parent, 8: units[8]}, [8])

    def test_conflicts_derived_from_both_forms_and_all_users(self):
        target = unit(7, 40)
        other = deepcopy(target)
        other["m_snapshotPoint"]["x"] += 1
        rows = [update(30, target), order(30, 2, {"TargetUnit": target}, user=2), update(31, other),
                update(30, unit(7, 40, generation=2))]
        self.assertFalse(audit.position_conflicts(rows))
        rows.append(update(30, other))
        self.assertEqual(audit.position_conflicts(rows), {0, 1, 4})

    def test_cannot_drop_an_unreferenced_parent_or_alias_indices(self):
        case = self.case()
        case["mapping"][-1] = None
        case["rows"].pop()
        case["fate"][-1] = case["names"].index("not_a_command")
        with self.assertRaisesRegex(ValueError, "Missing parent"):
            audit.inspect(**case)
        for key, value in (("mapping", False), ("fate", -1)):
            case = self.case()
            case[key][0] = value
            with self.assertRaises(ValueError):
                audit.inspect(**case)

    def test_links_must_be_one_to_one(self):
        source, parent, units, _ = converted()
        with self.assertRaisesRegex(ValueError, "one-to-one"):
            audit.links_from_parent(source, parent, {8: units[8], 10: dict(units[10], m_snapshotUnitLink=61)})
        with self.assertRaisesRegex(ValueError, "restore"):
            audit.links_from_parent(source, parent, {8: dict(units[8], m_timer=1)})


class Evidence(unittest.TestCase):
    def test_published_state_names(self):
        def member(name, value):
            return ('"fullname": "NNet.Game.ECommandManagerState.%s",\n   "value": { "type": "IntLiteral", "value": "%d" }'
                    % (name, value))
        text = '"fullname": "NNet.Game.ECommandManagerState",\n' + ",\n".join(
            member(*v) for v in evidence.STATES.items()) + '\n"name": "SCommandManagerStateEvent"' + member("e_later", 9)
        self.assertEqual(evidence.manager_states(text.encode()), evidence.STATES)

    def test_summons_are_learned_from_full_orders_only(self):
        learn = [(True, 5, ["Nest"])] * 12 + [(True, None, [])] * 30
        tested = [(False, 5, ["Nest"])] * 3 + [(False, 5, [])] + [(False, None, [])] * 7 + [(False, None, ["Nest"])]
        result = evidence.summons([learn, tested, [(False, 6, ["Rare"])]])
        self.assertEqual(result["fire_records"], {
            "after_a_creating_ability/created_its_unit": 3, "after_a_creating_ability/no_unit": 1,
            "after_another_ability/created_another_unit": 1, "after_another_ability/no_unit": 8})
        self.assertEqual((result["creating_abilities"], result["recordings_with_a_match"]), (1, 1))
        twins = evidence.summons([[(True, 5, ["Clone", "Shade"])] * 12 + [(True, 5, [])] * 4 + [(True, 6, [])]])
        self.assertEqual((twins["unit_types"], twins["creating_abilities"], twins["full_orders_of_creating_abilities"],
                          twins["full_orders_that_created_their_unit"]), (2, 1, 16, 12))
        few = evidence.summons([[(True, 5, ["Nest"])] * 9 + tested])
        self.assertEqual(few["creating_abilities"], 0)


if __name__ == "__main__":
    unittest.main()
