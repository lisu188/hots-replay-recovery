"""Build the 98858 header, loading information and resumable records as separate private members."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from dataclasses import replace
import json
from pathlib import Path
from struct import Struct
from tempfile import TemporaryDirectory

from encoders import encode_header
from literal_inputs_98785 import SOURCE, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_replay_header import decode_header879, encode_header879, replace_existing_int
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from reference_cohort_98858 import PINS, recordings
import repair_resumable_events as old_stream

BUILD, LOOPS = 98858, 19732
VERSION = dict(m_flags=1, m_major=2, m_minor=57, m_revision=1, m_build=BUILD, m_baseBuild=BUILD)
SIGNATURE = b"Heroes of the Storm replay\x1b11"
HEADER = "user-data-header.bin"
LOAD = "replay.load.info"
RESUME = "replay.resumable.events"
FRAME = Struct("<IBBH")


def header(loops):
    """Populate only measured fields. No player data or source fixed-file hash enters the result."""
    check(type(loops) is int and 0 <= loops < 2**32, "Invalid duration")
    return dict(m_signature=SIGNATURE, m_version=dict(VERSION), m_type=2, m_elapsedGameLoops=loops,
                m_useScaledTime=False, m_ngdpRootKey=dict(m_data=bytes.fromhex(ROOT)),
                m_dataBuildNum=BUILD, m_replayCompatibilityHash=dict(m_data=bytes(16)))


def modern_records(raw, loops):
    """Bounded 98858 layout. Keep the physical order, including decreases in recorded time."""
    check(isinstance(raw, bytes) and 0 < len(raw) <= old_stream.MAX_BYTES, "Resumable size")
    offset, result = 0, []
    while offset < len(raw):
        check(len(result) < old_stream.MAX_RECORDS and offset + FRAME.size <= len(raw), "Resumable frame")
        t, kind, slot, n = FRAME.unpack_from(raw, offset)
        offset += FRAME.size
        check(t <= loops and n <= old_stream.MAX_NAME_BYTES and offset+n <= len(raw), "Resumable bounds")
        check((kind in (0, 1, 2) and slot < 16 and n > 0) or (kind in (3, 5) and slot == 16 and n == 0),
              "Unobserved resumable shape")
        name = raw[offset:offset+n]
        name.decode("utf8", errors="strict")
        result.append((t, kind, slot, name))
        offset += n
    check(b"".join(FRAME.pack(t, kind, u, len(name))+name for t, kind, u, name in result) == raw,
          "Modern resumable re-encoding")
    return result


def numeric(raw, build):
    result = decode_header879(raw, official_build=build)
    check(not result.unknown_paths and not result.missing_paths and encode_header879(result) == raw,
          "Incomplete or different numeric header")
    return result


def observe(path, target, tick):
    with closing(MPQArchive(path)) as arc:
        data = arc.header["user_data_header"]
        check((data["user_data_size"], data["mpq_header_offset"]) == (512, 1024), "MPQ prefix")
        payload = data["content"]
        view = numeric(payload, 96477)
        decoded = target.decode_replay_header(payload)
        duration = decoded["m_elapsedGameLoops"]
        check(decoded == header(duration) and encode_header(decoded, target) == payload, "Current header profile")
        check(encode_header879(replace_existing_int(view, [3], tick)) == encode_header(header(tick), target),
              "Different target header after time normalization")
        load = read_member(arc, LOAD)
        check(load == bytes(52), "Different load information")
        resume = modern_records(read_member(arc, RESUME), duration)
        game_digest = digest(read_member(arc, "replay.game.events"))
        tracker = read_member(arc, "replay.tracker.events")
        setup = target.decode_replay_initdata(read_member(arc, "replay.initData"))["m_syncLobbyState"]
    seats = setup["m_userInitialData"]
    for t, k, u, name in resume:
        if k == 0:
            check(u < len(seats) and seats[u]["m_name"] == name, "Different type-zero user binding")
    counts = Counter(k for _, k, _, _ in resume)
    check(counts[3] == counts[5] == 1, "Boundary count")
    return game_digest, counts, sum(a[0] > b[0] for a, b in zip(resume, resume[1:])), tracker, resume


def boundaries(p, tracker, rows):
    gates, scores = [], []
    for row in p.decode_replay_tracker_events(tracker):
        if row.get("m_eventName") == b"GatesOpen":
            gates.append(row["_gameloop"])
        if row["_eventid"] == 11:
            scores.append(row["_gameloop"])
    markers = [t for t, k, _, _ in rows if k == 3]
    return [t for t, k, _, _ in rows if k == 5] == gates, len(markers) == 1 and markers[0]+1 in scores


def controls(index, observations):
    p = target_protocol()
    groups, kinds, seen = {}, Counter(), set()
    for group, _, path in recordings(index, observations):
        current = groups.setdefault(group, Counter())
        raw, counts, decreases, tracker, resume = observe(path, p, LOOPS)
        check(raw not in seen, "Repeated control game")
        seen.add(raw)
        gates, score = boundaries(p, tracker, resume)
        current.update(dict(headers=1, load_members=1, resumable_streams=1, resumable_records=sum(counts.values()),
                            streams_with_zero=int(counts[0] > 0), type_zero_user_matches=counts[0],
                            with_time_decreases=int(decreases > 0), gate_matches=int(gates), score_next_loop=int(score)))
        kinds.update(counts)
    check(len(seen) == 83 and kinds == {0: 34, 1: 1289, 2: 572, 3: 83, 5: 83}, "Current member coverage")
    return dict(build=BUILD, root=ROOT, reference_pin=PINS[1], games=len(seen), groups=groups,
                resumable_types={str(k): n for k, n in sorted(kinds.items())})


def make(source):
    pinned(source, 635140, SOURCE)
    old, current = load_protocol(41810), target_protocol()
    with closing(MPQArchive(source)) as arc:
        raw = arc.header["user_data_header"]["content"]
        load = read_member(arc, LOAD)
        resume = read_member(arc, RESUME)
        tracker = read_member(arc, "replay.tracker.events")
    old_view = numeric(raw, 41810)
    original = old.decode_replay_header(raw)
    check(encode_header(original, old) == raw and original["m_version"]["m_build"] == 41810 and
          original["m_dataBuildNum"] == 41810 and original["m_elapsedGameLoops"] == LOOPS, "Different original header")
    expected = header(original["m_elapsedGameLoops"])
    updated = encode_header(expected, current)
    new_view = numeric(updated, 96477)
    check(current.decode_replay_header(updated) == expected, "Target header read-back")
    changed = [tag for tag in old_view.value if old_view.value[tag] != new_view.value[tag]]
    check(changed == [1, 5, 6, 7] and 3 not in changed, "Unexpected header field changes")
    check(load == bytes(52) and digest(resume) == old_stream.SOURCE_STREAM_SHA256, "Original member identity")
    records = old_stream.decode(resume, True)
    migrated, deltas = old_stream.migrate(resume)
    check(digest(migrated) == old_stream.MIGRATED_STREAM_SHA256, "Different translated resumable stream")
    rows = modern_records(migrated, LOOPS)
    check(rows == [(r.gameloop, r.kind, r.user_id, r.name) for r in records], "Changed resumable record")
    check(boundaries(old, tracker, rows) == (True, True), "Source gate or score disagreement")
    restored = [replace(row, legacy_color=delta["before_u32_le"])
                for row, delta in zip(old_stream.decode(migrated, False), deltas, strict=True)]
    check(old_stream.encode(restored, True) == resume and len(deltas) == 65, "Cannot undo resumable edits")
    reversal = dict(header=raw.hex(), colors=[r.legacy_color for r in records])
    files = {HEADER: updated, LOAD: load, RESUME: migrated,
             "undo.private.json": (json.dumps(reversal, sort_keys=True, separators=(",", ":"))+"\n").encode()}
    report = dict(source=SOURCE, target=BUILD, root=ROOT, elapsed_loops=LOOPS, changed_header_tags=changed,
                  source_header_sha256=digest(raw), old_fixed_hash_retained_in_undo=True, load_changed=False,
                  old_resume_bytes=len(resume), removed_color_words=len(records), preserved_order=True,
                  time_decreases=sum(a[0] > b[0] for a, b in zip(rows, rows[1:])),
                  resumable_kinds={str(k): n for k, n in sorted(Counter(e.kind for e in records).items())},
                  target_sync_values=0, playback_verified=False,
                  files={k: dict(bytes=len(v), sha256=digest(v)) for k, v in files.items()})
    return files, report


def build(source, index, observations, output):
    check(not output.exists(), "Use a fresh private destination")
    evidence = controls(index, observations)
    files, report = make(source)
    report["controls"] = evidence
    with TemporaryDirectory(dir=output.parent) as temp:
        dest = Path(temp)/"startup"
        dest.mkdir()
        for key, raw in files.items():
            (dest/key).write_bytes(raw)
        (dest/"receipt.json").write_bytes((json.dumps(report, sort_keys=True, indent=2)+"\n").encode())
        dest.rename(output)
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source", "index", "observations", "output"):
        cli.add_argument(key, type=Path)
    print(json.dumps(build(**vars(cli.parse_args())), indent=2, sort_keys=True))
