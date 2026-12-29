"""Write the orders, clicks and selections of TEN that earlier stages left open because of the unit they name.

Earlier stages left an order out if its unit had just died, was out of sight, had two positions in one tick, stood at an
unexpected height or had no known type number. Recordings of build 98858 contain all of these regularly, and
`unit_numbers_98858.py` supplies the numbers. This stage accepts a unit if current recordings contain the same situation.
It still leaves out what the new game is known to handle differently: soldiers of the first wave, whose tags must change,
and heroes that would still be dead or already be alive.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path

import role_controls_98858 as roles
from fire_records_98858 import NEW_HOLD, SHAPES, SHAPE_PIN, shape, source_descriptor
from input_revive_windows_98858 import inside, windows
from literal_inputs_98785 import SOURCE, check, digest
from offline_checkpoint_98858 import record
from role_inputs_98858 import widen
from sparse_extension_98858 import baseline, extend
from stored_targets_98858 import stored_targets
from target_situations_98858 import AXES, TAGS, UNSEEN, groups_of, relation, situation, unit_of

BASE = (10654638, "f3b0594d635e3e872b902fd08057cb5bfdb95f8bfc03d794d3b0ce5249e58e84")
SITUATIONS = ("target-situations-98858.json",
              (35401, "df95a4890f86914d92a3a57007e60c5dd4fdaf3b694b06687f46f8c903e3fb2c"))
NUMBERS = ("unit-numbers-98858.json",
           (1043, "60ef388cc154d19a23602d81782f17eb115068c1505144e6102b1e59883f48e2"))
BRANCH = "unit-orders-v1"
FORM = ("m_cmdFlags", "m_abil", "m_vector", "m_otherUnit", "m_unitGroup")
FEWEST = 3  # recordings that must contain a situation
FIRST_WAVE, SOLDIERS = range(691, 700), {"FootmanMinion", "RangedMinion", "WizardMinion"}
VEHICLE = "VehicleDragon"  # belongs to its pilot, but the new client also records the pilot's team


def evidence(folder):
    def read(name, pin):
        raw = (folder/name).read_bytes().replace(b"\r\n", b"\n")
        check((len(raw), digest(raw)) == pin, "Different evidence")
        return json.loads(raw)
    current, derived = read(*SITUATIONS)["builds"]["98858"], read(*NUMBERS)["derived"]
    numbers = {name: int(max(seen, key=seen.get)) for name, seen in current["type_numbers"].items()}
    check(numbers.keys().isdisjoint(derived), "Two sources for one number")
    numbers.update({name: found["number"] for name, found in derived.items() if found})
    return dict(numbers=numbers, situations={k for k, (_, games) in current["situations"].items() if games >= FEWEST},
                forms={k for k, seen in read(Path(SHAPES).name, SHAPE_PIN)["order_shapes"].items() if seen["recordings"]})


def number_table(old, states, numbers):
    """Translate TEN's type numbers through the type that each unit was born with."""
    names = defaultdict(set)
    for e in old["source"]:
        unit = unit_of(e)
        seen = [(unit["m_snapshotUnitLink"], [unit["m_tag"]] if unit["m_tag"] else [])] if unit else []
        if e["_eventid"] == 28:
            links = [group["m_unitLink"] for group in e["m_delta"]["m_addSubgroups"]]
            seen = zip(links, groups_of(e["m_delta"]), strict=True)
        for link, tags in seen:
            names[link].update(states[divmod(tag, 1 << 18)][0][1] for tag in tags)
    check(all(len(types) == 1 for types in names.values()), "One number for several types")
    table = {link: numbers.get(name) for link, (name,) in names.items()}
    def recorded(row):
        return [unit_of(row)["m_snapshotUnitLink"]] if unit_of(row) else [group["m_unitLink"] for group in row["m_delta"]["m_addSubgroups"]]
    for e, k in zip(old["source"], old["mapping"], strict=True):
        if k is not None and (unit_of(e) or e["_eventid"] == 28):  # groups can have changed places
            check(Counter(table[link] for link in recorded(e)) == Counter(recorded(old["rows"][k])),
                  "The type names contradict an earlier translation")
    return table, {link: name for link, (name,) in names.items()}


