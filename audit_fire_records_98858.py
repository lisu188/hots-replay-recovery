"""Audit the converted fire records from the output back to the original recording.

The producer walks forward and builds orders. This audit starts at every output row, rebuilds the one or two
original records behind it and compares them with the recording. It looks up each record's command by searching
backwards, checks every descriptor, selection and order shape on its own, and reads each command's life as text.
"""
from argparse import ArgumentParser
from bisect import bisect_left
from collections import Counter, defaultdict
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile

from fire_records_98858 import PARENTS, SHAPE_PIN
from first_sync_game import game
from literal_inputs_98785 import SOURCE, check, digest, native_row
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol

LIFE = re.compile(r"(?:H[PU]*C?|o)+")
OLD_KIND, NEW_KIND = {"TargetPoint": 104, "TargetUnit": 105}, {104: "P", 105: "U", 103: "C"}


def bare(row):
    return {k: v for k, v in row.items() if k != "_bits"}


def descriptor(row):
    return json.dumps([row["m_cmdFlags"], row["m_abil"], row["m_otherUnit"], row["m_unitGroup"]], sort_keys=True)


def old_unit(unit, links, pilot_pair=None):
    """Restore the tag and type. Only a measured active vehicle may also have changed upkeep."""
    index, generation = unit["m_tag"] >> 22, unit["m_tag"] & 0x3FFFFF
    check(generation < 1 << 18, "Generation does not fit the original tag")
    original = dict(unit, m_tag=index << 18 | generation, m_snapshotUnitLink=links[unit["m_snapshotUnitLink"]])
    if pilot_pair is not None:
        driver, side = pilot_pair
        check(unit["m_snapshotUnitLink"] == 29 and original["m_snapshotUnitLink"] == 67 and
              1 <= driver <= 10 and side in (11, 12) and
              (unit["m_snapshotControlPlayerId"], unit["m_snapshotUpkeepPlayerId"]) == (driver, side),
              "Incorrect Dragon Knight pilot or team")
        original["m_snapshotUpkeepPlayerId"] = driver
    return original


def unit_of(row):
    return row["m_target"] if row["_eventid"] == 105 else row["m_data"].get("TargetUnit") if row["_eventid"] == 27 else None


def links_from_parent(source, parent, detached, pilots=None):
    """Collect the type link pairs of the parent's complete rows and detached targets. They must be one-to-one."""
    forward, backward = {}, {}
    pairs = [(unit_of(source[i]), unit_of(row)) for i, row in parent.items() if unit_of(row) is not None]
    for old, new in pairs + [(source[i]["m_target"], unit) for i, unit in detached.items()]:
        a, b = old["m_snapshotUnitLink"], new["m_snapshotUnitLink"]
        check(forward.setdefault(a, b) == b and backward.setdefault(b, a) == a, "Type links are not one-to-one")
    for i, unit in detached.items():
        check(old_unit(unit, backward, (pilots or {}).get(i)) == source[i]["m_target"],
              "Detached target does not restore its record")
    return backward


def position_conflicts(source):
    """Derive conflicting ordinals without using the producer's exclusion list."""
    positions, keys = defaultdict(set), {}
    for i, row in enumerate(source):
        unit = unit_of(row)
        if unit is not None:
            keys[i] = row["_gameloop"], unit["m_tag"]
            positions[keys[i]].add(tuple(unit["m_snapshotPoint"][axis] for axis in "xyz"))
    return {i for i, key in keys.items() if len(positions[key]) > 1}


def recorded_shape(flags, ability, target, witnessed):
    """Do current recordings contain an order with these flags, this ability and this kind of target?"""
    name = "%s/%s/%s/%s" % (hex(flags), ability and ability["m_abilLink"], ability and ability["m_abilCmdIndex"], target)
    return witnessed.get(name, {}).get("recordings", 0) > 0


