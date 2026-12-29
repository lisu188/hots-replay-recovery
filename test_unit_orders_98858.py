"""One synthetic match with every kind of unit order. No recording or private file is needed."""
from copy import deepcopy
from pathlib import Path
from struct import pack
from types import SimpleNamespace
import unittest

import audit_unit_orders_98858 as audit
import target_situations_98858 as situations
import unit_numbers_98858 as numbers
import unit_orders_98858 as stage
from audit_offline_checkpoint_98858 import independently_index
from match_selections import timeline
from sparse_extension_98858 import interleave
from terrain_snapshot_height import Q
from test_fire_records_98858 import CAST, MOVE, NEW_MOVE, event, order, point, state, update

TYPES = {1: "HeroTyrande", 2: "HeroAbathur", 3: "MercLanerSiegeGiant", 4: "FootmanMinion", 5: "VehicleDragon",
         6: "NovaHoloCloneCloaked", 7: "AbathurEvolvedMonstrosity", 8: "AbathurSymbiote", 9: "HeroNova"}
OLD = {"HeroTyrande": 84, "HeroAbathur": 60, "MercLanerSiegeGiant": 558, "FootmanMinion": 421, "VehicleDragon": 67,
       "NovaHoloCloneCloaked": 207, "AbathurEvolvedMonstrosity": 36, "AbathurSymbiote": 302, "HeroNova": 75}
NEW = {"HeroTyrande": 850, "HeroAbathur": 493, "MercLanerSiegeGiant": 314, "FootmanMinion": 201, "VehicleDragon": 29,
       "AbathurEvolvedMonstrosity": 491, "AbathurSymbiote": 438, "HeroNova": 112}
OWNERS = {1: 1, 2: 6, 3: 12, 4: 12, 5: 6, 6: 6, 7: 6, 8: 6, 9: 2}
SITUATIONS = {k: [9, 5] for k in (
    "order/alive/enemy", "order/just died/enemy", "order/unseen/enemy", "order/alive/enemy/several positions", "order/alive/ally",
    "update/alive/enemy", "update/just died/enemy", "click/alive/enemy", "ping/alive/enemy", "click/alive/own")}
FORMS = {"%s/%s/%s/%s" % (flags, link, command, kind): {"recordings": 5}
         for flags, link, command in (("0x80108", None, None), ("0x100", 9, 0)) for kind in ("TargetPoint", "TargetUnit")}


def tag(index, split=18):
    return index << split | 1


def unit(index, x=100, flags=111, owner=None):
    owner = OWNERS[index] if owner is None else owner
    return {"m_targetUnitFlags": flags, "m_timer": 0, "m_tag": tag(index) if flags == 111 else 0,
            "m_snapshotUnitLink": OLD[TYPES[index]], "m_snapshotControlPlayerId": owner, "m_snapshotUpkeepPlayerId": owner,
            "m_snapshotPoint": point(x)}


def ping(loop, index):
    return event(39, loop, 0, m_unit=tag(index), m_point={"x": 1, "y": 1}, m_pingedMinimap=False, m_option=-1) | {
        "_event": "NNet.Game.STriggerPingEvent", "_eventid": 36}


def tracker():
    def on(kind, loop, index, **fields):
        return {"_eventid": kind, "_gameloop": loop, "m_unitTagIndex": index, "m_unitTagRecycle": 1, **fields}
    rows = [{"_eventid": 9, "_gameloop": 0, "m_playerId": p, "m_userId": p - 1, "m_slotId": p - 1} for p in range(1, 11)]
    rows += [on(1, 699 if i == 4 else 0, i, m_unitTypeName=name.encode(), m_controlPlayerId=0 if i == 5 else OWNERS[i],
                m_upkeepPlayerId=0, m_x=1, m_y=1) for i, name in TYPES.items()]
    rows += [on(3, 40, 5, m_controlPlayerId=6, m_upkeepPlayerId=6), on(2, 300, 3), on(2, 1000, 2), on(12, 1200, 2)]
    return sorted(rows, key=lambda e: e["_gameloop"])


SLOTS = [{"m_teamId": int(i > 4)} for i in range(10)]
TIMES = {"source_core_death_loop": 5000, "intervals": [
    {"death_loop": 1000, "timer_seconds_98858": 20, "recorded_revive_loop": 1200, "tag_index": 2, "tag_recycle": 1, "player_id": 6}]}


