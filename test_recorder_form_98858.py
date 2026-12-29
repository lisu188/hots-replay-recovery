"""Synthetic commands of one or two players in both builds. No recording or private file is needed."""
from copy import deepcopy
import unittest

import audit_recorder_form_98858 as audit
import recorder_form_98858 as form
from encoders import encode_game_events
from opening_birth_wire import target_protocol
from recorder_rules_98858 import BREACHES, returns, review, same_target
from test_fire_records_98858 import CAST, MOVE, NEW_MOVE, current, event, order, point, select, state, unit, update

QUEUED, HELD_CAST, NEW_HELD_CAST = 0x10A, 0x100100, 0x80100


def recording():
    """Moves that are displaced, continued, repeated and abandoned, and one queued move."""
    a, near, far = point(4096), point(4300), point(9000)
    return [
        select(0, 5 << 18 | 1),                               # 0
        order(10, 1, {"TargetPoint": a}),                      # 1 move
        order(11, 2, {"None": None}, CAST, 5),                 # 2 cast displaces 1
        order(12, 1, {"TargetPoint": near}),                   # 3 back to 1, not farther than 256 units
        state(12, 0),                                          # 4 releases 1
        order(20, 3, {"TargetPoint": a}),                      # 5 move
        order(21, 4, {"None": None}, CAST, 5),                 # 6 cast displaces 3
        order(22, 3, {"TargetPoint": far}),                    # 7 back to 3 with a new point
        update(23, point(12000)),                              # 8 follows 3
        state(24, 0),                                          # 9 releases 3
        update(30, unit(7, 40), 5),                            # 10 order for 5
        state(30, 2, 5),                                       # 11 merged
        update(31, unit(7, 40)),                               # 12 same unit
        update(32, unit(8, 40)),                               # 13 other unit
        order(33, 6, {"None": None}, HELD_CAST, 5),            # 14 held cast displaces 5 for good
        state(35, 0),                                          # 15 releases 6
        order(40, 7, {"TargetPoint": a}, QUEUED),              # 16 queued move
        order(50, 8, {"TargetPoint": a}),                      # 17 move, still open when the player leaves
        event(101, 60, m_leaveReason=0),                       # 18
    ]


def projection(source=None, withheld=()):
    """The recorded inputs one for one, as the project's projections keep them."""
    source = source or recording()
    flags = {MOVE: NEW_MOVE, CAST: CAST, QUEUED: QUEUED, HELD_CAST: NEW_HELD_CAST}
    cells, merged, labels, key, last = {}, {}, [], {}, {}
    for i, e in enumerate(source):
        user, kind, label = e["_userid"]["m_userId"], e["_eventid"], "parent"
        if kind == 27:
            key[user], last[user] = e["m_sequence"], e
            row = current(e, 9 if e["m_abil"] else None, flags[e["m_cmdFlags"]])
        elif kind == 28:
            row = select(e["_gameloop"], 5 << 22 | 1, user=user)
        elif kind in (104, 105) and e["m_sequence"] is not None:
            key[user], label = e["m_sequence"], "order"
            name = "TargetPoint" if kind == 104 else "TargetUnit"
            row = dict(current(last[user], None, flags[last[user]["m_cmdFlags"]]), _gameloop=e["_gameloop"],
                       m_sequence=e["m_sequence"], m_data={name: e["m_target"]})
        elif kind == 103 and e["m_state"]:
            merged[i], row, label = i - 1, None, "merged"
        elif kind in (103, 104, 105):
            row, label = dict(e, m_sequence=key[user]), "follower"
        else:
            row = e
        labels.append(label)
        if i in withheld:
            labels[i], row = withheld[i], None
        if row is not None:
            cells[i] = translated(deepcopy(row))
    place = {i: k for k, i in enumerate(sorted(cells))}
    mapping = [place.get(merged.get(i, i)) for i in range(len(source))]
    return dict(source=source, rows=[cells[i] for i in sorted(cells)], mapping=mapping, labels=labels)


def translated(row):
    """Widen the unit tag of a target from 18 to 22 slot bits, with another type link."""
    target = row["m_data"].get("TargetUnit") if row["_eventid"] == 27 else row.get("m_target")
    if target and "m_tag" in target:
        target.update(m_tag=target["m_tag"] >> 18 << 22 | target["m_tag"] & 0x3FFFF, m_snapshotUnitLink=60)
    return row


def finished(old):
    cells, fate, derived = form.rewrite(old["source"], old["rows"], old["mapping"], old["labels"])
    order_ = sorted(cells)
    place, first = {cell: k for k, cell in enumerate(order_)}, {}
    for i, k in enumerate(old["mapping"]):
        if k is not None:
            first.setdefault(k, i)
    mapping = [None if fate[i] in ("unchanged_target", "no_target_object") else
               place.get((i if k is None else first[k], 0)) for i, k in enumerate(old["mapping"])]
    return dict(rows=[cells[c] for c in order_], mapping=mapping, labels=fate,
                derived=[[place[at, step], issue, at, why] for at, step, issue, why in derived])


