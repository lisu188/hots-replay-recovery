"""Check the inputs added by `unit_orders_98858.py` against the recording, without calling the builder.

The audit walks through the records of every player. From the recording, the tracker, the revival times and the measured
evidence it derives each row that the stage must add. The result must contain exactly these rows, and every order that
stays open must have the reported reason. The audit also replays all selections of both streams and compares every unit
target of the complete result, including those of earlier stages.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from audit_sparse_extension_98858 import read_checked
from audit_stored_targets_98858 import TARGETS, select
from literal_inputs_98785 import SOURCE, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from offline_checkpoint_98858 import record
from protocol_loader import load_protocol
from sparse_extension_98858 import baseline
from unit_orders_98858 import BASE, BRANCH, FEWEST, NUMBERS, SITUATIONS

FORMS = ("fire-record-evidence-98858.json", (6272, "fda02c9a0ee3a314b5ed8ec86d79ec87305b189deee8989a1e02544873ea9d7f"))
INTERVALS = "2e1c71cdce32133d20f7cb754ef7dfdd5ab977acb5d535fc127883560c20ed73"
OWN = ("_gameloop", "_userid", "m_sequence", "m_data")  # what differs between two orders with one descriptor
NAMED = {39: ("click", "m_unitTag"), 36: ("ping", "m_unit")}
FOLLOWERS = {103: "releases", 104: "later points", 105: "later units"}


def split(word):
    return word >> 18, word & 0x3FFFF


def widened(word):
    return word >> 18 << 22 | word & 0x3FFFF


def target_unit(e):
    return e["m_data"].get("TargetUnit") if e["_eventid"] == 27 else e["m_target"] if e["_eventid"] == 105 else None


def form(row):
    return json.dumps({k: v for k, v in row.items() if k not in OWN}, sort_keys=True)


class World:
    """What the tracker, the lobby and the revival times say about the units of the match."""

    def __init__(self, tracker, slots, intervals):
        self.past, self.away, self.hero = defaultdict(list), defaultdict(list), {}
        for e in tracker:
            if e["_eventid"] in (1, 2, 3, 6, 12):
                self.past[e["m_unitTagIndex"], e["m_unitTagRecycle"]].append(e)
        seats = [e for e in tracker if e["_eventid"] == 9]
        self.players = {e["m_userId"]: e["m_playerId"] for e in seats}
        self.team = {e["m_playerId"]: slots[e["m_slotId"]]["m_teamId"] for e in seats} | {11: 0, 12: 1}
        self.born = {tag: rows[0]["m_unitTypeName"].decode() for tag, rows in self.past.items()}
        for tag, name in self.born.items():
            if name.startswith("Hero") and self.past[tag][0]["m_controlPlayerId"] in self.team:
                self.hero.setdefault(self.past[tag][0]["m_controlPlayerId"], tag)
        self.soldiers = {tag for tag, name in self.born.items() if 690 < self.past[tag][0]["_gameloop"] < 700 and
                         name in ("FootmanMinion", "RangedMinion", "WizardMinion")}
        core = intervals["source_core_death_loop"]
        for life in intervals["intervals"]:
            back, due = life["recorded_revive_loop"], life["death_loop"] + 16 * life["timer_seconds_98858"]
            back = core if back is None else min(core, back)
            self.away[life["tag_index"], life["tag_recycle"]].append((min(back, due), max(back, due + 1 if back > due else due)))
            if back > due:  # the new client may need one tick more
                self.away[life["tag_index"], life["tag_recycle"]][-1] = (due + 1, back)

    def moved(self, tag, loop):
        """Would the hero be dead in one client and alive in the other?"""
        return any(first < loop < last for first, last in self.away.get(tag, ()))

    def side(self, user, owner):
        player = self.players[user]
        return "neutral" if owner not in self.team else "own" if owner == player else \
            "ally" if self.team[owner] == self.team[player] else "enemy"

    def describe(self, user, tag, loop, owner=None):
        """Name the condition and the side of a unit from its births, deaths, revivals and owner changes."""
        rows = [e for e in self.past[tag] if e["_gameloop"] <= loop]
        check(rows, "Unit from the future")
        turn = next(e for e in reversed(rows) if e["_eventid"] != 3)
        last = next(e["m_controlPlayerId"] for e in reversed(rows) if "m_controlPlayerId" in e)
        name = "alive" if turn["_eventid"] != 2 else "just died" if loop - turn["_gameloop"] <= 16 else "dead"
        owner = last if owner is None else owner
        return name + "/" + self.side(user, owner) + ("/other owner" if owner != last else "")


class Recording:
    """Derive the current form of everything that the recorded inputs name."""

    def __init__(self, old, world, proof):
        self.source, self.world, self.proof = old["source"], world, proof
        self.names, self.places = defaultdict(set), defaultdict(set)
        for e in self.source:
            unit = target_unit(e)
            if unit and unit["m_tag"]:
                self.names[unit["m_snapshotUnitLink"]].add(world.born[split(unit["m_tag"])])
                self.places[e["_gameloop"], unit["m_tag"]].add(json.dumps(unit["m_snapshotPoint"], sort_keys=True))

    def number(self, link):
        name, = self.names[link]
        return self.proof["numbers"].get(name)

    def needs(self, i):
        """Name the situations of a record that current recordings must contain."""
        e = self.source[i]
        user, loop, unit = e["_userid"]["m_userId"], e["_gameloop"], target_unit(e)
        if unit is None:
            kind, field = NAMED[e["_eventid"]]
            return {kind + "/" + self.world.describe(user, split(e[field]), loop)}
        kind = "update" if e["_eventid"] == 105 and e["m_sequence"] is None else "order"
        side = self.world.side(user, unit["m_snapshotControlPlayerId"])
        if unit["m_tag"] == 0:
            check(unit["m_targetUnitFlags"] == 175, "Target without a unit")
            return {kind + "/unseen/" + side}
        check(unit["m_targetUnitFlags"] == 111, "Another kind of target")
        found = {kind + "/" + self.world.describe(user, split(unit["m_tag"]), loop, unit["m_snapshotControlPlayerId"])}
        if len(self.places[loop, unit["m_tag"]]) > 1:
            found.add(kind + "/alive/" + side + "/several positions")
        return found

    def value(self, i):
        """Return the current form of the unit or the tag that a record names."""
        e, unit = self.source[i], target_unit(self.source[i])
        if unit is None:
            return widened(e[NAMED[e["_eventid"]][1]])
        check(unit["m_timer"] == 0, "Unexpected timer")
        owner = unit["m_snapshotControlPlayerId"]
        piloted = self.names[unit["m_snapshotUnitLink"]] == {"VehicleDragon"} and owner in self.world.players.values()
        return dict(unit, m_tag=widened(unit["m_tag"]), m_snapshotUnitLink=self.number(unit["m_snapshotUnitLink"]),
                    m_snapshotUpkeepPlayerId=11 + self.world.team[owner] if piloted else owner)

    def obstacle(self, i):
        """Return why the unit of a record cannot be written, or None."""
        e, unit = self.source[i], target_unit(self.source[i])
        if unit and self.number(unit["m_snapshotUnitLink"]) is None:
            return "type without a number"
        missing = {k for k in self.needs(i) if self.proof["situations"].get(k, (0, 0))[1] < FEWEST}
        if missing:
            return "situation without a current recording: " + min(missing)
        tag = split(unit["m_tag"] if unit else e[NAMED[e["_eventid"]][1]])
        return "soldier of the first wave" if tag in self.world.soldiers else \
            "hero with another revival time" if self.world.moved(tag, e["_gameloop"]) else None


def replay_selections(recording, rows, mapping):
    """Return the open selections as they must be written. Check that both streams always select the same units."""
    before, after, active, count = defaultdict(dict), defaultdict(dict), {}, 0
    for e, k in zip(recording.source, mapping, strict=True):
        if e["_eventid"] != 28:
            continue
        check(k is not None and e["m_controlGroupId"] == 10, "Selection left open")
        same = dict(rows[k]["m_delta"], m_removeMask=e["m_delta"]["m_removeMask"])
        check(rows[k] == dict(e, m_delta=same), "Another selection record")
        user, sides = e["_userid"]["m_userId"], []
        for bank, delta in ((before[user], e["m_delta"]), (after[user], rows[k]["m_delta"])):
            kept, listed = select(bank, dict(delta, m_addUnitTags=[])), []
            for group in delta["m_addSubgroups"]:
                tags = delta["m_addUnitTags"][len(listed):len(listed) + group["m_count"]]
                check(len(tags) == group["m_count"] and tags == sorted(tags), "Units outside their group")
                listed += tags
                kept |= set(tags)
                bank.update(dict.fromkeys(tags, (group["m_subgroupPriority"], group["m_unitLink"], group["m_intraSubgroupPriority"])))
            check(listed == delta["m_addUnitTags"], "Units outside the groups")
            for tag in set(bank) - kept:
                del bank[tag]
            groups = sorted(set(bank.values()), key=lambda g: (-g[0], g[1], -g[2]))
            added = [(g["m_subgroupPriority"], g["m_unitLink"], g["m_intraSubgroupPriority"]) for g in delta["m_addSubgroups"]]
            check(added == sorted(added, key=lambda g: (-g[0], g[1], -g[2])), "Groups in another order")
            check(0 <= delta["m_subgroupIndex"] < max(1, len(groups)), "Active group outside the selection")
            sides.append(groups[delta["m_subgroupIndex"]] if groups else None)
        check(after[user] == {widened(tag): (p, recording.proof["numbers"][recording.world.born[split(tag)]], n)
                              for tag, (p, _, n) in before[user].items()}, "Another selection")
        units = {group: {widened(tag) for tag, own in before[user].items() if own == group} for group in before[user].values()}
        check(sides[0] is None and sides[1] is None or units[sides[0]] ==
              {tag for tag, own in after[user].items() if own == sides[1]}, "Another active group")
        count += 1
    return count


def inspect(old, world, proof, case, more=()):
    """Raise unless the new rows are exactly those that follow from the recording. Return what was added and left open.

    `more` holds further pairs of an old and a current order descriptor."""
    recording, source, mapping, labels = Recording(old, world, proof), old["source"], old["mapping"], old["labels"]
    forms, wanted, pairs, fates, counts, left = defaultdict(set), {}, [], {}, Counter(), Counter()
    for i, k in enumerate(mapping):
        if k is not None and source[i]["_eventid"] == 27:
            forms[form(source[i])].add(form(old["rows"][k]))
    for before, after in more:
        forms[before].add(after)
    check(all(len(found) == 1 for found in forms.values()), "Two forms for one descriptor")

    def add(i, row, fate, what):
        wanted[i], fates[i] = row, fate
        counts[what] += 1

    def order(i, target, full, first):
        """Return the row of an open order, or the reason why it stays open."""
        e, last = source[i], source[full]
        if form(last) not in forms:
            return "ability without a translation"
        if e["m_sequence"] is None:
            return "order without a number"
        if first is not None and not (written(first[0]) and first[1] == form(last)):
            return "return to an open order"
        if e["_userid"]["m_userId"] not in picked:
            return "unknown selection"
        if world.moved(world.hero[world.players[e["_userid"]["m_userId"]]], e["_gameloop"]):
            return "sender with another revival time"
        where = i if target is None else target
        if target_unit(source[where]):
            why = recording.obstacle(where)
            if why:
                return why
            data = {"TargetUnit": recording.value(where)}
        elif target is not None:
            data = {"TargetPoint": source[target]["m_target"]}
        elif i == full:
            data = e["m_data"]
        else:
            data = stored[e["_userid"]["m_userId"]]
            if "TargetUnit" in data:
                return "stored target is a unit"
        accepted, = forms[form(last)]
        row = dict(json.loads(accepted), _gameloop=e["_gameloop"], _userid=e["_userid"], m_sequence=e["m_sequence"], m_data=data)
        ability = row["m_abil"] or dict(m_abilLink=None, m_abilCmdIndex=None)
        name = "/".join(map(str, (hex(row["m_cmdFlags"]), ability["m_abilLink"], ability["m_abilCmdIndex"], *data)))
        return row if proof["forms"].get(name, {}).get("recordings") else "form without a current recording"

    def written(i):
        return mapping[i] is not None or i in wanted or i in dict(pairs)

    pending, last_order, stored, first_use, current, picked = {}, {}, {}, {}, {}, set()
    for i, e in enumerate(source):
        user, kind = e["_userid"]["m_userId"], e["_eventid"]
        check(kind not in (25, 29, 102), "Unexpected reset, control group or join")
        if kind == 101:
            for state in (stored, last_order, current):
                state.pop(user, None)
            picked.discard(user)
        elif kind == 28:
            picked.add(user)
            if mapping[i] is None:
                add(i, case["rows"][case["mapping"][i]], "parent", "selections")  # compared by replay_selections
        elif kind in NAMED and mapping[i] is None:
            why = recording.obstacle(i)
            if why:
                left[NAMED[kind][0] + ": " + why] += 1
            else:
                add(i, dict(e, **{NAMED[kind][1]: recording.value(i)}), "parent", NAMED[kind][0] + "s")
        elif kind in (104, 105) and e["m_sequence"] is not None:
            pending[user] = i
        elif kind == 27 or kind == 103 and e["m_state"]:
            target = pending.pop(user, None)
            if kind == 27:
                last_order[user] = i
            key, full = (user, e["m_sequence"]), last_order[user]
            first = first_use.get(key)
            first_use.setdefault(key, (i, form(source[full])))
            current[user] = None
            if mapping[i] is not None:
                current[user] = old["rows"][mapping[i]]
            else:
                row = order(i, target, full, first)
                if isinstance(row, str):
                    left["order: " + row] += 1
                else:
                    current[user] = row
                    add(i if target is None else target, row, "parent" if kind == 27 else "order",
                        "full orders" if kind == 27 else "repeated orders")
                    if target is not None:
                        pairs.append((i, target))
                        fates[i] = "merged"
            if kind == 27 or target is not None:
                stored[user] = e["m_data"] if kind == 27 else {TARGETS[source[target]["_eventid"]]: source[target]["m_target"]}
        elif kind in (103, 104, 105):
            if kind != 103:
                stored[user] = {TARGETS[kind]: e["m_target"]}
            if current[user] is None or mapping[i] is not None or labels[i] == "no_target_object":
                continue
            check(current[user]["m_cmdFlags"] >> 19 & 1, "Later record of an order that is not held")
            why = recording.obstacle(i) if kind == 105 else None
            if why:
                left["later unit: " + why] += 1
                if labels[i] != "unit_target":
                    fates[i] = "unit_target"
                continue
            row = dict(e, m_sequence=current[user]["m_sequence"])
            add(i, dict(row, m_target=recording.value(i)) if kind == 105 else row, "follower", FOLLOWERS[kind])
    check(not pending, "Target without its order")
    check(wanted == case["extra"], "An added row is missing, unexplained or differs from the recording")
    check(sorted(pairs) == sorted(map(tuple, case["pairs"])), "Another target belongs to an order")
    check({i: after for i, _, after in case["changes"]} == fates, "Wrong fate")
    units = 0
    for i, k in enumerate(case["mapping"]):
        if k is not None and source[i]["_eventid"] != 28 and (target_unit(source[i]) or source[i]["_eventid"] in NAMED):
            e, row = source[i], case["rows"][k]
            check((target_unit(row) or row[NAMED[e["_eventid"]][1]]) == recording.value(i), "A unit differs from the recording")
            units += 1
    return dict(added=dict(sorted(counts.items())), left_open=dict(sorted(left.items())),
                selections_replayed=replay_selections(recording, case["rows"], case["mapping"]), unit_targets_compared=units)


def evidence(folder):
    read = {}
    for name, pin in (SITUATIONS, NUMBERS, FORMS):
        raw = (folder/name).read_bytes().replace(b"\r\n", b"\n")
        check((len(raw), digest(raw)) == pin, "Different evidence")
        read[name] = json.loads(raw)
    now = read[SITUATIONS[0]]["builds"]["98858"]
    numbers = {name: found["number"] for name, found in read[NUMBERS[0]]["derived"].items() if found}
    for name, seen in now["type_numbers"].items():
        check(name not in numbers, "A derived number is also recorded")
        numbers[name] = int(max(seen, key=seen.get))
    return dict(numbers=numbers, situations=now["situations"], forms=read[FORMS[0]]["order_shapes"])


def audit(source, projection, intervals, observations, result):
    old, raw = baseline(source, projection, BASE), result.read_bytes()
    pinned(source, 635140, SOURCE)
    codec, times = load_protocol(41810), intervals.read_bytes()
    check(digest(times) == INTERVALS, "Other revival times")
    with closing(MPQArchive(source)) as archive:
        tracker = list(codec.decode_replay_tracker_events(read_member(archive, "replay.tracker.events")))
        lobby = codec.decode_replay_initdata(read_member(archive, "replay.initData"))["m_syncLobbyState"]["m_lobbyState"]
    world = World(tracker, lobby["m_slots"], json.loads(times))
    check(len(world.soldiers) == 42 and len(world.hero) == 10, "Another match")
    case = read_checked(raw, old, BRANCH)
    found = inspect(old, world, evidence(observations), case)
    check(case["report"]["evidence"] == dict(added=found["added"], left_open=found["left_open"],
                                             references=[SITUATIONS[1][1], NUMBERS[1][1]]), "Different evidence")
    return dict(found, archive=record(raw), frames_checked_by_two_codecs=case["native_frames"],
                restored_frames=len(old["rows"]), restored_bytes=case["restored_bytes"],
                represented=case["report"]["represented"], unresolved=case["report"]["unresolved"],
                target_sync_values=0, native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("source", "projection", "intervals", "observations", "result"):
        cli.add_argument(name, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