def pick(loop, groups, index=0, mask=None, user=0, split=18, links=OLD):
    return event(28, loop, user, m_controlGroupId=10, m_delta={
        "m_subgroupIndex": index, "m_removeMask": mask or {"None": None},
        "m_addSubgroups": [{"m_unitLink": links[name], "m_subgroupPriority": priority, "m_intraSubgroupPriority": 1, "m_count": len(units)}
                           for name, priority, units in groups],
        "m_addUnitTags": [tag(i, split) for _, _, units in groups for i in units]})


def recording():
    rows = [
        pick(0, [("HeroTyrande", 1, [1])]),                                     # 0 converted earlier
        pick(0, [("HeroAbathur", 1, [2])], user=5),                              # 1 converted earlier
        order(10, 1, {"TargetPoint": point(5)}, user=0),                         # 2 converted earlier, not released
        order(20, 2, {"TargetPoint": point(6)}, CAST, 5, user=0),                # 3 converted earlier
        order(30, 3, {"TargetUnit": unit(3)}, user=0),                           # 4 a full order on a living enemy
        update(31, unit(3, 101), user=0),                                        # 5 later unit
        update(32, point(7), user=0),                                            # 6 later point
        state(33, 0, user=0),                                                    # 7 release
        update(302, unit(3, 102), 4, user=0),                                    # 8 the unit died two ticks ago
        state(302, 2, 4, user=0),                                                # 9 repeated order, merged
        state(303, 0, user=0),                                                   # 10 release
        order(310, 5, {"TargetUnit": unit(9, flags=175, owner=6)}, CAST, 5, user=0),   # 11 out of sight
        order(320, 6, {"TargetUnit": unit(5)}, user=0),                          # 12 a piloted vehicle
        event(39, 320, 0, m_unitTag=tag(5)),                                     # 13 click
        ping(321, 5),                                                            # 14 ping
        order(400, 7, {"TargetUnit": unit(5, 200)}, user=0),                     # 15 first of two positions in one tick
        order(400, 8, {"TargetUnit": unit(5, 201)}, user=0),                     # 16 second position
        order(710, 9, {"TargetUnit": unit(4)}, user=0),                          # 17 open: first wave
        update(711, unit(4), user=0),                                            # 18
        event(39, 712, 0, m_unitTag=tag(4)),                                     # 19 open: first wave
        order(800, 10, {"TargetUnit": unit(6)}, user=0),                         # 20 open: no number
        order(810, 11, {"TargetUnit": unit(5)}, CAST, 77, user=0),               # 21 open: unknown ability
        order(1210, 12, {"TargetUnit": unit(2)}, user=0),                        # 22 open: still dead for the new client
        event(39, 1210, 0, m_unitTag=tag(2)),                                    # 23 open: the same hero
        order(1215, 1, {"TargetPoint": point(8)}, user=5),                       # 24 open: the sender is that hero
        order(1400, 2, {"TargetPoint": point(9)}, user=5),                       # 25 a point order with a known form
        update(1401, unit(1, 300), user=5),                                      # 26 later unit of an accepted order
        pick(1500, [("AbathurEvolvedMonstrosity", 9, [7]), ("AbathurSymbiote", 9, [8])], 1, {"ZeroIndices": []}, 5),  # 27 swapped
        order(1510, 3, {"TargetUnit": unit(9)}, user=5),                         # 28 behind that selection
        order(1520, 3, {"TargetUnit": unit(1, 102)}, user=5),                    # 29 returns to 28
        order(1530, 1, {"TargetUnit": unit(1, 103)}, user=5),                    # 30 open: returns to an order that is open itself
        order(1540, None, {"TargetUnit": unit(1)}, user=5),                      # 31 open: no number
        state(1550, 2, 13, user=0),                                              # 32 open: the stored target is a unit
        order(1560, 14, {"TargetUnit": unit(3)}, user=0),                        # 33 open: dead for a long time
        event(101, 1600, 0, m_leaveReason=0),                                    # 34 converted earlier
    ]
    return rows


