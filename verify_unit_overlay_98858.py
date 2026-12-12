"""Independently rebuild the conditional 98858 unit overlay from the physical 41810 frames."""
from argparse import ArgumentParser
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from encoders import encode_game_events
from first_sync_game import game
from heroprotocol.decoders import BitPackedDecoder
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from repair_r8_command_sequences import encode_physical, iter_frames
from replay_accounting_98858 import edit

NAMES = ("baseline-25044.zip", "pair-links.json", "follow-links.json", "unit-links.json",
         "source-to-output.json", "conditional-game-inputs.bin", "conditional.json")
PINS = (
    (3844510, "da8a931f05d7fc5a91e4f2d6694aef932b0a7424d9f567776bc902bd84861de6"),
    (263074, "fecd547e733e591a5418fb9e77e56e6b1c070f06cc528f36f0a575184ace4d7b"),
    (230617, "0f89e110c05e13e8c2f9698b5bda38886f98c14690cf23206cdee54260d2476b"),
    (31417, "2df85d53e06cfdcaacf3a3636cc080c0dd9d3c83ac54df7324ed378f30b60cfa"),
)
PARENT = (253962, "7f26fb24109d837ec7f0056e9315a8086d01b37f004884095f531c2d588b0d8a")
PREVIOUS = (253782, "4dd68fe53b4506f888c8665d8f338d0d169e1b04240ab207fae2ca8f1e33bcf0")
ADDED = {13402, 47864, 54646, 70551, 88617, 88656}
FAMILY = {27, 103, 104, 105}
RESET = {25, 101, 102}
WATCH = FAMILY | RESET | {28, 29}


def compact(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True).encode()


def fingerprint(raw):
    return len(raw), digest(raw)


def inspect_parts(base, points, followers, units, mapping, data, receipt):
    parts = (base, points, followers, units, mapping, data)
    check(tuple(map(fingerprint, parts[:4])) == PINS, "Wrong parent or pair bindings")
    expected = dict(status="conditional", build=98858, source=SOURCE, source_rows=104257,
                    original_parent_rows=25044, ordered_pairs=8287, conditional_followers=7660,
                    unit_pairs=513, unit_repeats=420, unit_closes=228,
                    conditional_source_rows=50952, conditional_gaps=53305, conditional_output_rows=41732,
                    promoted_inputs=0, sync_added=0, source_sync_preserved=308, playback_verified=False,
                    hidden_creators_proven=False)
    expected["files"] = {name: dict(bytes=len(raw), sha256=digest(raw))
                         for name, raw in zip(NAMES[:-1], parts, strict=True)}
    check(compact(expected) == receipt, "Unexpected metadata")


def supported(path):
    if path is None:
        path = Path(__file__).with_name("paired-unit-links-98858.json")
        if not path.exists():
            path = path.parent / "observations" / path.name
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    check(fingerprint(raw) == (23784, "bbe919e0cdb7750c432b63037de39ad91b49d91ddbfa42a74e1bdd81cac47710"),
          "Changed unit evidence")
    evidence = json.loads(raw)
    controls = list(evidence["controls"].values())
    check(evidence["build"] == 98858 and len({c["game"] for c in controls}) == len(controls) == 57,
          "Incorrect reference cohort")
    accepted = set()
    for name, record in evidence["types"].items():
        link = record["link"]
        counts = [c["counts"].get(str(link), 0) for c in controls]
        n = sum(value > 0 for value in counts)
        check(n == record["files"] and sum(counts) == record["orders"], "Different evidence totals")
        if n >= 2:
            accepted.add((name, link))
    return accepted


