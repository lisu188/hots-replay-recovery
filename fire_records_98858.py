"""Write TEN's short fire records as the full orders that build 98858 records.

Build 41810 stored a command whose descriptor had not changed as a manager record: state 1 (e_fireOnce)
or 2 (e_fireMany) with its own sequence number, preceded by a target update when the target had moved.
Current recordings contain a complete event 27 for every such command. The full order therefore takes the
last recorded descriptor in its accepted current form, the recorded sequence number and the recorded target.
Later records without a sequence number belong to the user's current command and receive its number.

Nothing is guessed: a command stays out when its descriptor, target, selection or current order shape
is not established, and every source ordinal is accounted for.
"""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass, field
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from encoders import encode_game_events
from first_sync_game import game
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from unit_target_fields_98858 import TargetField

ROWS = 104257
# Accepted parents: projected inputs -> archive length and digest, digest of its sparse stream.
PARENTS = {
    28414: (4188447, "9e29ea78a61bd4bc97c716fcf74116fb244610eeaec63aff81a8e3dec76b285a",
            "85e43f21f3cbb39a1092de8f505fe48d48a9314111b885755d358b9c8c01c703"),
    27595: (4179570, "f7cb2f097426ef0f92474ef307ed67275a489d27574f72052f9d6198486536a0",
            "2c546788fb223cd4a30cb4be28318de7d1b23d49287f2de72b8457a584cd4abc"),
    27470: (4136787, "5ac4f5bae0e0a9b400cb164e69b508103e05d7cefa4a861ba8a693ec5042f146",
            "cc43479feed90550089b2ed47a3e505435b6cdf741d4a3b899f23ff97017419c"),
}
SHAPES = "observations/fire-record-evidence-98858.json"
SHAPE_PIN = (6272, "fda02c9a0ee3a314b5ed8ec86d79ec87305b189deee8989a1e02544873ea9d7f")
OLD_HOLD, NEW_HOLD = 1 << 20, 1 << 19
ORDER, STATE, POINT, UNIT, SELECT = 27, 103, 104, 105, 28
FAMILY = (ORDER, STATE, POINT, UNIT)
BOUNDARIES = (25, 101, 102)  # manager reset, leave, join
CLEARED = {"ZeroIndices": []}

# Fate of every source ordinal.
PARENT, FULL_ORDER, MERGED, FOLLOWER, NO_OBJECT = "parent", "order", "merged", "follower", "no_target_object"
WITHHELD = ("no_sequence", "descriptor", "selection", "target_omitted", "unit_target", "order_shape",
            "command_withheld", "not_a_command")


@dataclass
class Command:
    """One command of one user: a full order or a fire record, with the records that refer to it."""
    user: int
    issue: int
    template: int
    key: int | None
    hold: bool
    target: int | None = None
    followers: list = field(default_factory=list)
    released: bool = False


def commands(events):
    """Split the source into commands with one current command per user. Refuse anything outside that grammar."""
    current, pending, template, found = {}, {}, {}, []
    for i, e in enumerate(events):
        user, kind = e["_userid"]["m_userId"], e["_eventid"]
        if kind in BOUNDARIES:
            check(user not in pending, "Target update without its fire record")
            current.pop(user, None)
            template.pop(user, None)
            continue
        if kind not in FAMILY:
            continue
        if kind in (POINT, UNIT) and e["m_sequence"] is not None:
            check(user not in pending, "Two target updates for one fire record")
            pending[user] = i
            continue
        if kind == ORDER or kind == STATE and e["m_state"]:
            prior = pending.pop(user, None)
            if kind == ORDER:
                check(prior is None, "Target update without its fire record")
                template[user] = i
            else:
                check(user in template, "Fire record without an earlier order")
                near = events[i - 1] if i else e
                check(e["m_sequence"] is not None or near["_eventid"] not in (POINT, UNIT) or
                      (near["_userid"], near["_gameloop"]) != (e["_userid"], e["_gameloop"]),
                      "Target update could belong to either command")
                check(e["m_state"] == 1 + bool(events[template[user]]["m_cmdFlags"] & OLD_HOLD),
                      "Fire state differs from the last recorded descriptor")
                check(prior is None or events[prior]["_gameloop"] == e["_gameloop"]
                      and events[prior]["m_sequence"] == e["m_sequence"], "Unrelated target update")
            row = Command(user, i, template[user], e["m_sequence"],
                          bool(events[template[user]]["m_cmdFlags"] & OLD_HOLD), prior)
            current[user] = row
            found.append(row)
            continue
        check(user not in pending, "Target update without its fire record")
        check(e["m_sequence"] is None, "Release with its own sequence number")
        row = current.get(user)
        check(row is not None and row.hold and not row.released, "Record without a held current command")
        row.followers.append(i)
        row.released = kind == STATE
    check(not pending, "Target update without its fire record")
    return found