def projection(source, done=(0, 1, 2, 3, 34)):
    rows, mapping, labels = [], [], []
    for i, e in enumerate(source):
        if i not in done:
            command = e["_eventid"] in (27, 103, 104, 105)
            label = "not_a_command" if not command else "descriptor" if e["_eventid"] == 27 else "command_withheld"
            if e["_eventid"] == 103 and e["m_state"] or e["_eventid"] == 105 and e["m_sequence"]:
                label = "unit_target"
            mapping.append(None)
            labels.append(label)
            continue
        row = deepcopy(e)
        if e["_eventid"] == 28:
            row["m_delta"]["m_addUnitTags"] = [t >> 18 << 22 | t & 0x3FFFF for t in e["m_delta"]["m_addUnitTags"]]
            for group in row["m_delta"]["m_addSubgroups"]:
                group["m_unitLink"] = next(NEW[name] for name, link in OLD.items() if link == group["m_unitLink"])
        if e["_eventid"] == 27:
            row.update(m_vector=None, m_cmdFlags=NEW_MOVE if e["m_cmdFlags"] == MOVE else CAST)
            if row["m_abil"]:
                row["m_abil"]["m_abilLink"] = 9
        rows.append(row)
        mapping.append(len(rows) - 1)
        labels.append("parent")
    ledger, _ = independently_index(source, mapping, labels)
    names = ["parent", "order", "merged", "follower", "descriptor", "unit_target", "command_withheld", "not_a_command"]
    return dict(source=source, rows=rows, mapping=mapping, labels=labels, names=names, ledger=dict(commands=ledger))


def proof(**changed):
    return dict(numbers=NEW, situations=SITUATIONS, forms=FORMS) | changed


def build(old, seen=None):
    seen = seen or proof()
    view = dict(states=timeline(tracker()), players={p - 1: p for p in range(1, 11)})
    history = {1: (1, 1), 6: (2, 1)}, {(2, 1): [(1200, 1320, "timer", 1000, 6)]}
    use = dict(seen, situations={k for k, (_, games) in seen["situations"].items() if games >= stage.FEWEST}, forms=set(seen["forms"]))
    return stage.additions(old, view, history, use, 1)


def case(old, records, updates, merged):
    rows, mapping, _, _ = interleave(old, records, updates, merged)
    return dict(rows=rows, mapping=mapping, extra={i: rows[mapping[i]] for i in records}, pairs=[[i, j] for i, j in merged.items()],
                changes=[[i, old["labels"][i], new] for i, new in sorted(updates.items())])


def inspect(old, result, seen=None):
    return audit.inspect(old, audit.World(tracker(), SLOTS, TIMES), seen or proof(), result)