def read_fields(archive, target):
    blob = archive.read("game/unit-targets/fields.bin")
    index = archive.read("game/unit-targets/source-index.jsonl")
    typ = target.game_event_types[105][0]
    child, = [v for k, v, _ in target.typeinfos[typ][1][0] if k == "m_target"]
    fields = {}
    cursor = 0
    for line in index.splitlines():
        loc = json.loads(line)
        i = loc["ordinal"]
        check(i not in fields and loc["offset"] == cursor and loc["bits"] == 154, "Bad detached index")
        buf = blob[cursor:cursor+20]
        reader = BitPackedDecoder(buf, target.typeinfos)
        unit = reader.instance(child)
        check(len(buf) == 20 and reader.used_bits() == 154 and buf[-1] >> 2 == 0, "Bad detached field")
        fields[i] = loc, unit
        cursor += len(buf)
    check(len(fields) == 2195 and cursor == len(blob), "Incomplete detached fields")
    return fields


def reconstruct_unit(i, old, frame, fields, accepted):
    loc, detached = fields[i]
    src = old["m_target"]
    check((loc["loop"], loc["user"], loc["source_frame_sha256"]) ==
          (old["_gameloop"], old["_userid"]["m_userId"], digest(frame)), "Wrong field reference")
    link = detached["m_snapshotUnitLink"]
    tag = ((src["m_tag"] >> 18) << 22) | (src["m_tag"] & 0x3ffff)
    proposed = dict(src, m_tag=tag, m_snapshotUnitLink=link)
    check(proposed == detached and (loc["unit"], link) in accepted and 0 < tag < 0xffffffff
          and (src["m_targetUnitFlags"], src["m_timer"]) == (111, 0)
          and all(src[k] is not None for k in ("m_snapshotControlPlayerId", "m_snapshotUpkeepPlayerId")),
          "Detached target mismatch or unsupported unit")
    return proposed


def inverse_unit(protocol, order, old_link, tick, keyed):
    unit = order["m_data"]["TargetUnit"]
    idx, generation = divmod(unit["m_tag"], 1 << 22)
    check(generation < 1 << 18, "Generation exceeds the original field")
    restored = dict(unit, m_tag=(idx << 18) | generation, m_snapshotUnitLink=old_link)
    return dict(_event=protocol.game_event_types[105][1], _eventid=105, _userid=order["_userid"],
                _gameloop=tick, m_sequence=order["m_sequence"] if keyed else None, m_target=restored)


def unit_indexes(units, points, followers):
    repeated, closed, after = {}, {}, {}
    occupied = set(points) | set(followers) | {i+1 for i in points}
    for i, (manager, prev, key, uid, tick, original, copies, close, nxt) in units.items():
        check(prev < i and manager == i+1 and (close is None) == (nxt is None)
              and (not copies or close is not None), "Invalid unit window")
        slots = [i, manager] + [n for n, _ in copies]
        if close is not None:
            slots.append(close)
            check(close < nxt and nxt not in after, "Invalid next order")
            after[nxt] = close, key, uid
            closed[close] = i, slots[-2]
        check(slots == sorted(set(slots)) and occupied.isdisjoint(slots), "Overlapping windows")
        occupied.update(slots)
        for (n, t), previous in zip(copies, slots[1:1+len(copies)], strict=True):
            repeated[n] = i, previous, t
    check((len(units), len(repeated), len(closed)) == (513, 420, 228), "Wrong unit counts")
    return repeated, closed, after