def selections(events, represented):
    """Return, per ordinal, whether the user's active selection is completely present in the converted stream."""
    ready, state = [], {}
    for i, e in enumerate(events):
        user = e["_userid"]["m_userId"]
        if e["_eventid"] == 29 or e["_eventid"] == SELECT and e["m_controlGroupId"] != 10:
            state[user] = False
        elif e["_eventid"] == SELECT:
            complete = user not in state or e["m_delta"]["m_removeMask"] == CLEARED
            state[user] = i in represented and (complete or state[user])
        ready.append(state.get(user, False))
    return ready


def source_descriptor(e):
    return json.dumps([e[k] for k in ("m_cmdFlags", "m_abil", "m_otherUnit", "m_unitGroup")], sort_keys=True)


def translations(events, parent):
    """Collect each user's accepted current descriptor. Two forms of one source descriptor are an error."""
    table = {}
    for i, row in parent.items():
        if row["_eventid"] != ORDER:
            continue
        key = row["_userid"]["m_userId"], source_descriptor(events[i])
        form = {k: row[k] for k in ("m_cmdFlags", "m_abil", "m_vector", "m_otherUnit", "m_unitGroup")}
        check(table.setdefault(key, form) == form, "Ambiguous descriptor translation")
    return table


def shape(row):
    ability = row["m_abil"]
    kind, = row["m_data"]
    return "/".join(map(str, (hex(row["m_cmdFlags"]), ability and ability["m_abilLink"],
                              ability and ability["m_abilCmdIndex"], kind)))


def convert(events, parent, units, witnessed):
    """Return new target rows by source ordinal and the fate and output ordinal of every source ordinal."""
    ready = selections(events, parent)
    forms = translations(events, parent)
    template_row = next(row for row in parent.values() if row["_eventid"] == ORDER)
    added, fate, home = {}, {i: PARENT for i in parent}, {i: i for i in parent}
    used = Counter()

    def order(c):
        """Build the complete order for one fire record, or name the reason it stays out."""
        e, last = events[c.issue], events[c.template]
        if c.key is None:
            return "no_sequence"
        form = forms.get((c.user, source_descriptor(last)))
        if form is None:
            return "descriptor"
        if not ready[c.issue]:
            return "selection"
        if c.target is None:
            if next(iter(last["m_data"])) != "None":
                return "target_omitted"
            data = {"None": None}
        elif events[c.target]["_eventid"] == POINT:
            data = {"TargetPoint": dict(events[c.target]["m_target"])}
        elif c.target in units:
            data = {"TargetUnit": units[c.target]}
        else:
            return "unit_target"
        row = dict(template_row, **form, _gameloop=e["_gameloop"], _userid=e["_userid"],
                   m_sequence=c.key, m_data=data)
        if witnessed.get(shape(row), 0) < 1:
            return "order_shape"
        used[shape(row)] += 1
        return row

    for c in commands(events):
        if c.issue == c.template:
            row = parent.get(c.issue)
            if row is None:
                fate[c.issue] = "command_withheld"
        else:
            check(c.issue not in parent and c.target not in parent, "Parent already contains a fire record")
            row = order(c)
            where = c.issue if c.target is None else c.target
            if isinstance(row, str):
                fate[c.issue] = row
                if c.target is not None:
                    fate[c.target] = row
                row = None
            else:
                added[where] = row
                fate[where], home[where] = FULL_ORDER, where
                if where != c.issue:
                    fate[c.issue], home[c.issue] = MERGED, where
        for n in c.followers:
            if n in parent:
                check(row is not None and parent[n]["m_sequence"] == c.key, "Parent assigns another command")
            elif row is None:
                fate[n] = "command_withheld"
            elif not row["m_cmdFlags"] & NEW_HOLD:
                fate[n] = NO_OBJECT
            elif events[n]["_eventid"] == UNIT and n not in units:
                fate[n] = "unit_target"
            else:
                new = dict(events[n], m_sequence=c.key)
                if new["_eventid"] == UNIT:
                    new["m_target"] = units[n]
                added[n] = new
                fate[n], home[n] = FOLLOWER, n
    for i, e in enumerate(events):
        if i not in fate:
            check(e["_eventid"] not in FAMILY, "Command record without a fate")
            fate[i] = "not_a_command"
    return added, fate, home, used


