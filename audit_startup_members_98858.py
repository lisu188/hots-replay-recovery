"""Audit separate 98858 startup members by rebuilding the 41810 records byte by byte."""
from argparse import ArgumentParser
from contextlib import closing
import json
from pathlib import Path

from literal_inputs_98785 import SOURCE, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_replay_header import decode_header879, encode_header879
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from reference_cohort_98858 import recordings

HEADER, LOAD, STREAM, UNDO = ("user-data-header.bin", "replay.load.info", "replay.resumable.events",
                            "undo.private.json")


def split(raw, legacy):
    """Independent offsets. Retain the encoded length and exact name bytes in each tail."""
    offset, frames = 0, []
    width = 12 if legacy else 8
    while offset < len(raw):
        check(offset+width <= len(raw), "Truncated resumable header")
        head = raw[offset:offset+6]
        size = int.from_bytes(raw[offset+width-2:offset+width], "little")
        end = offset+width+size
        check(end <= len(raw), "Truncated resumable name")
        tail = raw[offset+width-2:end]
        color = raw[offset+6:offset+width-2]
        frames.append((head, color, tail))
        offset = end
    return frames


def check_stream(before, after, colors):
    check(all(type(c) is int and 0 <= c < 2**32 for c in colors), "Color range")
    original, target = split(before, True), split(after, False)
    check(len(original) == len(target) == len(colors), "Resumable record count")
    restored = bytearray()
    for (prefix, removed, tail), (new, empty, suffix), color in zip(original, target, colors, strict=True):
        check(prefix == new and not empty and suffix == tail and removed == color.to_bytes(4, "little"),
              "Modified resumable record or reversed order")
        restored.extend(new+color.to_bytes(4, "little")+suffix)
    check(bytes(restored) == before and len(before) - len(after) == 4*len(colors), "Source round trip")


def inspect(before, files, expected_header):
    undo = json.loads(files[UNDO])
    check(set(undo) == {"header", "colors"} and undo["header"] == before[HEADER].hex(), "Original header undo")
    check(files[LOAD] == before[LOAD] == bytes(52), "Different load information")
    check(files[HEADER] == expected_header, "Different measured header")
    old, new = load_protocol(41810), target_protocol()
    left, right = old.decode_replay_header(before[HEADER]), new.decode_replay_header(files[HEADER])
    for key in ("m_signature", "m_elapsedGameLoops", "m_type", "m_useScaledTime"):
        check(left[key] == right[key], "Original match property")
    check(left["m_elapsedGameLoops"] == 19732 and right["m_ngdpRootKey"]["m_data"].hex() == ROOT and
          right["m_replayCompatibilityHash"] == {"m_data": bytes(16)} and "m_fixedFileHash" in left and
          "m_fixedFileHash" not in right, "Header version dispatch")
    check_stream(before[STREAM], files[STREAM], undo["colors"])


def mutations(files):
    for k, label, offset in ((HEADER, "header", 0), (LOAD, "load information", -1),
                              (STREAM, "loop", 0), (STREAM, "kind", 4), (STREAM, "user", 5),
                              (STREAM, "name length", 6), (STREAM, "name", 8)):
        value = bytearray(files[k])
        value[offset] ^= 1
        yield label, {**files, k: bytes(value)}
    for label, fn in (("truncate", lambda b: b[:-1]), ("trailing byte", lambda b: b+b"\0")):
        yield label, {**files, STREAM: fn(files[STREAM])}
    frames = [a+c for a, _, c in split(files[STREAM], False)]
    j = next(i for i, f in enumerate(frames) if f != frames[0])
    frames[0], frames[j] = frames[j], frames[0]
    yield "physical order", {**files, STREAM: b"".join(frames)}
    undo = json.loads(files[UNDO])
    undo["colors"][0] ^= 1
    yield "recovery color", {**files, UNDO: json.dumps(undo).encode()}
    undo = json.loads(files[UNDO])
    undo["header"] = files[HEADER].hex()
    yield "recovery header", {**files, UNDO: json.dumps(undo).encode()}


def audit(source, index, observations, result):
    pinned(source, 635140, SOURCE)
    with closing(MPQArchive(source)) as arc:
        before = {HEADER: arc.header["user_data_header"]["content"],
                  LOAD: read_member(arc, LOAD), STREAM: read_member(arc, STREAM)}
    files = {f: (result/f).read_bytes() for f in (HEADER, LOAD, STREAM, UNDO)}
    report = json.loads((result/"receipt.json").read_bytes())
    check(report["files"] == {f: dict(bytes=len(b), sha256=digest(b)) for f, b in files.items()} and
          report["source"] == SOURCE and report["target"] == 98858 and report["root"] == ROOT and
          report["target_sync_values"] == 0 and report["playback_verified"] is False, "Receipt mismatch")
    new = decode_header879(files[HEADER])
    check(encode_header879(new) == files[HEADER] and new.value[3] == 19732, "Numeric header")
    normalized, forms, streams, zeros = new.value, set(), 0, 0
    for _, _, path in recordings(index, observations):
        with closing(MPQArchive(path)) as arc:
            view = decode_header879(arc.header["user_data_header"]["content"])
            check(read_member(arc, LOAD) == files[LOAD], "Load member disagrees with control")
            records = split(read_member(arc, STREAM), False)
        measured = view.value
        measured[3] = 19732
        check(measured == normalized and not view.missing_paths and not view.unknown_paths, "Different header")
        streams += 1
        for head, empty, tail in records:
            kind, user = head[4:]
            forms.add((kind, user == 16, len(tail) > 2))
            zeros += kind == 0
    check(streams == 83 and zeros == 34 and forms ==
          {(0, False, True), (1, False, True), (2, False, True), (3, True, False), (5, True, False)},
          "Record forms")
    # Use the independent, lossless field codec to normalize the last control to TEN's elapsed time.
    from native_replay_header import replace_existing_int
    expected = encode_header879(replace_existing_int(view, [3], 19732))
    inspect(before, files, expected)
    refused = []
    for label, changed in mutations(files):
        try:
            inspect(before, changed, expected)
        except ValueError:
            refused.append(label)
        else:
            raise ValueError(f"Undetected change to {label}")
    return dict(target=98858, recordings=streams, type_zero_records=zeros, restored_resumable_bytes=len(before[STREAM]),
                records=len(split(files[STREAM], False)), verified_files=report["files"], refused=refused,
                target_sync_values=0, playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source", "index", "observations", "result"):
        cli.add_argument(key, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