class Stage(unittest.TestCase):
    def setUp(self):
        self.old = projection(recording())
        self.records, self.updates, self.merged, self.info = build(self.old)

    def test_every_input_is_added_or_explained(self):
        self.assertEqual(sorted(self.records), [4, 5, 6, 7, 8, 10, 11, 12, 13, 14, 15, 16, 25, 26, 27, 28, 29])
        self.assertEqual(self.merged, {9: 8})
        self.assertEqual(self.info["added"], {"clicks": 1, "full orders": 8, "later points": 1, "later units": 2, "pings": 1,
                                              "releases": 2, "repeated orders": 1, "selections": 1})
        self.assertEqual(self.info["left_open"], {
            "click: hero with another revival time": 1, "click: soldier of the first wave": 1, "order: ability without a translation": 1,
            "order: hero with another revival time": 1, "order: order without a number": 1, "order: return to an open order": 1,
            "order: sender with another revival time": 1, "order: situation without a current recording: order/dead/enemy": 1,
            "order: soldier of the first wave": 1, "order: stored target is a unit": 1, "order: type without a number": 1})

    def test_units_are_translated(self):
        giant, hidden, dragon = (self.records[i]["m_data"]["TargetUnit"] for i in (4, 11, 12))
        self.assertEqual((giant["m_tag"], giant["m_snapshotUnitLink"], giant["m_snapshotUpkeepPlayerId"]), (3 << 22 | 1, 314, 12))
        self.assertEqual((hidden["m_tag"], hidden["m_targetUnitFlags"], hidden["m_snapshotUnitLink"]), (0, 175, 112))
        self.assertEqual((dragon["m_snapshotControlPlayerId"], dragon["m_snapshotUpkeepPlayerId"], dragon["m_snapshotUnitLink"]), (6, 12, 29))
        self.assertEqual((self.records[13]["m_unitTag"], self.records[14]["m_unit"]), (5 << 22 | 1, 5 << 22 | 1))

    def test_orders_and_their_later_records(self):
        repeated = self.records[8]
        self.assertEqual((repeated["_eventid"], repeated["_gameloop"], repeated["m_sequence"], repeated["m_cmdFlags"]), (27, 302, 4, NEW_MOVE))
        self.assertEqual([self.records[i]["m_sequence"] for i in (5, 6, 7, 10, 26)], [3, 3, 3, 4, 2])
        self.assertEqual(self.updates[9], "merged")

    def test_groups_change_places_with_their_numbers(self):
        delta = self.records[27]["m_delta"]
        self.assertEqual([g["m_unitLink"] for g in delta["m_addSubgroups"]], [438, 491])
        self.assertEqual((delta["m_addUnitTags"], delta["m_subgroupIndex"]), ([8 << 22 | 1, 7 << 22 | 1], 0))

    def test_a_later_stage_can_start_from_the_result(self):
        rows, mapping, _, labels = interleave(self.old, self.records, self.updates, self.merged)
        ledger, _ = independently_index(self.old["source"], mapping, labels)
        records, updates, merged, info = build(dict(self.old, rows=rows, mapping=mapping, labels=labels, ledger=dict(commands=ledger)))
        self.assertEqual((records, updates, merged, info), ({}, {}, {}, dict(added={}, left_open=self.info["left_open"])))

    def test_an_unknown_form_keeps_an_order_out(self):
        reasons = build(self.old, proof(forms={k: v for k, v in FORMS.items() if "Unit" not in k}))[3]["left_open"]
        self.assertEqual(reasons["order: form without a current recording"], 7)

    def test_the_measured_evidence_is_read(self):
        folder = Path(__file__).with_name("observations")
        seen, checked = stage.evidence(folder), audit.evidence(folder)
        self.assertEqual((seen["numbers"]["AbathurSymbiote"], seen["numbers"]["AbathurEvolvedMonstrosity"]), (438, 491))
        self.assertNotIn("NovaHoloCloneCloaked", seen["numbers"])
        self.assertEqual(checked["situations"]["update/dead/enemy"], [2, 1])
        self.assertEqual(seen["situations"], {k for k, (_, games) in checked["situations"].items() if games > 2})
        self.assertEqual((seen["numbers"], seen["forms"]), (checked["numbers"], set(checked["forms"])))

    def test_the_first_wave_has_exact_limits(self):
        rows = tracker()
        for index, loop in ((20, 690), (21, 691), (22, 700)):
            rows.append(dict(next(e for e in rows if e.get("m_unitTagIndex") == 4), m_unitTagIndex=index, _gameloop=loop))
        view = dict(states=timeline(rows), players={0: 1})
        self.assertEqual(stage.Units(dict(source=[], mapping=[], rows=[]), view, {}, proof()).first_wave, {(4, 1), (21, 1)})
        self.assertEqual(audit.World(rows, SLOTS, TIMES).soldiers, {(4, 1), (21, 1)})

    def test_contradictions_are_refused(self):
        with self.assertRaisesRegex(ValueError, "contradict"):
            build(self.old, proof(numbers=NEW | {"HeroTyrande": 851}))
        source = recording()
        source[5]["m_target"]["m_snapshotUnitLink"] = 84
        with self.assertRaisesRegex(ValueError, "several types"):
            build(projection(source))
        source = recording()
        source[12]["m_data"]["TargetUnit"]["m_snapshotUpkeepPlayerId"] = 3
        with self.assertRaisesRegex(ValueError, "timer or owner"):
            build(projection(source))