def inspect(source, parent, rows, mapping, names, fate, links, witnessed, eligible, pilots=None):
    check(len(mapping) == len(fate) == len(source), "Incomplete accounting")
    check(all(type(k) is int and 0 <= k < len(rows) or k is None for k in mapping), "Bad destination")
    check(all(mapping[i] is not None for i in parent), "Missing parent input")
    check(len(set(names)) == len(names) and all(type(n) is int and 0 <= n < len(names) for n in fate),
          "Malformed fate index")
    behind = defaultdict(list)
    for i, k in enumerate(mapping):
        if k is not None:
            behind[k].append(i)
    check(sorted(behind) == list(range(len(rows))), "Output row without a source")
    starts, orders, picks = defaultdict(list), defaultdict(list), defaultdict(list)
    for i, e in enumerate(source):
        user, kind = e["_userid"]["m_userId"], e["_eventid"]
        if kind == 27 or kind == 103 and e["m_state"]:
            starts[user].append(i)
        if kind == 27:
            orders[user].append(i)
        if kind == 28 and e["m_controlGroupId"] == 10:
            picks[user].append(i)
        check(kind not in (25, 29, 102), "Unexpected reset or control group record")

    def before(table, user, i):
        at = bisect_left(table[user], i)
        check(at > 0, "No earlier record")
        return table[user][at - 1]

    def selected(user, i):
        """Is every selection that this user's current selection depends on present in the stream?"""
        chain = [before(picks, user, i)]
        while (source[chain[-1]]["m_delta"]["m_removeMask"] != {"ZeroIndices": []}
               and chain[-1] != picks[user][0]):
            chain.append(before(picks, user, chain[-1]))
        return all(n in parent for n in chain)

    accepted = defaultdict(set)
    for i, row in parent.items():
        if row["_eventid"] == 27:
            accepted[row["_userid"]["m_userId"], descriptor(source[i])].add(
                json.dumps([row[k] for k in ("m_cmdFlags", "m_abil", "m_otherUnit", "m_unitGroup", "m_vector")], sort_keys=True))
    check(all(len(v) == 1 for v in accepted.values()), "Ambiguous parent translation")
    counts, previous = Counter(), -1
    for k, row in enumerate(rows):
        group = behind[k]
        first = group[0]
        check(first > previous, "Output order differs from the recording")
        previous = first
        e, user = source[first], row["_userid"]["m_userId"]
        check(all((source[i]["_gameloop"], source[i]["_userid"]) == (row["_gameloop"], row["_userid"]) for i in group),
              "Changed tick or sender")
        if e["_eventid"] == 105:
            check(first in eligible and unit_of(row) == eligible[first], "Unit field absent, excluded or changed")
        if first in parent:
            check(len(group) == 1 and row == parent[first] and names[fate[first]] == "parent", "Changed parent row")
            counts["parent"] += 1
            continue
        kind = row["_eventid"]
        if kind == 27:
            last = before(orders, user, first)
            state = 1 + (source[last]["m_cmdFlags"] >> 20 & 1)
            data, = row["m_data"].items()
            record = {"_event": "NNet.Game.SCommandManagerStateEvent", "_eventid": 103, "_gameloop": row["_gameloop"],
                      "_userid": row["_userid"], "m_state": state, "m_sequence": row["m_sequence"]}
            rebuilt = [record]
            if data[0] != "None":
                target = old_unit(data[1], links, (pilots or {}).get(first)) if data[0] == "TargetUnit" else data[1]
                number = OLD_KIND[data[0]]
                rebuilt.insert(0, {"_event": source[first]["_event"], "_eventid": number, "_gameloop": row["_gameloop"],
                                   "_userid": row["_userid"], "m_sequence": row["m_sequence"], "m_target": target})
                check(group == [first, first + 1], "Target and fire record are not adjacent")
            else:
                check(next(iter(source[last]["m_data"])) == "None", "Dropped a recorded target")
            check([source[i] for i in group] == rebuilt, "Order does not restore its records")
            check([names[fate[i]] for i in group] == ["order", "merged"][:len(group)], "Wrong fate of an order")
            form = json.dumps([row[k] for k in ("m_cmdFlags", "m_abil", "m_otherUnit", "m_unitGroup", "m_vector")], sort_keys=True)
            check(accepted.get((user, descriptor(source[last]))) == {form}, "Descriptor without an accepted order")
            check(selected(user, group[-1]), "Order after an unconverted selection")
            check(recorded_shape(row["m_cmdFlags"], row["m_abil"], data[0], witnessed), "Order shape without a current recording")
            counts["order", "fire_once" if state == 1 else "fire_many", data[0]] += 1
        else:
            check(len(group) == 1 and names[fate[first]] == "follower", "Wrong fate of a follower")
            issue = before(starts, user, first)
            check(source[issue]["m_sequence"] == row["m_sequence"] and mapping[issue] is not None, "Follower of another command")
            old = dict(row, m_sequence=None)
            if kind == 105:
                old["m_target"] = old_unit(row["m_target"], links, (pilots or {}).get(first))
            check(old == e, "Follower does not restore its record")
            counts["follower", kind] += 1
    def true_reason(i, name):
        """Does the reason hold that keeps this record out of the stream?"""
        e = source[i]
        user, kind = e["_userid"]["m_userId"], e["_eventid"]
        if kind not in (27, 103, 104, 105):
            return name == "not_a_command"
        if kind == 27:
            return name == "command_withheld"
        paired = kind != 103 and e["m_sequence"] is not None
        if not paired and (kind != 103 or not e["m_state"]):
            issue = before(starts, user, i)
            return (mapping[issue] is None if name == "command_withheld" else
                    name == "unit_target" and kind == 105 and i not in eligible and mapping[issue] is not None)
        issue = i + 1 if paired else i
        behind_it = source[issue - 1]
        target = behind_it if (behind_it["_eventid"] in (104, 105) and behind_it["_userid"] == e["_userid"]
                               and behind_it["m_sequence"] is not None) else None
        last = source[before(orders, user, issue)]
        form = accepted.get((user, descriptor(last)))
        kept = next(iter(last["m_data"]))
        wanted = kept if target is None else {v: k for k, v in OLD_KIND.items()}[target["_eventid"]]
        facts = dict(no_sequence=source[issue]["m_sequence"] is None, descriptor=form is None,
                     selection=not selected(user, issue), target_omitted=target is None and kept != "None",
                     unit_target=wanted == "TargetUnit" and target is not None and issue - 1 not in eligible)
        if name == "order_shape":
            flags, ability, *_ = json.loads(next(iter(form))) if form else (0, None)
            return form is not None and not recorded_shape(flags, ability, wanted, witnessed)
        return fate[i] == fate[issue] and facts.get(name, False)

    for i, k in enumerate(mapping):
        check(k is not None or names[fate[i]] == "no_target_object" or true_reason(i, names[fate[i]]),
              "Record withheld for a reason that does not hold")
    life = defaultdict(str)
    held = {}
    for row in rows:
        user, kind = row["_userid"]["m_userId"], row["_eventid"]
        if kind == 27:
            held = row["m_cmdFlags"] >> 19 & 1
            life[user, row["m_sequence"]] += "H" if held else "o"
        elif kind in NEW_KIND:
            check(kind != 103 or row["m_state"] == 0, "Fire state in the converted stream")
            life[user, row["m_sequence"]] += NEW_KIND[kind]
    check(all(LIFE.fullmatch(v) for v in life.values()), "Impossible command life")
    totals = Counter(names[v] for v in fate)
    check(sum(totals[k] for k in ("parent", "order", "merged", "follower")) == sum(v is not None for v in mapping),
          "Fates and destinations disagree")
    check(all((names[v] in ("parent", "order", "merged", "follower")) == (k is not None) for v, k in zip(fate, mapping)),
          "Fate disagrees with a destination")
    for i, v in enumerate(fate):
        if names[v] == "no_target_object":
            issue = before(starts, source[i]["_userid"]["m_userId"], i)
            check(mapping[issue] is not None and not rows[mapping[issue]]["m_cmdFlags"] >> 19 & 1
                  and source[i]["_eventid"] == 103, "Release dropped although its command is held")
    return dict(output_rows=len(rows), source_rows_with_destination=sum(v is not None for v in mapping),
                rebuilt={"/".join(map(str, k)) if isinstance(k, tuple) else k: n for k, n in sorted(counts.items(), key=str)},
                fates=dict(sorted(totals.items())), keys=len(life), keys_never_released=sum(
                    v.rsplit("H", 1)[-1].find("C") < 0 and "H" in v for v in life.values()),
                keys_with_several_orders=sum(v.count("H") + v.count("o") > 1 for v in life.values()))