def lifecycle(rows):
    """Follow every key in the converted stream as the current client's manager does."""
    counts, opened, held, last = Counter(), {}, {}, {}
    for row in rows:
        user, kind = row["_userid"]["m_userId"], row["_eventid"]
        if kind in BOUNDARIES:
            counts["held_at_boundary"] += sum(held.pop(user, {}).values())
            opened.pop(user, None)
            last.pop(user, None)
        elif kind == ORDER:
            key, form = row["m_sequence"], shape(row)
            alive = held.setdefault(user, {})
            counts["orders"] += 1
            counts["orders_on_an_earlier_key"] += key in opened.setdefault(user, set())
            counts["orders_on_a_held_key"] += alive.get(key, False)
            counts["same_descriptor_as_previous"] += last.get(user) == form.rsplit("/", 1)[0]
            last[user] = form.rsplit("/", 1)[0]
            opened[user].add(key)
            alive[key] = bool(row["m_cmdFlags"] & NEW_HOLD)
            counts["held_orders"] += alive[key]
        elif kind in FAMILY:
            check(held.get(user, {}).get(row["m_sequence"], False), "Reference without a held command")
            if kind == STATE:
                check(row["m_state"] == 0, "Unexpected target manager state")
                held[user][row["m_sequence"]] = False
            counts[{STATE: "releases", POINT: "point_updates", UNIT: "unit_updates"}[kind]] += 1
    counts["held_at_end"] = sum(sum(v.values()) for v in held.values())
    return counts


def changed_revivals(source, archive, rows):
    """Count orders whose sender's primary hero is alive in only one of the two builds' revival schedules."""
    from input_revive_windows_98858 import inside, windows
    with TemporaryDirectory() as folder, ZipFile(BytesIO(archive)) as z:
        intervals = Path(folder)/"intervals.json"
        intervals.write_bytes(z.read("game/hero-revival/intervals.json"))
        _, _, users, primary, spans = windows(source, intervals)
    counts = Counter()
    for row in rows:
        tag = primary.get(users.get(row["_userid"]["m_userId"]))
        hit = row["_eventid"] == ORDER and inside(spans.get(tag, ()), row["_gameloop"])
        if hit:
            counts[hit["window"]] += 1
    return dict(sorted(counts.items()))


def eligible_units(units, parent, conflicts):
    """Retained historical bytes do not grant permission to use a conflicted snapshot."""
    check(all(type(i) is int for i in conflicts) and conflicts == sorted(set(conflicts)),
          "Malformed position exclusions")
    denied = set(conflicts)
    check(denied <= units.keys() and denied.isdisjoint(parent), "Exclusion outside detached fields")
    return {i: unit for i, unit in units.items() if i not in denied}


def read_parent(archive, source, p):
    """Keep the original three-value API for evidence collection."""
    parent, raw, eligible, _ = _read_parent(archive, source, p)
    return parent, raw, eligible


def _read_parent(archive, source, p):
    from heroprotocol.decoders import BitPackedDecoder
    with ZipFile(BytesIO(archive)) as z:
        check(z.read("original/41810.StormReplay") == source.read_bytes(), "Source archive mismatch")
        index = json.loads(z.read("game/source-ordinals.json"))
        raw = z.read("game/sparse-game-inputs.bin")
        payload = z.read("game/unit-targets/fields.bin")
        conflicts = json.loads(z.read("game/unit-targets/receipt.json"))["prior_position_conflicts"]
        locations = [json.loads(v) for v in z.read("game/unit-targets/source-index.jsonl").splitlines()]
    parent = {}
    for (i, loop, kind), row in zip(index, p.decode_replay_game_events(raw), strict=True):
        check((loop, kind) == (row["_gameloop"], row["_eventid"]) and i not in parent, "Parent index differs")
        parent[i] = strip(row)
    codec, units, offset = TargetField(), {}, 0
    for loc in locations:
        size = (loc["bits"] + 7) // 8
        data = payload[offset:offset + size]
        unit = BitPackedDecoder(data, p.typeinfos).instance(codec.target)
        check(loc["offset"] == offset and loc["ordinal"] not in units and codec.encode(unit)[:2] == (data, loc["bits"]),
              "Detached unit target differs")
        units[loc["ordinal"]] = unit
        offset += size
    check(offset == len(payload), "Incomplete detached targets")
    return parent, raw, eligible_units(units, parent, conflicts), len(conflicts)


def compact(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True).encode()