class Rules(unittest.TestCase):
    def test_a_genuine_life_has_no_breach(self):
        rows = [current(order(1, 1, {"TargetPoint": point(1)}), flags=NEW_MOVE), order(2, 2, {"None": None}, CAST, 9),
                update(3, point(900), 1), update(4, unit(3, 4, split=22), 1), update(5, unit(4, 4, split=22), 1),
                state(6, 0, 1), current(order(7, 3, {"TargetPoint": point(1)}), flags=QUEUED), state(7, 0, 3)]
        seen = review(rows)
        self.assertEqual({name: seen[name] for name in BREACHES}, dict.fromkeys(BREACHES, 0))
        self.assertEqual([seen[k] for k in ("orders", "held_orders", "releases", "displaced_then/point", "most_open")],
                         [3, 1, 2, 1, 1])

    def test_every_breach_is_seen(self):
        move, cast = current(order(1, 1, {"TargetPoint": point(1)}), flags=NEW_MOVE), order(2, 2, {"None": None}, CAST, 9)
        on_unit = current(order(1, 1, {"TargetUnit": unit(3, 4, split=22)}), flags=NEW_MOVE)
        queued = current(order(1, 1, {"TargetPoint": point(1)}), flags=QUEUED)
        end = state(9, 0, 1)
        cases = {
            "order_on_a_used_number": [move, cast, dict(move, _gameloop=3), end],
            "fire_record": [move, state(9, 2, 1)],
            "record_without_a_number": [move, state(8, 0), end],
            "point_update_within_256": [move, update(2, point(257), 1), end],
            "unit_update_to_the_same_unit": [on_unit, update(2, unit(3, 5, split=22), 1), end],
            "queued_order_not_released_at_once": [queued, state(2, 0, 1)],
            "ordinary_order_over_an_open_one": [move, dict(move, m_sequence=2), state(9, 0, 2), end],
            "held_at_the_end": [move],
        }
        self.assertEqual(set(cases), set(BREACHES))
        for name, rows in cases.items():
            with self.subTest(name):
                self.assertGreater(review(rows)[name], 0)
        self.assertEqual(review([move, update(2, point(258), 1), end])["point_update_within_256"], 0)
        self.assertEqual(review([queued])["queued_order_not_released_at_once"], 1)

    def test_when_a_target_is_new(self):
        moved, nothing = dict(unit(3, 4), m_snapshotPoint=point(1)), dict(unit(0, 4), m_tag=0)
        cases = [(("None", None), ("None", None), True), (("None", None), ("TargetPoint", point(1)), False),
                 (("TargetPoint", point(0, 0)), ("TargetPoint", point(256, 0, z=9)), True),
                 (("TargetPoint", point(0, 0)), ("TargetPoint", point(256, 1)), False),
                 (("TargetUnit", unit(3, 4)), ("TargetUnit", moved), True),
                 (("TargetUnit", unit(3, 4)), ("TargetUnit", unit(3, 4, generation=2)), False),
                 (("TargetUnit", nothing), ("TargetUnit", nothing), True),
                 (("TargetUnit", nothing), ("TargetUnit", dict(nothing, m_snapshotPoint=point(1))), False)]
        for old, new, same in cases:
            with self.subTest(old=old, new=new):
                self.assertEqual((same_target(old, new), audit.repeats(old, new)), (same, same))

    def test_old_returns_repeat_their_command(self):
        seen = returns(recording())
        self.assertEqual((seen["returns"], seen["returns_that_repeat_the_descriptor"]), (2, 2))
        self.assertEqual((seen["then/release"], seen["then/update"], seen["displaced_and_never_continued"]), (1, 1, 1))
        other = recording()
        other[3]["m_cmdFlags"] = HELD_CAST
        self.assertEqual(returns(other)["returns_that_repeat_the_descriptor"], 1)