def load(source_path, archive, evidence):
    from heroprotocol.decoders import BitPackedDecoder
    with ZipFile(archive) as z:
        report = json.loads(z.read("fire-records.json"))
        check(len(z.namelist()) == len(set(z.namelist())) and
              set(z.namelist()) == set(report["files"]) | {"fire-records.json"} and z.testzip() is None,
              "Unexpected member")
        files = {name: z.read(name) for name in report["files"]}
    check(all((len(v), digest(v)) == (report["files"][k]["bytes"], report["files"][k]["sha256"]) for k, v in files.items()),
          "Changed member")
    count = report["parent_inputs"]
    check(set(files) == {"baseline-%d.zip" % count, "game-inputs.bin", "source-to-output.json",
                         "source-fate.json"}, "Unexpected declared member")
    base = files["baseline-%d.zip" % count]
    check((len(base), digest(base)) == PARENTS[count][:2], "Different parent")
    p, (old, raw) = target_protocol(), game(source_path, SOURCE, 41810)
    source = [bare(e) for e in old.decode_replay_game_events(raw)]
    with ZipFile(BytesIO(base)) as z:
        index, wire = json.loads(z.read("game/source-ordinals.json")), z.read("game/sparse-game-inputs.bin")
        payload = z.read("game/unit-targets/fields.bin")
        places = [json.loads(line) for line in z.read("game/unit-targets/source-index.jsonl").splitlines()]
        excluded = json.loads(z.read("game/unit-targets/receipt.json"))["prior_position_conflicts"]
    kind = p.typeinfos[p.game_event_types[105][0]][1][0][1][1]
    detached = {v["ordinal"]: BitPackedDecoder(payload[v["offset"]:v["offset"] + 20], p.typeinfos).instance(kind)
                for v in places}
    check(digest(wire) == PARENTS[count][2], "Different parent stream")
    parent = {i: bare(row) for (i, _, _), row in zip(index, p.decode_replay_game_events(wire), strict=True)}
    stream = files["game-inputs.bin"]
    rows = [bare(row) for row in p.decode_replay_game_events(stream)]
    expected = [native_row(r, rows[i-1]["_gameloop"] if i else 0, p) for i, r in enumerate(rows)]
    check(native_encode(expected) == stream and all(f.event == row for f, row in
          zip(iter_game_events(stream), expected, strict=True)), "Independent input codec mismatch")
    fates = json.loads(files["source-fate.json"])
    conflicts = position_conflicts(source)
    check(len(detached) == len(places) and sorted(conflicts.intersection(detached)) == excluded and
          len(excluded) == report.get("excluded_position_conflicts", len(excluded)),
          "Position conflict list differs from recorded snapshots")
    eligible = {i: unit for i, unit in detached.items() if i not in conflicts}
    proof = evidence.read_bytes().replace(b"\r\n", b"\n")
    check((len(proof), digest(proof)) == SHAPE_PIN, "Wrong reference recordings")
    witnessed = json.loads(proof)["order_shapes"]
    return dict(source=source, parent=parent, rows=rows, mapping=json.loads(files["source-to-output.json"]),
                names=fates["names"], fate=fates["rows"], links=links_from_parent(source, parent, detached),
                witnessed=witnessed, eligible=eligible), report