class Audit(unittest.TestCase):
    def setUp(self):
        self.old = projection(recording())
        self.built = build(self.old)
        self.good = case(self.old, *self.built[:3])

    def test_it_derives_the_same_result(self):
        found = inspect(self.old, self.good)
        self.assertEqual({k: found[k] for k in ("added", "left_open")}, self.built[3])
        self.assertEqual((found["selections_replayed"], found["unit_targets_compared"]), (3, 12))

    def test_it_agrees_when_the_evidence_is_thinner(self):
        for missing in SITUATIONS:
            seen = proof(situations={k: [9, 2] if k == missing else v for k, v in SITUATIONS.items()})
            built = build(self.old, seen)
            found = inspect(self.old, case(self.old, *built[:3]), seen)
            with self.subTest(missing):
                self.assertEqual({k: found[k] for k in ("added", "left_open")}, built[3])
        with self.assertRaises(ValueError):
            inspect(self.old, self.good, proof(situations={k: v for k, v in SITUATIONS.items() if k != "order/unseen/enemy"}))

    def test_it_agrees_without_a_selection(self):
        old = projection(recording()[1:], (0, 1, 2, 33))
        built = build(old)
        self.assertEqual(built[3]["left_open"]["order: unknown selection"], 11)
        found = inspect(old, case(old, *built[:3]))
        self.assertEqual({k: found[k] for k in ("added", "left_open")}, built[3])

    def test_every_changed_field_is_refused(self):
        def variants(row):
            for name, value in row.items():
                if isinstance(value, dict):
                    for inner in variants(value):
                        yield {**row, name: inner}
                elif isinstance(value, list):
                    for n, item in enumerate(value):
                        for inner in variants(item) if isinstance(item, dict) else [item + 1]:
                            yield {**row, name: value[:n] + [inner] + value[n + 1:]}
                elif not name.startswith("_event"):
                    yield {**row, name: 1 if value is None else value + 1 if isinstance(value, int) else value}
        count = 0
        for i, row in self.good["extra"].items():
            for other in variants(row):
                if other == row:
                    continue
                bad = dict(self.good, extra={**self.good["extra"], i: other}, rows=[*self.good["rows"]])
                bad["rows"][self.good["mapping"][i]] = other
                with self.subTest(i=i, other=other), self.assertRaises((ValueError, KeyError, IndexError)):
                    inspect(self.old, bad)
                count += 1
        self.assertGreater(count, 200)

    def test_missing_extra_and_relabelled_rows_are_refused(self):
        for i in self.good["extra"]:
            with self.subTest(i=i), self.assertRaises(ValueError):
                inspect(self.old, dict(self.good, extra={j: row for j, row in self.good["extra"].items() if j != i}))
        with self.assertRaises(ValueError):
            inspect(self.old, dict(self.good, extra={**self.good["extra"], 17: self.good["extra"][12]}))
        with self.assertRaisesRegex(ValueError, "belongs to an order"):
            inspect(self.old, dict(self.good, pairs=[]))
        with self.assertRaisesRegex(ValueError, "Wrong fate"):
            inspect(self.old, dict(self.good, changes=self.good["changes"][1:]))

    def test_a_group_outside_the_selection_is_refused(self):
        for index in (-2, 2):
            row = deepcopy(self.good["extra"][27])
            row["m_delta"]["m_subgroupIndex"] = index
            bad = dict(self.good, extra={**self.good["extra"], 27: row}, rows=[*self.good["rows"]])
            bad["rows"][self.good["mapping"][27]] = row
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, "outside the selection"):
                inspect(self.old, bad)

    def test_groups_listed_in_another_order_are_refused(self):
        row = deepcopy(self.good["extra"][27])
        row["m_delta"]["m_addSubgroups"].reverse()
        row["m_delta"]["m_addUnitTags"].reverse()
        bad = dict(self.good, extra={**self.good["extra"], 27: row}, rows=[*self.good["rows"]])
        bad["rows"][self.good["mapping"][27]] = row
        with self.assertRaisesRegex(ValueError, "Groups in another order"):
            inspect(self.old, bad)

    def test_the_tracker_is_read_like_the_evidence(self):
        world, history = audit.World(tracker(), SLOTS, TIMES), timeline(tracker())
        for index in TYPES:
            for loop in (0, 39, 40, 299, 300, 316, 317, 699, 1000, 1017, 1200):
                for owner in (None, 0, 1, 2, 6, 12):
                    if loop >= history[index, 1][0][0]:
                        self.assertEqual(world.describe(0, (index, 1), loop, owner),
                                         situations.life(world.team, 1, tag(index), loop, history, 18, owner))
        self.assertEqual([world.moved((2, 1), loop) for loop in (1200, 1201, 1319, 1320)], [False, True, True, False])

    def test_an_earlier_unit_is_checked_too(self):
        old = projection(recording(), (0, 1, 2, 3, 13, 34))
        result = case(old, *build(old)[:3])
        with self.assertRaisesRegex(ValueError, "A unit differs"):  # the copied tag of 13 was never widened
            inspect(old, result)

    def test_revival_times(self):
        away = audit.World(tracker(), SLOTS, TIMES).away
        self.assertEqual(away[2, 1], [(1200, 1320)])
        late = deepcopy(TIMES)
        late["intervals"][0]["recorded_revive_loop"] = 1500
        self.assertEqual(audit.World(tracker(), SLOTS, late).away[2, 1], [(1321, 1500)])
        late["intervals"][0]["recorded_revive_loop"] = None
        self.assertEqual(audit.World(tracker(), SLOTS, late).away[2, 1], [(1321, 5000)])