class Units:
    """Translate the units that recorded inputs name, or say why not."""

    def __init__(self, old, view, spans, proof):
        self.source, self.spans, self.known = old["source"], spans, proof["situations"]
        self.states, self.players = view["states"], view["players"]
        self.teams = {p: int(p > 5) for p in range(1, 11)} | {11: 0, 12: 1}
        self.numbers, self.names = number_table(old, self.states, proof["numbers"])
        self.first_wave = {tag for tag, seq in self.states.items() if seq[0][0] in FIRST_WAVE and seq[0][1] in SOLDIERS}
        self.places = defaultdict(set)
        for e in self.source:
            unit = unit_of(e)
            if unit and unit["m_tag"]:
                self.places[e["_gameloop"], unit["m_tag"]].add(tuple(unit["m_snapshotPoint"][k] for k in AXES))

    def situations(self, e):
        """Name everything that current recordings must contain."""
        player, unit = self.players[e["_userid"]["m_userId"]], unit_of(e)
        found = situation(e, self.teams, player, self.states, 18)
        if e["_eventid"] == 105 and e["m_sequence"] is not None:
            found = found.replace("update", "order")  # the target of a repeated order, which 98858 writes in full
        needed = {found}
        if unit and len(self.places[e["_gameloop"], unit["m_tag"]]) > 1:
            whose = relation(self.teams, player, unit["m_snapshotControlPlayerId"])
            needed.add("/".join([found.split("/")[0], "alive", whose, "several positions"]))
        return needed

    def tag(self, word, loop):
        tag = divmod(word, 1 << 18)
        if tag in self.first_wave:
            return None, "soldier of the first wave"
        if inside(self.spans.get(tag, ()), loop):
            return None, "hero with another revival time"
        return widen(word), None

    def translate(self, i):
        """Return the translated target, click or ping tag of a record, or None and the reason."""
        e, unit = self.source[i], unit_of(self.source[i])
        number = self.numbers[unit["m_snapshotUnitLink"]] if unit else True
        if number is None:
            return None, "type without a number"
        missing = self.situations(e) - self.known
        if missing:
            return None, "situation without a current recording: " + min(missing)
        if unit is None:
            return self.tag(e[TAGS[e["_eventid"]][1]], e["_gameloop"])
        owner = unit["m_snapshotControlPlayerId"]
        check(unit["m_timer"] == 0 and unit["m_snapshotUpkeepPlayerId"] == owner, "Unexpected timer or owner")
        if self.names[unit["m_snapshotUnitLink"]] == VEHICLE and 1 <= owner <= 10:
            owner = 11 + self.teams[owner]
        word, why = (0, None) if unit["m_targetUnitFlags"] == UNSEEN else self.tag(unit["m_tag"], e["_gameloop"])
        return why is None and dict(unit, m_tag=word, m_snapshotUnitLink=number, m_snapshotUpkeepPlayerId=owner) or None, why


def selections(old, numbers):
    """Translate the open selections.

    A selection lists its groups by falling priority, then by rising type number, and its units by group. The numbers of
    two types can stand in another order than before. Then both lists and the position of the active group change.
    """
    def groups(units, order):
        return sorted(set(units.values()), key=lambda g: (-g[1], order(g[0]), -g[2]))
    chosen, records = defaultdict(dict), {}
    for i, e in enumerate(old["source"]):
        if e["_eventid"] != 28:
            continue
        units, delta = chosen[e["_userid"]["m_userId"]], e["m_delta"]
        (kind, value), = delta["m_removeMask"].items()
        check(e["m_controlGroupId"] == 10 and kind in ("None", "Mask", "ZeroIndices"), "Unexpected selection")
        for n, tag in enumerate(sorted(units)):
            if kind == "Mask" and value[1] >> n & 1 or kind == "ZeroIndices" and n not in value:
                del units[tag]
        parts = [(group, tuple(group[k] for k in ("m_unitLink", "m_subgroupPriority", "m_intraSubgroupPriority")), tags)
                 for group, tags in zip(delta["m_addSubgroups"], groups_of(delta), strict=True)]
        for _, key, tags in parts:
            units.update(dict.fromkeys(tags, key))
        if old["mapping"][i] is None:
            active = groups(units, lambda link: link)[delta["m_subgroupIndex"]]
            parts.sort(key=lambda part: (-part[1][1], numbers[part[1][0]], -part[1][2]))
            records[i] = dict(e, m_delta=dict(
                delta, m_subgroupIndex=groups(units, numbers.get).index(active),
                m_addSubgroups=[dict(group, m_unitLink=numbers[key[0]]) for group, key, _ in parts],
                m_addUnitTags=[widen(tag) for _, _, tags in parts for tag in tags]))
    return records


def order_forms(old):
    """Return the translated form of every recorded order descriptor. It is the same for all players."""
    forms = {}
    for i, k in enumerate(old["mapping"]):
        if k is not None and old["source"][i]["_eventid"] == 27:
            row = {name: old["rows"][k][name] for name in FORM}
            check(forms.setdefault(source_descriptor(old["source"][i]), row) == row, "Two forms for one descriptor")
    return forms