def mutations(case):
    """Yield named single changes that the audit has to refuse."""
    rows, mapping = case["rows"], case["mapping"]
    orders = {i: k for i, k in enumerate(mapping) if k is not None and i not in case["parent"]}
    new = [k for k in dict.fromkeys(orders.values()) if rows[k]["_eventid"] == 27]
    point = next(k for k in new if "TargetPoint" in rows[k]["m_data"])
    unit = next(k for k in new if "TargetUnit" in rows[k]["m_data"])
    child = next(k for k in orders.values() if rows[k]["_eventid"] == 104)
    close = next(k for k in orders.values() if rows[k]["_eventid"] == 103)
    child_unit = next(k for k in orders.values() if rows[k]["_eventid"] == 105)

    def edit(k, change):
        copy = dict(case, rows=list(rows))
        copy["rows"][k] = deepcopy(rows[k])
        change(copy["rows"][k])
        return copy

    def put(row, *path, value):
        for key in path[:-1]:
            row = row[key]
        row[path[-1]] = value(row[path[-1]])

    up = lambda v: v + 1
    for label, destination in (("unit order", unit), ("unit follower", child_unit)):
        index = mapping.index(destination)
        subset = dict(case["eligible"])
        del subset[index]
        yield label + " without approved field", dict(case, eligible=subset)
        subset = dict(case["eligible"])
        subset[index] = dict(subset[index], m_timer=subset[index]["m_timer"] + 1)
        yield label + " with changed field", dict(case, eligible=subset)
    yield "order sequence", edit(point, lambda r: put(r, "m_sequence", value=up))
    yield "order flags", edit(point, lambda r: put(r, "m_cmdFlags", value=lambda v: v ^ 1 << 19))
    yield "order point", edit(point, lambda r: put(r, "m_data", "TargetPoint", "x", value=up))
    yield "order tick", edit(point, lambda r: put(r, "_gameloop", value=up))
    yield "order sender", edit(point, lambda r: r.update(_userid={"m_userId": r["_userid"]["m_userId"] + 1}))
    yield "order unit tag", edit(unit, lambda r: put(r, "m_data", "TargetUnit", "m_tag", value=up))
    yield "order unit position", edit(unit, lambda r: put(r, "m_data", "TargetUnit", "m_snapshotPoint", "y", value=up))
    yield "order without target", edit(point, lambda r: r.update(m_data={"None": None}))
    yield "update sequence", edit(child, lambda r: put(r, "m_sequence", value=up))
    yield "update point", edit(child, lambda r: put(r, "m_target", "z", value=up))
    yield "unit update link", edit(child_unit, lambda r: put(r, "m_target", "m_snapshotUnitLink", value=lambda v: next(
        x for x in case["links"] if x != v)))
    yield "release sequence", edit(close, lambda r: put(r, "m_sequence", value=up))
    yield "release state", edit(close, lambda r: r.update(m_state=1))
    drop = dict(case, rows=[r for k, r in enumerate(rows) if k != child])
    yield "missing row", drop
    swap = list(mapping)
    a, b = [i for i, k in orders.items() if rows[k]["_eventid"] == 104][:2]
    swap[a], swap[b] = swap[b], swap[a]
    yield "exchanged destinations", dict(case, mapping=swap)
    fate = list(case["fate"])
    fate[next(iter(orders))] = case["names"].index("descriptor")
    yield "false fate", dict(case, fate=fate)
    yield "no current shapes", dict(case, witnessed={})
    parent = dict(case["parent"])
    gone = next(i for i, r in parent.items() if r["_eventid"] == 28)
    del parent[gone]
    yield "unconverted selection", dict(case, parent=parent)