class Situations(unittest.TestCase):
    TEAMS = {p: int(p > 5) for p in range(1, 11)} | {11: 0, 12: 1}

    def seen(self, row, player=1):
        return situations.situation(row, self.TEAMS, player, timeline(tracker()), 18)

    def test_condition_and_side(self):
        for loop, name in ((299, "alive"), (300, "just died"), (316, "just died"), (317, "dead")):
            self.assertEqual(self.seen(order(loop, 1, {"TargetUnit": unit(3)})), "order/%s/enemy" % name)
        self.assertEqual(self.seen(update(20, unit(9))), "update/alive/ally")
        self.assertEqual(self.seen(update(20, unit(5, owner=6))), "update/alive/enemy/other owner")
        self.assertEqual(self.seen(event(39, 20, m_unitTag=tag(1))), "click/alive/own")
        self.assertEqual(self.seen(ping(20, 5)), "ping/alive/neutral")
        self.assertEqual(self.seen(event(39, 20, m_unitTag=tag(55))), "click/unknown/neutral")
        self.assertEqual(self.seen(order(20, 1, {"TargetUnit": unit(3, flags=175)})), "order/unseen/enemy")
        with self.assertRaisesRegex(ValueError, "Another kind"):
            self.seen(order(20, 1, {"TargetUnit": unit(3) | {"m_targetUnitFlags": 47}}))

    def test_one_recording(self):
        found, links, gaps, order_ = situations.inspect(recording()[:17] + [recording()[27]], tracker(), SLOTS, 18)
        self.assertEqual(found["order/alive/enemy/several positions"], 2)
        self.assertEqual((found["order/unseen/enemy"], found["update/just died/enemy"], found["ping/alive/enemy"]), (1, 1, 1))
        self.assertEqual((links["MercLanerSiegeGiant"], links["AbathurSymbiote"], dict(gaps)), ({558: 3}, {302: 1}, {2: 1}))
        self.assertEqual(order_["selections of several types"], 1)
        self.assertEqual(order_["groups by falling priority, then rising number"], 1)
        total = situations.summary([(found, links, gaps, order_, {"hero/on the ground": 3})] * 2)
        self.assertEqual(total["heights"], {"hero/on the ground": [6, 2]})
        self.assertEqual((total["recordings"], total["situations"]["order/alive/enemy/several positions"]), (2, [4, 2]))
        self.assertEqual(total["type_numbers"]["VehicleDragon"], {"67": 6})

    def test_heights(self):
        cells = b"".join(pack("<HH", 2000, 1) for _ in range(16))  # flat ground at 32,000
        plane = SimpleNamespace(width=4, height=4, raw=bytes(64) + cells)
        def row(index, z, loop=20, x=Q):
            return order(loop, 1, {"TargetUnit": unit(index) | {"m_snapshotPoint": {"x": x, "y": Q, "z": z}}})
        rows = [row(1, 32000), row(1, 33024), row(2, 30975), row(3, 32000), row(3, 32000, 400), row(3, 1, x=9 * Q), order(1, 1, {"None": None})]
        self.assertEqual(situations.heights(rows, timeline(tracker()), 18, plane), {
            "hero/on the ground": 1, "hero/up to 1024 off": 1, "hero/more than 1024 off": 1, "other unit/on the ground": 1})

    def test_teams_come_from_the_lobby(self):
        self.assertEqual(situations.teams_of(tracker(), SLOTS), self.TEAMS)
        with self.assertRaisesRegex(ValueError, "two teams"):
            situations.teams_of(tracker(), [{"m_teamId": 0}] * 10)

    def test_groups(self):
        delta = pick(0, [("HeroNova", 1, [9]), ("AbathurSymbiote", 9, [7, 8])])["m_delta"]
        self.assertEqual(situations.groups_of(delta), [[tag(9)], [tag(7), tag(8)]])
        self.assertFalse(situations.ordered(delta))
        with self.assertRaisesRegex(ValueError, "outside"):
            situations.groups_of(delta | {"m_addUnitTags": [tag(i) for i in (6, 7, 8, 9)]})