class Orders:
    """Collect the new rows, their fates and the reasons for everything that stays open."""

    def __init__(self, old, view, history, proof):
        self.old, self.source, self.mapping = old, old["source"], old["mapping"]
        self.primary, self.spans = history
        self.units, self.forms, self.proof = Units(old, view, self.spans, proof), order_forms(old), proof
        self.stored = stored_targets(self.source)
        self.records, self.updates, self.merged, self.counts, self.open = {}, {}, {}, Counter(), Counter()

    def put(self, i, row, fate, what):
        self.records[i], self.updates[i] = row, fate
        self.counts[what] += 1

    def written(self, i):
        return self.mapping[i] is not None or i in self.records or i in self.merged

    def single(self):
        """Selections, clicks and pings."""
        for i, row in selections(self.old, self.units.numbers).items():
            self.put(i, row, "parent", "selections")
        for i, e in enumerate(self.source):
            if self.mapping[i] is None and e["_eventid"] in TAGS:
                kind, name = TAGS[e["_eventid"]]
                tag, why = self.units.translate(i)
                if why:
                    self.open[kind + ": " + why] += 1
                else:
                    self.put(i, dict(e, **{name: tag}), "parent", kind + "s")

    def target(self, issue, paired):
        """Return the translated target of a command, or None and the reason."""
        e = self.source[issue if paired is None else paired]
        if unit_of(e):
            unit, why = self.units.translate(issue if paired is None else paired)
            return {"TargetUnit": unit}, why
        if e["_eventid"] != 103:
            return e["m_data"] if e["_eventid"] == 27 else {"TargetPoint": e["m_target"]}, None
        kind, value = self.stored[issue]
        return {kind: value}, "stored target is a unit" if kind == "TargetUnit" else None

    def order(self, issue, template, paired, pick, number, before):
        """Return the row of one open command, or None and the reason."""
        e, form = self.source[issue], self.forms.get(source_descriptor(self.source[template]))
        player = self.units.players[e["_userid"]["m_userId"]]
        if form is None:
            return None, "ability without a translation"
        if number is None:
            return None, "order without a number"
        if before is not None and not (self.written(before[0]) and before[1] == source_descriptor(self.source[template])):
            return None, "return to an open order"
        if pick is None or not self.written(pick):
            return None, "unknown selection"
        if inside(self.spans.get(self.primary[player], ()), e["_gameloop"]):
            return None, "sender with another revival time"
        data, why = self.target(issue, paired)
        row = dict(self.source[template], **form, _gameloop=e["_gameloop"], _userid=e["_userid"], m_sequence=number, m_data=data)
        if why is None and shape(row) not in self.proof["forms"]:
            why = "form without a current recording"
        return row, why

    def follow(self, followers, number, hold):
        for j in followers:
            e = self.source[j]
            if self.mapping[j] is not None or self.old["labels"][j] == "no_target_object":
                continue
            check(e["m_sequence"] is None and hold and (e["_eventid"] != 103 or e["m_state"] == 0), "Unexpected later record")
            row, what = dict(e, m_sequence=number), {103: "releases", 104: "later points", 105: "later units"}[e["_eventid"]]
            if e["_eventid"] == 105:
                row["m_target"], why = self.units.translate(j)
                if why:
                    self.open["later unit: " + why] += 1
                    if self.old["labels"][j] != "unit_target":
                        self.updates[j] = "unit_target"
                    continue
            self.put(j, row, "follower", what)

    def commands(self):
        first = {}
        for issue, template, _, paired, pick, number, followers, why in self.old["ledger"]["commands"]:
            e = self.source[issue]
            key = e["_userid"]["m_userId"], number
            before = first.setdefault(key, (issue, source_descriptor(self.source[template]))) if number is not None else None
            if why is None:
                self.follow(followers, number, bool(self.old["rows"][self.mapping[issue]]["m_cmdFlags"] & NEW_HOLD))
                continue
            row, why = self.order(issue, template, paired, pick, number, None if before is None or before[0] == issue else before)
            if why:
                self.open["order: " + why] += 1
                continue
            hold = bool(row["m_cmdFlags"] & NEW_HOLD)
            check(e["_eventid"] == 27 if issue == template else e["m_state"] == 1 + hold, "Unexpected kind of order")
            if paired is None:
                self.put(issue, row, "parent" if issue == template else "order", "full orders" if issue == template else "repeated orders")
            else:
                self.put(paired, row, "order", "repeated orders")
                self.updates[issue], self.merged[issue] = "merged", paired
            self.follow(followers, number, hold)


def additions(old, view, history, proof, soldiers, forms=()):
    """Add everything that qualifies. A later stage can supply the current form of further order descriptors."""
    orders = Orders(old, view, history, proof)
    orders.forms.update(forms)
    check(len(orders.units.first_wave) == soldiers, "Different first wave")
    orders.single()
    orders.commands()
    return orders.records, orders.updates, orders.merged, dict(added=dict(sorted(orders.counts.items())),
                                                               left_open=dict(sorted(orders.open.items())))


def build(source, projection, intervals, observations):
    old = baseline(source, projection, BASE)
    history = windows(source, intervals)[3:]
    records, updates, merged, info = additions(old, roles.collect(source, SOURCE), history, evidence(observations), 42)
    return extend(old, records, updates, merged, BRANCH, dict(info, references=[SITUATIONS[1][1], NUMBERS[1][1]]))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("source", "projection", "intervals", "observations", "output"):
        cli.add_argument(name, type=Path)
    args = vars(cli.parse_args())
    output = args.pop("output")
    check(not output.exists(), "Use a fresh private destination")
    raw, receipt = build(**args)
    with output.open("xb") as stream:
        stream.write(raw)
    print(json.dumps(dict(receipt, archive=record(raw)), indent=2, sort_keys=True))