def audit(source_path, archive, evidence):
    case, report = load(source_path, archive, evidence)
    result = inspect(**case)
    conflicts = position_conflicts(case["source"])
    check(report["format"] == "fire-records-98858-v2" and report["source"] == SOURCE and
          report["build"] == 98858 and report["order_evidence_sha256"] == SHAPE_PIN[1] and
          report["source_rows"] == len(case["source"]) and report["eligible_unit_fields"] == len(case["eligible"]) and
          report["verified_target_sync_records"] == 0 and
          report["original_sync_records_preserved"] == 308 and report["native_playback_verified"] is False,
          "Wrong conversion boundaries")
    check(result["fates"].get("parent") == report["parent_inputs"] == len(case["parent"]) and
          result["fates"].get("no_target_object", 0) == report["source_rows_without_target_object"] and
          result["source_rows_with_destination"] + report["source_rows_without_target_object"] +
          report["source_rows_withheld"] == len(case["source"]), "Report coverage")
    check(result["output_rows"] == report["output_rows"] and
          result["source_rows_with_destination"] == report["source_rows_with_destination"] and
          result["fates"] == report["fate"], "Report differs")
    refused = []
    for name, changed in mutations(case):
        try:
            inspect(**changed)
        except (ValueError, KeyError, IndexError):
            refused.append(name)
        else:
            raise ValueError("Audit accepted a changed file: " + name)
    data = archive.read_bytes()
    return dict(format="fire-records-audit-98858-v2", source=SOURCE, archive=dict(bytes=len(data), sha256=digest(data)),
                excluded_position_conflicts=report["excluded_position_conflicts"], eligible_unit_fields=len(case["eligible"]),
                earlier_full_orders_with_position_disagreements=len(conflicts.intersection(case["parent"])),
                parent_inputs=report["parent_inputs"], native_codec_rows=len(case["rows"]),
                **result, refused_changes=refused,
                original_sync_records_preserved=308, verified_target_sync_records=0, native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    cli.add_argument("source", type=Path)
    cli.add_argument("archive", type=Path)
    cli.add_argument("--evidence", type=Path,
                     default=Path(__file__).with_name("observations")/"fire-record-evidence-98858.json")
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    text = json.dumps(audit(args.source, args.archive, args.evidence), indent=2) + "\n"
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
    print(text, end="")