class Numbers(unittest.TestCase):
    FIRST = b"""<Catalog><CUnit default="1" id="Base"/><CUnit id="Tower"><SubgroupAlias value="Alias"/></CUnit>
        <CActorUnit id="X" unitName="NotCounted"/><CEffectCreateUnit id="Make"><SpawnUnit value="Nest"/></CEffectCreateUnit>
        <CEffectLaunchMissile id="Shot"/><CEffectLaunchMissile id="Own"><AmmoUnit value="Bolt"/></CEffectLaunchMissile>
        <CEffectLaunchMissile id="Child" parent="Own"/><CUnit id="##id##Copy"/></Catalog>"""
    ORDER = ["Base", "Tower", "Alias", "Nest", "ShotWeapon", "Bolt", "Last"]

    def test_first_mentions_are_counted_in_file_order(self):
        found = numbers.count([self.FIRST, b'<Catalog><CUnit id="Nest"/><CUnit id="Last"/></Catalog>'])
        self.assertEqual(sorted(found, key=found.get), self.ORDER)

    def test_a_number_needs_two_agreeing_neighbours(self):
        position = {name: n for n, name in enumerate(self.ORDER)}
        self.assertEqual(numbers.place("Alias", position, {"Tower": 11, "Nest": 13}), (12, "Tower", "Nest"))
        self.assertIsNone(numbers.place("Alias", position, {"Tower": 11, "Nest": 14}))
        self.assertIsNone(numbers.place("Alias", position, {"Tower": 11}))
        self.assertIsNone(numbers.place("Unknown", position, {"Tower": 11, "Nest": 13}))
        self.assertEqual(numbers.place("Nest", position, {"Alias": 12, "Nest": 99, "ShotWeapon": 14})[0], 13)

    def test_shared_and_changing_numbers_are_not_used(self):
        seen = {"Tower": {"5": 9}, "Ruin": {"5": 1, "6": 2}, "GraveA": {"7": 1}, "GraveB": {"7": 3}, "Late": {"960": 1}, "Nest": {"8": 2}}
        self.assertEqual(numbers.observed({"builds": {"98858": {"type_numbers": seen}}}), {"Tower": 5, "Nest": 8})

    def test_files_are_read_in_load_order(self):
        core, main = numbers.BASE % "core", numbers.BASE % "heroesdata"
        names = {core + "gamedata/b.xml", core + "gamedata/a.xml", core + "gamedata/sub/z.xml", core + "gamedata/sub/unlisted.xml",
                 main + "gamedata/unit.xml", main + "gamedata/heroes/x.xml"}
        listed = {"core": ["gamedata/sub/z.xml", "gamedata/missing.xml"], "heroesdata": ["gamedata/unit.xml", "gamedata/heroes/x.xml"]}
        self.assertEqual(numbers.load_order(names, listed), [core + "gamedata/a.xml", core + "gamedata/b.xml", core + "gamedata/sub/z.xml",
                                                             main + "gamedata/unit.xml", main + "gamedata/heroes/x.xml"])
        self.assertEqual(numbers.included(b'<Includes><Catalog path="GameData\\\\UnitData.xml"/><Other path="x"/></Includes>'),
                         ["gamedata//unitdata.xml"])


if __name__ == "__main__":
    unittest.main()