class Form(unittest.TestCase):
    def test_every_rule_on_one_stream(self):
        old = projection()
        before = review(old["rows"])
        self.assertEqual([before[k] for k in ("order_on_a_used_number", "unit_update_to_the_same_unit",
                                              "queued_order_not_released_at_once", "held_at_a_boundary")], [2, 1, 1, 2])
        new = finished(old)
        self.assertEqual([(i, label) for i, label in enumerate(new["labels"]) if label != old["labels"][i]],
                         [(3, "unchanged_target"), (7, "continued"), (12, "unchanged_target")])
        row = new["rows"][new["mapping"][7]]
        self.assertEqual((row["_eventid"], row["m_sequence"], row["m_target"], row["_gameloop"]), (104, 3, point(9000), 22))
        self.assertEqual([(issue, after, why) for _, issue, after, why in new["derived"]],
                         [(11, 14, "displaced_command"), (16, 16, "queued_order")])
        for k, _, after, _ in new["derived"]:
            self.assertEqual(new["rows"][k-1]["_gameloop"], new["rows"][k]["_gameloop"])
        counts, commands = audit.inspect(old["source"], old, new)
        self.assertEqual(counts, dict(displaced_command=1, queued_order=1, repeated=2))
        self.assertEqual((commands["orders"], commands["held_at_a_boundary"]), (8, 1))
        p = target_protocol()
        back = [audit.bare(r) for r in p.decode_replay_game_events(encode_game_events(new["rows"], p))]
        self.assertEqual(back, new["rows"])

    def test_unresolved_records(self):
        # A withheld return with an unchanged target needs no record, so its release can be written again.
        old = projection(withheld={3: "command_withheld", 4: "command_withheld"})
        new = finished(old)
        self.assertEqual((new["labels"][3], new["labels"][4]), ("unchanged_target", "follower"))
        audit.inspect(old["source"], old, new)
        # Without the first order, the return itself opens the command.
        old = projection(withheld={5: "command_withheld"})
        new = finished(old)
        self.assertEqual((new["labels"][5], new["labels"][7]), ("command_withheld", "parent"))
        audit.inspect(old["source"], old, new)
        # A new unit target without a translation stays unresolved. A repeated one needs none.
        old = projection(withheld={12: "unit_target", 13: "unit_target"})
        new = finished(old)
        self.assertEqual((new["labels"][12], new["labels"][13]), ("unchanged_target", "unit_target"))
        self.assertEqual(audit.inspect(old["source"], old, new)[0]["still_unresolved_target"], 1)
        # Nothing is derived for a command that has no order in the stream.
        old = projection(withheld={10: "unit_target", 11: "unit_target", 12: "command_withheld", 13: "command_withheld"})
        self.assertEqual([why for *_, why in finished(old)["derived"]], ["queued_order"])

    def test_a_number_starts_again_after_leaving(self):
        move = {"TargetPoint": point(1)}
        source = [order(1, 1, move), event(101, 2, m_leaveReason=0), order(3, 1, move), order(4, 2, {"None": None}, CAST, 5),
                  order(5, 1, move), state(5, 0)]
        found = form.lives(source)
        self.assertEqual([([c.issue for c in life.issues], life.displaced, life.released) for life in found],
                         [([0], None, False), ([2, 4], None, True), ([3], None, False)])

    def test_players_are_independent(self):
        first, second = recording(), recording()
        for e in second:
            e["_userid"] = {"m_userId": 2}
        old = projection(sorted(first + second, key=lambda e: (e["_gameloop"], e["_userid"]["m_userId"])))
        new = finished(old)
        self.assertEqual(len(new["derived"]), 4)
        audit.inspect(old["source"], old, new)

    def test_audit_refuses_every_wrong_result(self):
        old = projection()
        good = finished(old)
        at = good["mapping"]
        release = next(k for k, *_, why in good["derived"] if why == "displaced_command")

        def without(new, k):
            """Remove one written row and close the gap in every reference to later rows."""
            del new["rows"][k]
            new["mapping"] = [None if n == k else n - (n is not None and n > k) if n is not None else None for n in new["mapping"]]
            new["derived"] = [[n - (n > k), *rest] for n, *rest in new["derived"] if n != k]

        def label(new, i, name):
            new["labels"][i] = name

        def lost(i, name):
            def change(new):
                without(new, at[i])
                label(new, i, name)
            return change

        changes = {
            "release lost and called repeated": lost(4, "unchanged_target"),
            "release lost and called withheld": lost(4, "command_withheld"),
            "new target called repeated": lost(8, "unchanged_target"),
            "new target called withheld": lost(8, "command_withheld"),
            "continued command lost": lost(7, "unchanged_target"),
            "new unit called unresolved": lost(13, "unit_target"),
            "selection lost": lost(0, "not_a_command"),
            "derived release lost": lambda new: without(new, release),
            "derived release for another number": lambda new: new["rows"][release].update(m_sequence=3),
            "derived release at another tick": lambda new: new["rows"][release].update(_gameloop=34),
            "derived release with another reason": lambda new: new["derived"][0].__setitem__(3, "queued_order"),
            "derived release after another record": lambda new: new["derived"][0].__setitem__(2, 13),
            "derived release counted as recorded": lambda new: new["derived"].pop(),
            "unchanged target called unresolved": lambda new: label(new, 12, "unit_target"),
            "unresolved label on a written row": lambda new: label(new, 8, "command_withheld"),
            "another name for a written row": lambda new: label(new, 8, "parent"),
            "release called continued": lambda new: label(new, 4, "continued"),
            "changed point": lambda new: new["rows"][at[7]].update(m_target=point(9001)),
            "changed number": lambda new: new["rows"][at[8]].update(m_sequence=1),
            "changed order": lambda new: new["rows"][at[1]].update(m_cmdFlags=CAST),
            "changed player": lambda new: new["rows"][at[7]].update(_userid={"m_userId": 2}),
            "swapped rows": lambda new: new["rows"].__setitem__(slice(1, 3), new["rows"][2:0:-1]),
        }
        audit.inspect(old["source"], old, good)
        for name, change in changes.items():
            new = deepcopy(good)
            change(new)
            with self.subTest(name), self.assertRaises((ValueError, KeyError)):
                audit.inspect(old["source"], old, new)

    def test_projection_order_is_required(self):
        old = projection()
        with self.assertRaisesRegex(ValueError, "recorded order"):
            form.rewrite(old["source"], old["rows"], old["mapping"][::-1], old["labels"])


if __name__ == "__main__":
    unittest.main()