def rebuild(source, contents, references=None):
    inspect_parts(*contents)
    base, starts, tails, unit_raw, destinations, output, _ = contents
    old, raw = game(source, SOURCE, 41810)
    target = target_protocol()
    accepted = supported(references)
    with ZipFile(BytesIO(base)) as previous:
        manifest = json.loads(previous.read("manifest.json"))
        check(len(previous.namelist()) == len(set(previous.namelist())) == 53 and
              set(previous.namelist()) == set(manifest["files"]) | {"manifest.json"}, "Baseline members")
        for name, spec in manifest["files"].items():
            check(fingerprint(previous.read(name)) == (spec["bytes"], spec["sha256"]), "Changed member")
        check(previous.read("original/41810.StormReplay") == source.read_bytes() and
              manifest["source_sync_records_preserved"] == 308 and manifest["complete_sync_records"] == 0,
              "Original or synchronization mismatch")
        lines = previous.read("game/all-source-inputs.jsonl").splitlines()
        parent_wire = previous.read("game/sparse-game-inputs.bin")
        fields = read_fields(previous, target)
    check(digest(raw) == SOURCE_GAME_SHA256 and len(lines) == 104257, "Different input")
    begins, ends, units = ({r[0]: r[1:] for r in json.loads(v)} for v in (starts, tails, unit_raw))
    repeated, closed, after = unit_indexes(units, begins, ends)
    rows, parent, lookup = [], {}, []
    edits = inverse = 0
    pending = None
    counts, uses, highest = Counter(), Counter(), Counter()
    latest, last = {}, {}
    for i, ((r, prior, frame), line) in enumerate(zip(iter_frames(old, raw), lines, strict=True)):
        uid, kind, tick = r["_userid"]["m_userId"], r["_eventid"], r["_gameloop"]
        q = r.get("m_sequence")
        info = json.loads(line)
        check(info[:4] == [i, tick, uid, kind], "Source ordinal mismatch")
        prev = last.get(uid)
        high = highest[uid]
        if kind in WATCH:
            last[uid] = i, tick, kind, q, r.get("m_state")
        if kind in FAMILY and q is not None:
            uses[uid, q] += 1
            highest[uid] = max(high, q)
        if kind in RESET:
            latest.pop(uid, None)
        if kind == 27:
            latest[uid] = i, r
        if i in after:
            stop, key, actor = after[i]
            check(uid == actor and prev[0] == stop and tick > prev[1] and q == key+1
                  and (kind == 27 or i in begins or i in units), "Wrong following order")
        if pending is not None:
            row = rows[-1]
            check(info[4:] == [None] and i == pending and kind == 103 and r["m_state"] == 2 and
                  uid == row["_userid"]["m_userId"] and prior == tick == row["_gameloop"] and
                  q == row["m_sequence"], "Pair manager mismatch")
            back = dict(_event=old.game_event_types[103][1], _eventid=103, _userid=row["_userid"],
                        _gameloop=tick, m_sequence=row["m_sequence"], m_state=2)
            check(encode_physical(old, back, prior) == frame, "Manager inversion failed")
            inverse += len(frame)
            lookup.append(len(rows)-1)
            pending = None
            continue
        if info[4] is not None:
            check(i not in begins and i not in ends and i not in units and i not in closed and i not in repeated,
                  "Changed baseline entry")
            row = strip(r)
            for diff in info[5]:
                edit(row, diff)
                edits += 1
            parent[i] = row
        elif i in begins or i in units:
            unit = i in units
            link = units[i] if unit else begins[i]
            manager, predecessor, key, actor, loop = link[:5]
            check(uid == actor and tick == loop and q == key == high+1 and i+1 == manager
                  and kind == (105 if unit else 104), "Wrong start link")
            idx, actor_row = latest[uid]
            check(idx == predecessor and idx in parent and idx not in ADDED
                  and actor_row["m_cmdFlags"] == 0x100108 and actor_row["m_abil"] is None
                  and prev[2:] == (103, None, 0) and tick-prev[1] >= (2 if unit and link[7] is not None else 1),
                  "Invalid preceding order or close gap")
            data = ({"TargetUnit": reconstruct_unit(i, r, frame, fields, accepted)} if unit
                    else {"TargetPoint": r["m_target"]})
            row = dict(parent[idx], m_sequence=q, _gameloop=tick, m_data=data)
            check(row["_eventid"] == 27 and row["_userid"] == r["_userid"] and row["m_cmdFlags"] == 0x80108
                  and all(row[k] is None for k in ("m_abil", "m_unitGroup", "m_otherUnit", "m_vector")),
                  "Predecessor mismatch")
            if unit:
                back = inverse_unit(old, row, link[5], tick, True)
            else:
                back = dict(_event=old.game_event_types[104][1], _eventid=104, _userid=row["_userid"],
                            _gameloop=tick, m_sequence=q, m_target=row["m_data"]["TargetPoint"])
            check(encode_physical(old, back, prior) == frame, "Start inversion failed")
            inverse += len(frame)
            pending = manager
        elif i in repeated:
            start, previous, t = repeated[i]
            linked = rows[lookup[start]]
            check(prev[0] == previous and kind == 105 and q is None and tick == t and
                  r["_userid"] == linked["_userid"], "Wrong unit repetition")
            check(i in fields and reconstruct_unit(i, r, frame, fields, accepted) == linked["m_data"]["TargetUnit"],
                  "Repeat does not match the detached target")
            back = inverse_unit(old, linked, units[start][5], t, False)
            check(encode_physical(old, back, prior) == frame, "Repeat inversion failed")
            inverse += len(frame)
            lookup.append(lookup[start])
            continue
        elif i in ends or i in closed:
            if i in closed:
                order, previous = closed[i]
                key = units[order][2]
                check(prev[0] == previous and kind == 103, "Wrong unit close")
            else:
                order, close, boundary, key = ends[i]
                check(order in begins and order+1 < i <= close < boundary and kind == (103 if i == close else 104),
                      "Wrong point follower shape")
                counts[kind] += 1
            linked = rows[lookup[order]]
            check(q is None and (kind == 104 or r["m_state"] == 0) and linked["_userid"] == r["_userid"]
                  and linked["m_sequence"] == key, "Wrong follower reference")
            row = dict(strip(r), m_sequence=key)
            check(encode_physical(old, dict(row, m_sequence=None), prior) == frame, "Follower inversion failed")
            inverse += len(frame)
        else:
            lookup.append(None)
            continue
        lookup.append(len(rows))
        rows.append(row)
    check(all(uses[x[3], x[2]] == 2 for group in (begins, units) for x in group.values()), "Reused pair key")
    check(pending is None and compact(lookup) == destinations and lookup.count(None) == 53305
          and len(rows) == 41732 and counts == {104: 4945, 103: 2715}, "Source mapping changed")
    decoded = []
    prior = 0
    for row, named, physical in zip(rows, target.decode_replay_game_events(output), iter_game_events(output), strict=True):
        check(strip(named) == row and native_row(row, prior, target) == physical.event, "Output encoding mismatch")
        decoded.append(physical.event)
        prior = row["_gameloop"]
    check(encode_game_events(rows, target) == native_encode(decoded) == output, "Wire did not reproduce")
    reduced = encode_game_events([rows[lookup[i]] for i in parent], target)
    check(len(parent) == 25044 and fingerprint(reduced) == PARENT and reduced == parent_wire and edits == 11723,
          "Removing candidates did not restore baseline")
    earlier = encode_game_events([rows[lookup[i]] for i in parent if i not in ADDED], target)
    check(ADDED <= parent.keys() and fingerprint(earlier) == PREVIOUS, "Earlier descriptor baseline mismatch")
    return dict(source_rows=len(lookup), conditional_output_rows=len(rows), unresolved=lookup.count(None),
                inverted_extra_source_frames=len(lookup)-lookup.count(None)-len(parent),
                inverted_extra_source_bytes=inverse, unit_pairs=len(units), unit_repeats=len(repeated),
                unit_closes=len(closed), conditional_wire_bytes=len(output), conditional_wire_sha256=digest(output),
                parent_rows=len(parent), parent_changes=edits, parent_sha256=digest(reduced),
                source_sync_preserved=308, target_sync_verified=0, native_playback_verified=False,
                promoted_inputs=0)


def verify(source, backup, references=None):
    with ZipFile(backup) as z:
        check(tuple(z.namelist()) == NAMES, "Unexpected or duplicate archive entries")
        contents = [z.read(n) for n in NAMES]
    return rebuild(source, contents, references)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("backup", type=Path)
    cli.add_argument("--references", type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2, sort_keys=True))
