"""Verify physical 98858 Dragon Shire controls from the public Heroes Lounge archive."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from encoders import encode_game_events, encode_message_events
from first_sync_dispatch_98785 import summarize_rows
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import PROFILE, _profile
from opening_birth_wire import target_protocol
from portable_sync_98348 import decode_sync, encode_sync
from rebuild_messages_98785 import check, direct_frame

BUILD = 98858
ROOT = "38e51a5494abb1b49d61d36343cf9ec3"
EXPECTED = {
    "4420b31e760c5f7b84be9a13b3482cff782443b79e7cb1312e68947071b18430": 1464596,
    "e0e0a0294059514fbc56f59a1fc3355c5354c1569e151619bd65f50707dc013a": 1201758,
    "d8e531923e8e9c91773085c1dcda6ef404a81503a21ce1d41032d591b3ab942e": 1273855,
    "a5a1ea962634a363637ca4188646f4f749a548221b20b337e68abdea536eba2c": 943736,
    "4dc5914f8f6ee3d8a2d12617aeac7430e01932442c29ce49731bf94eddce4afd": 1306615,
}


def frame_offsets(raw, rows):
    offset = previous = 0
    for event in rows:
        tick = event["_gameloop"]
        length, remainder = divmod(event["_bits"], 8)
        end = offset + length
        check(0 < length and not remainder and end <= len(raw) and tick >= previous, "Bad frame boundary")
        if event["_eventid"] in (0, 1, 2):
            check(direct_frame(event, tick - previous) == raw[offset:end], "Physical frame differs")
        yield offset, end
        offset, previous = end, tick
    check(offset == len(raw), "Message member has trailing bytes")


def control(path, protocol, full_game=False):
    size = path.stat().st_size
    digest = sha256(path.read_bytes()).hexdigest()
    check(EXPECTED.get(digest) == size, "Unknown replay digest or length")
    with closing(MPQArchive(path)) as arc:
        header = protocol.decode_replay_header(arc.header["user_data_header"]["content"])
        version = header["m_version"]
        builds = [version["m_build"], version["m_baseBuild"], header["m_dataBuildNum"]]
        root = header["m_ngdpRootKey"]["m_data"].hex()
        check(builds == [BUILD]*3 and root == ROOT, "Wrong target")
        details = protocol.decode_replay_details(read_member(arc, "replay.details"))
        lobby = protocol.decode_replay_initdata(read_member(arc, "replay.initData"))["m_syncLobbyState"]
        handles = details["m_cacheHandles"]
        check(handles == lobby["m_gameDescription"]["m_cacheHandles"] and
              handles[-1][:8] == b"s2ma\0\0EU", "Resource lists differ")
        game = read_member(arc, "replay.game.events")
        sync = read_member(arc, "replay.sync.events")
        message = read_member(arc, "replay.message.events")
    messages = list(protocol.decode_replay_message_events(message))
    offsets = list(frame_offsets(message, messages))
    check(encode_message_events(messages, protocol) == message and len(messages) == len(offsets),
          "Message stream differs")
    rows, prefix_bytes = summarize_rows(game, protocol, "target")
    marks = decode_sync(sync)
    check(marks and all(m.gameloop == i*64 and m.event_id == 2 and m.words is None
                        for i, m in enumerate(marks, 1)) and encode_sync(marks) == sync, "Sync differs")
    named_counts = Counter(r[1] for r in rows)
    roots = _profile(PROFILE)[1]
    kinds = Counter(e["_eventid"] for e in messages)
    report = dict(sha256=digest, bytes=size, builds=builds, root=root, elapsed_loops=header["m_elapsedGameLoops"],
                  handles=[h.hex() for h in handles], game_bytes=len(game), game_sha256=sha256(game).hexdigest(),
                  opening_rows=len(rows), opening_bytes=prefix_bytes, opening_kinds=dict(sorted(named_counts.items())),
                  opening_independent_rows=sum(n for k,n in named_counts.items() if k in roots),
                  sync_bytes=len(sync), sync_records=len(marks), first_sync_loop=marks[0].gameloop,
                  last_sync_loop=marks[-1].gameloop, message_bytes=len(message), message_kinds=dict(sorted(kinds.items())),
                  independent_message_rows=sum(kinds[k] for k in (0,1,2)))
    if full_game:
        counts = Counter()
        def game_rows():
            for event in protocol.decode_replay_game_events(game):
                counts[event["_eventid"]] += 1
                yield event
        check(encode_game_events(game_rows(), protocol) == game, "Full game round-trip differs")
        report["full_game_rows"] = sum(counts.values())
        report["full_game_kinds"] = dict(sorted(counts.items()))
    return report, messages


def cohort(paths, full_game=False):
    protocol = target_protocol()
    reports = sorted((control(path, protocol, full_game)[0] for path in paths), key=lambda r:r["sha256"])
    check(len(reports) == len(EXPECTED) and {r["sha256"] for r in reports} == set(EXPECTED), "Incomplete cohort")
    check(len({tuple(r["handles"]) for r in reports}) == 1, "Dragon Shire resource stacks differ")
    return dict(build=BUILD, root=ROOT, decoder_schema=96477, schema_sha256=protocol.recovery_schema_sha256,
                controls=reports, full_game_roundtrip=full_game)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("replays", type=Path, nargs=5)
    cli.add_argument("--full-game", action="store_true")
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    output = json.dumps(cohort(args.replays, args.full_game), indent=2) + "\n"
    if args.output:
        args.output.write_bytes(output.encode())
    else:
        print(output, end="")