def build(source, base, evidence):
    pinned(source, 635140, SOURCE)
    archive = base.read_bytes()
    size = {(n, h): (rows, wire) for rows, (n, h, wire) in PARENTS.items()}
    check((len(archive), digest(archive)) in size, "Unknown parent archive")
    rows, wire = size[len(archive), digest(archive)]
    p = target_protocol()
    old, game_raw = game(source, SOURCE, 41810)
    check(digest(game_raw) == SOURCE_GAME_SHA256, "Different source game member")
    events = [strip(e) for e in old.decode_replay_game_events(game_raw)]
    check(len(events) == ROWS, "Different source length")
    parent, raw, units, excluded = _read_parent(archive, source, p)
    check(len(parent) == rows and digest(raw) == wire, "Different parent stream")
    proof = evidence.read_bytes().replace(b"\r\n", b"\n")
    check((len(proof), digest(proof)) == SHAPE_PIN, "Unrecognized order shape evidence")
    receipt = json.loads(proof)
    check(receipt["format"] == "fire-record-evidence-v1" and receipt["build"] == 98858, "Wrong order shape receipt")
    witnessed = {k: v["recordings"] for k, v in receipt["order_shapes"].items()}
    added, fate, home, used = convert(events, parent, units, witnessed)
    merged = {**parent, **added}
    check(len(merged) == len(parent) + len(added), "Duplicate destination")
    order = sorted(merged)
    output = encode_game_events([merged[i] for i in order], p)
    check([strip(r) for r in p.decode_replay_game_events(output)] == [merged[i] for i in order], "Output does not decode back")
    check(encode_game_events([merged[i] for i in order if i in parent], p) == raw, "Parent restoration failed")
    position = {n: k for k, n in enumerate(order)}
    mapping = [position[home[i]] if i in home else None for i in range(ROWS)]
    check(len(fate) == ROWS and all((mapping[i] is not None) == (fate[i] in (PARENT, FULL_ORDER, MERGED, FOLLOWER))
                                    for i in range(ROWS)), "Incomplete accounting")
    names = [PARENT, FULL_ORDER, MERGED, FOLLOWER, NO_OBJECT, *WITHHELD]
    files = {
        "baseline-%d.zip" % rows: archive,
        "game-inputs.bin": output,
        "source-to-output.json": compact(mapping),
        "source-fate.json": compact(dict(names=names, rows=[names.index(fate[i]) for i in range(ROWS)])),
    }
    kinds = Counter((events[i]["_eventid"], fate[i]) for i in range(ROWS))
    reached = sum(v is not None for v in mapping)
    report = dict(
        format="fire-records-98858-v2", source=SOURCE, build=98858, parent_inputs=rows, source_rows=ROWS,
        excluded_position_conflicts=excluded, eligible_unit_fields=len(units), order_evidence_sha256=SHAPE_PIN[1],
        source_rows_with_destination=reached, source_rows_without_target_object=sum(v == NO_OBJECT for v in fate.values()),
        source_rows_withheld=sum(v in WITHHELD for v in fate.values()), output_rows=len(order),
        new_orders=dict(Counter("%s/%s" % ({1: "fire_once", 2: "fire_many"}[events[i]["m_state"]],
                                           next(iter(added[home[i]]["m_data"])))
                                for i in range(ROWS) if events[i]["_eventid"] == STATE and events[i]["m_state"]
                                and i in home)),
        fate=dict(sorted(Counter(fate.values()).items())),
        fate_by_event={str(k): {f: n for (e, f), n in sorted(kinds.items()) if e == k} for k in sorted({e for e, _ in kinds})},
        order_shapes_used=len(used), fewest_recordings_behind_a_shape=min(witnessed[s] for s in used),
        lifecycle=dict(sorted(lifecycle([merged[i] for i in order]).items())),
        orders_in_changed_revival_windows=dict(
            parent=changed_revivals(source, archive, parent.values()),
            added=changed_revivals(source, archive, added.values())),
        original_sync_records_preserved=308, verified_target_sync_records=0, native_playback_verified=False,
        files={k: dict(bytes=len(v), sha256=digest(v)) for k, v in files.items()})
    files["fire-records.json"] = (json.dumps(report, indent=2) + "\n").encode()
    return files, report


def seal(files):
    stream = BytesIO()
    with ZipFile(stream, "w") as z:
        for name, value in sorted(files.items()):
            info = ZipInfo(name)
            info.create_system, info.external_attr = 3, 0o600 << 16
            z.writestr(info, value, compress_type=ZIP_STORED if name.endswith(".zip") else ZIP_DEFLATED)
    return stream.getvalue()


def main():
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    cli.add_argument("source", type=Path, help="original TEN recording")
    cli.add_argument("base", type=Path, help="accepted checkpoint archive")
    cli.add_argument("--evidence", type=Path, default=Path(__file__).with_name("observations")/Path(SHAPES).name)
    cli.add_argument("--private-output", type=Path)
    args = cli.parse_args()
    files, report = build(args.source, args.base, args.evidence)
    archive = seal(files)
    if args.private_output:
        with args.private_output.open("xb") as stream:
            stream.write(archive)
    print(json.dumps(dict(report, archive=dict(bytes=len(archive), sha256=digest(archive))), indent=2))


if __name__ == "__main__":
    main()
