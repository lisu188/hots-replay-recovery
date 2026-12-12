"""Rebuild every conditional destination from original events, baseline field edits and pair bindings."""
from argparse import ArgumentParser
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from encoders import encode_game_events
from first_sync_game import game
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from paired_checkpoint_98858 import BASE, NAMES, TAIL_LINKS, compact
from paired_followers_98858 import LINKS
from paired_point_starts_98858 import PARENT
from point_sessions_98785 import strip
from repair_r8_command_sequences import encode_physical, iter_frames
from replay_accounting_98858 import edit


def inspect_parts(base, pairs, followers, mapping, data, receipt):
    for content, (n, sha) in ((base, BASE), (pairs, (263074, LINKS)), (followers, (230617, TAIL_LINKS))):
        check((len(content), digest(content)) == (n, sha), "Changed baseline or bindings")
    expected = dict(status="conditional", build=98858, source=SOURCE, source_rows=104257,
                    original_parent_rows=25038, ordered_pairs=8287, conditional_followers=7660,
                    conditional_source_rows=49272, conditional_gaps=54985, conditional_output_rows=40985,
                    promoted_inputs=0, sync_added=0, source_sync_preserved=308, playback_verified=False,
                    hidden_creators_proven=False)
    expected["files"] = {name:dict(bytes=len(raw), sha256=digest(raw))
                         for name, raw in zip(NAMES[:-1], (base, pairs, followers, mapping, data), strict=True)}
    check(compact(expected) == receipt, "Unexpected metadata")


def verify(source, backup):
    with ZipFile(backup) as z:
        check(tuple(z.namelist()) == NAMES, "Unexpected or duplicate archive entries")
        contents = [z.read(n) for n in NAMES]
    inspect_parts(*contents)
    base, starts, tails, destinations, output, _ = contents
    with ZipFile(BytesIO(base)) as previous:
        manifest = json.loads(previous.read("manifest.json"))
        check(len(previous.namelist()) == len(set(previous.namelist())) == 53 and
              set(previous.namelist()) == set(manifest["files"]) | {"manifest.json"}, "Baseline members")
        for name, fingerprint in manifest["files"].items():
            data = previous.read(name)
            check(len(data) == fingerprint["bytes"] and digest(data) == fingerprint["sha256"],
                  "Changed baseline member")
        check(previous.read("original/41810.StormReplay") == source.read_bytes() and
              manifest["source_sync_records_preserved"] == 308 and manifest["complete_sync_records"] == 0,
              "Original or synchronization mismatch")
        lines = previous.read("game/all-source-inputs.jsonl").splitlines()
        parent_wire = previous.read("game/sparse-game-inputs.bin")
    begins = {r[0]:r[1:] for r in json.loads(starts)}
    ends = {r[0]:r[1:] for r in json.loads(tails)}
    old, raw = game(source, SOURCE, 41810)
    check(digest(raw) == SOURCE_GAME_SHA256 and len(lines) == 104257, "Different input")
    target = target_protocol()
    rows, parent, lookup = [], {}, []
    edits = inverse = 0
    pending = None
    counts = Counter()
    for i, ((r, delta, frame), line) in enumerate(zip(iter_frames(old, raw), lines, strict=True)):
        uid, kind, tick = r["_userid"]["m_userId"], r["_eventid"], r["_gameloop"]
        info = json.loads(line)
        check(info[:4] == [i,tick,uid,kind], "Source ordinal mismatch")
        if pending is not None:
            row = rows[-1]
            check(info[4:] == [None] and i == pending and kind == 103 and r["m_state"] == 2 and
                  uid == row["_userid"]["m_userId"] and delta == tick == row["_gameloop"] and
                  r["m_sequence"] == row["m_sequence"], "Pair manager mismatch")
            back = dict(_event=old.game_event_types[103][1], _eventid=103, _userid=row["_userid"],
                        _gameloop=tick, m_sequence=row["m_sequence"], m_state=2)
            check(encode_physical(old, back, delta) == frame, "Manager inversion failed")
            inverse += len(frame)
            lookup.append(len(rows)-1)
            pending = None
            continue
        if info[4] is not None:
            check(i not in begins and i not in ends, "Changed baseline entry")
            row = strip(r)
            for diff in info[5]:
                edit(row, diff)
                edits += 1
            parent[i] = row
        elif i in begins:
            manager, predecessor, q, actor, loop = begins[i]
            check(uid == actor and tick == loop and q == r["m_sequence"] and i+1 == manager and kind == 104,
                  "Wrong start link")
            row = dict(parent[predecessor], m_sequence=q, _gameloop=tick, m_data={"TargetPoint":r["m_target"]})
            check(row["_eventid"] == 27 and row["_userid"] == r["_userid"] and row["m_cmdFlags"] == 0x80108
                  and all(row[k] is None for k in ("m_abil", "m_unitGroup", "m_otherUnit", "m_vector")),
                  "Predecessor mismatch")
            back = dict(_event=old.game_event_types[104][1], _eventid=104, _userid=row["_userid"],
                        _gameloop=tick, m_sequence=q, m_target=row["m_data"]["TargetPoint"])
            check(encode_physical(old, back, delta) == frame, "Point inversion failed")
            inverse += len(frame)
            pending = manager
        elif i in ends:
            order, close, after, key = ends[i]
            check(order+1 < i <= close < after and (kind == 103 if i == close else kind == 104)
                  and r["m_sequence"] is None and (kind == 104 or r["m_state"] == 0),
                  "Wrong follower shape")
            linked = rows[lookup[order]]
            check(order in begins and linked["_userid"] == r["_userid"] and linked["m_sequence"] == key,
                  "Wrong follower reference")
            row = dict(strip(r), m_sequence=key)
            check(encode_physical(old, dict(row, m_sequence=None), delta) == frame, "Follower inversion failed")
            inverse += len(frame)
            counts[kind] += 1
        else:
            lookup.append(None)
            continue
        lookup.append(len(rows))
        rows.append(row)
    check(pending is None and compact(lookup) == destinations and lookup.count(None) == 54985
          and len(rows) == 40985 and counts == {104:4945, 103:2715}, "Source mapping changed")
    decoded = []
    prior = 0
    for row, named, physical in zip(rows, target.decode_replay_game_events(output), iter_game_events(output), strict=True):
        check(strip(named) == row and native_row(row, prior, target) == physical.event, "Output encoding mismatch")
        decoded.append(physical.event)
        prior = row["_gameloop"]
    check(encode_game_events(rows, target) == native_encode(decoded) == output, "Wire did not reproduce")
    reduced = encode_game_events([rows[lookup[i]] for i in parent], target)
    check((len(reduced), digest(reduced)) == PARENT and reduced == parent_wire and edits == 11699,
          "Removing candidates did not restore baseline")
    return dict(source_rows=len(lookup), conditional_output_rows=len(rows), unresolved=lookup.count(None),
                inverted_extra_source_frames=2*len(begins)+len(ends), inverted_extra_source_bytes=inverse,
                conditional_wire_bytes=len(output), conditional_wire_sha256=digest(output),
                parent_rows=len(parent), parent_changes=edits, parent_sha256=digest(reduced),
                source_sync_preserved=308, target_sync_verified=0, native_playback_verified=False,
                promoted_inputs=0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("backup", type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2, sort_keys=True))
