"""Seal a removable many-to-one experiment next to an unchanged baseline in a private ZIP."""
from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import delta_rows
from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, check, digest, pinned
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from paired_followers_98858 import INDEX, LINKS, WIRE
from paired_point_starts_98858 import PARENT
from point_sessions_98785 import strip

BASE = (3844183, "360188ca8a9d13cdf78515303c5c5abe032b26ea74ead513f8a23dad8568bab7")
TAIL = (98138, "dbf4acdc24402a82a63302fb41bc46a3bb502f28b3dbeff9e130d83c6f41212c")
TAIL_INDEX = (132544, "6f6aa512745f9c7b905622ab725f95ad656555c383cc3e61ed2f80b41a4bc98e")
TAIL_LINKS = "0f89e110c05e13e8c2f9698b5bda38886f98c14690cf23206cdee54260d2476b"
NAMES = ("baseline-25038.zip", "pair-links.json", "follow-links.json", "source-to-output.json",
         "conditional-game-inputs.bin", "conditional.json")


def compact(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True).encode()


def encode(rows, target):
    data = encode_game_events(rows, target)
    physical = delta_rows(rows, target)
    check(native_encode(physical) == data and [s.event for s in iter_game_events(data)] == physical
          and [strip(e) for e in target.decode_replay_game_events(data)] == rows, "Merged encoding mismatch")
    return data


def pack(base_zip, pairs, followers, output):
    target = target_protocol()
    baseline = pinned(base_zip, *BASE)
    with ZipFile(BytesIO(baseline)) as z:
        old = z.read("game/sparse-game-inputs.bin")
        ledger = json.loads(z.read("game/source-ordinals.json"))
        check((len(old), digest(old)) == PARENT and digest(z.read("original/41810.StormReplay")) == SOURCE,
              "Incorrect baseline")
    parent = {i:strip(r) for (i,t,k),r in zip(ledger, target.decode_replay_game_events(old), strict=True)
              if (t,k) == (r["_gameloop"],r["_eventid"])}
    orders = read_parent(pairs, WIRE, INDEX, target)
    tail = read_parent(followers, TAIL, TAIL_INDEX, target)
    start_links = pinned(pairs/"pair-links.private.json", 263074, LINKS)
    later_links = pinned(followers/"follow-links.private.json", 230617, TAIL_LINKS)
    combined = {**parent, **orders, **tail}
    check(len(parent) == 25038 and len(combined) == len(parent)+len(orders)+len(tail),
          "Overlapping branches or missing inputs")
    rows, mapping = [], [None]*104257
    for i, row in sorted(combined.items()):
        check(mapping[i] is None, "A paired manager has another output")
        mapping[i] = len(rows)
        if i in orders:
            mapping[i+1] = len(rows)
        rows.append(row)
    data = encode(rows, target)
    counted = len(mapping)-mapping.count(None)
    check(counted == len(rows)+len(orders) and len(rows) == 40985, "Wrong projection cardinality")
    contents = [baseline, start_links, later_links, compact(mapping), data]
    report = dict(status="conditional", build=98858, source=SOURCE, source_rows=len(mapping),
                  original_parent_rows=len(parent), ordered_pairs=len(orders), conditional_followers=len(tail),
                  conditional_source_rows=counted, conditional_gaps=mapping.count(None),
                  conditional_output_rows=len(rows), promoted_inputs=0, sync_added=0, source_sync_preserved=308,
                  playback_verified=False, hidden_creators_proven=False,
                  files={name:dict(bytes=len(raw), sha256=digest(raw))
                         for name, raw in zip(NAMES[:-1], contents, strict=True)})
    contents.append(compact(report))
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name, raw in zip(NAMES, contents, strict=True):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o600 << 16
            archive.writestr(info, raw, compress_type=ZIP_STORED if name == NAMES[0] else ZIP_DEFLATED)
    with output.open("xb") as file:
        file.write(buffer.getvalue())
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("base_zip", "pairs", "followers", "output"):
        cli.add_argument(name, type=Path)
    report = pack(**vars(cli.parse_args()))
    print(report["conditional_output_rows"], report["files"]["conditional-game-inputs.bin"])
