"""Join the audited 90,851-input projection, startup members and isolated lobby alternative without an MPQ."""
from argparse import ArgumentParser
from contextlib import closing
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import audit_conditional_lobby_98858 as lobby
import audit_fire_records_98858 as fire
import audit_startup_members_98858 as startup
from fire_provenance_98858 import provenance
from fire_records_98858 import seal, SHAPE_PIN
from literal_inputs_98785 import SOURCE, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from portable_sync_98348 import decode_sync, encode_sync
from startup_members_98858 import make

INPUT = (4963640, "2c1909d803f48bf96a2c93c204b87b15001dcdb6833dfe541e72d5bc5ead102f")
START = (2142, "5d62c5e4b462a45e6c96e5e56c06883bb74963b219561fb3bdfdb2cbbba032c8")
OPTION = (1760, "04a07ecf79483def4da06ef691fa278717309f2f5cf310f26044720ebc161773")
GAME = "inputs-90851.zip"
LEDGER = "command-provenance.private.json"
MANIFEST = "inventory.json"
SOURCE_STREAMS = ("replay.sync.events", "replay.sync.history")
RECEIPT = "receipt.json"


def record(data):
    return dict(bytes=len(data), sha256=digest(data))


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2)+"\n").encode()


def members(path, pin):
    raw = pinned(path/RECEIPT, *pin)
    expected = json.loads(raw)["files"]
    return {RECEIPT: raw, **{n: pinned(path/n, v["bytes"], v["sha256"]) for n, v in expected.items()}}


def children(source, original, game, initial, alternative):
    with ZipFile(BytesIO(game)) as enclosing:
        base = enclosing.read("baseline-28414.zip")
    check((len(base), digest(base)) == lobby.PARENT, "Parent changed")
    with ZipFile(BytesIO(base)) as z:
        parent = json.loads(z.read("manifest.json"))
        check(len(z.namelist()) == len(set(z.namelist())) == 55 and
              set(z.namelist()) == set(parent["files"]) | {"manifest.json"} and
              z.read("original/41810.StormReplay") == original, "Other source or parent")
        for n, size_hash in parent["files"].items():
            check(record(z.read(n)) == size_hash, "Changed parent member")
        lobby.verify(*(z.read("lobby/"+name+".bin") for name in
                       ("qualified-attributes", "layout-values", "layout-mask")), alternative)
        with closing(MPQArchive(source)) as arc:
            before = {startup.HEADER: arc.header["user_data_header"]["content"],
                      startup.LOAD: read_member(arc, startup.LOAD), startup.STREAM: read_member(arc, startup.STREAM)}
            sync, history = [read_member(arc, name) for name in SOURCE_STREAMS]
        check(all(z.read("original/"+n) == b for n, b in zip(SOURCE_STREAMS, (sync, history), strict=True)),
              "Original synchronization bytes changed")
    marks = decode_sync(sync)
    check(history == b"" and encode_sync(marks) == sync and
          [mark.gameloop for mark in marks] == list(range(64, 19713, 64)), "Source sync coverage")
    expected, _ = make(source)
    check({n: b for n, b in initial.items() if n != RECEIPT} == expected, "Other startup members")
    startup.inspect(before, initial, expected[startup.HEADER])
    check(parent["root"] == ROOT and parent["build"] == 98858 and parent["original_sha256"] == SOURCE and
          parent["complete_sync_records"] == 0 and parent["mod_word_verified"] is False and
          parent["native_playback_verified"] is False, "Parent boundaries")
    return parent, dict(original=len(marks), first_loop=64, last_loop=19712, step=64,
                        original_streams={name: record(data) for name, data in zip(SOURCE_STREAMS, (sync, history))},
                        target_verified=0)


class Archive(BytesIO):
    def read_bytes(self):
        return self.getvalue()


def build(source, inputs, initial, alternative, shapes):
    original = pinned(source, 635140, SOURCE)
    game = pinned(inputs, *INPUT)
    beginning, variant = members(initial, START), members(alternative, OPTION)
    basis, sync = children(source, original, game, beginning, variant)
    case, details = fire.load(source, Archive(game), shapes)
    rebuilt = fire.inspect(**case)
    trace, proof = provenance(case)
    counts = proof["counts"]
    first = next(i for i, dest in enumerate(case["mapping"]) if dest is None)
    check(first == basis["first_gap"]["ordinal"] == 33 and case["source"][first]["_gameloop"] == 68 and
          case["source"][first]["_eventid"] == 46, "Changed continuous prefix")
    check(details["source_rows_with_destination"] == rebuilt["source_rows_with_destination"] ==
          counts["represented"] == 90851 and counts["unresolved"] == 13148 and counts["no_target_object"] == 258 and
          rebuilt["output_rows"] == 77262 and rebuilt["fates"] == details["fate"] and
          details["order_evidence_sha256"] == SHAPE_PIN[1], "Different input accounting")
    files = {GAME: game, LEDGER: trace}
    for prefix, members_ in (("startup/", beginning), ("alternatives/lobby/", variant)):
        files.update({prefix+n: v for n, v in members_.items()})
    report = dict(format="TEN-private-partial-98858-v1", source=SOURCE, target=98858, root=ROOT,
                  source_inputs=len(case["source"]), target_rows=len(case["rows"]),
                  first_omitted_input=basis["first_gap"], commands=proof, sync=sync,
                  startup=dict(header_tags_changed=[1, 5, 6, 7], load_changed=False, recovered_color_words=65,
                               resume_order_preserved=True, loops=19732),
                  messages=basis["messages"], conditional_tracker_rows=basis["conditional_tracker_rows"],
                  attributes=dict(source_qualified=441, conditional_additions=140, total=582,
                                  still_open_in_alternative=[[999, 4034, 1]]),
                  known_input_limits=dict(assume_preserved_dynamic_tags=True, excluded_position_conflicts=18,
                                          prior_full_orders_with_position_conflicts=28,
                                          revival_windows=details["orders_in_changed_revival_windows"],
                                          runtime_semantics_verified=False),
                  mod_checksum_verified=False, target_server_battlelobby=False, complete_tracker=False,
                  complete_replay=False, native_playback_verified=False,
                  files={k: record(v) for k, v in files.items()})
    files[MANIFEST] = encoded(report)
    return seal(files), report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source", "inputs", "initial", "alternative", "shapes", "output"):
        cli.add_argument(key, type=Path)
    args = vars(cli.parse_args())
    dest = args.pop("output")
    check(not dest.exists(), "Use a fresh private destination")
    bundle, summary = build(**args)
    with dest.open("xb") as stream:
        stream.write(bundle)
    print(json.dumps(dict(summary, archive=record(bundle)), indent=2, sort_keys=True))
