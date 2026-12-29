"""Check the alternative lobby against the raw assignments of every reference."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from conditional_lobby_98858 import ADDED, CANDIDATE, MASK, PARENT, QUICK, VALUES
from literal_inputs_98785 import SOURCE, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from reference_cohort_98858 import recordings

UNKNOWN = 4034, 1


def physical(raw):
    check(raw[:5] == b"\x00\xe7\x03\x00\x00" and len(raw) == 9+int.from_bytes(raw[5:9], "little")*13,
          "Different namespace, count or length")
    result = {}
    for start in range(9, len(raw), 13):
        check(raw[start:start+4] == raw[1:5], "Namespace disagreement")
        key = int.from_bytes(raw[start+4:start+8], "little"), raw[start+8]
        check(key not in result, "Attribute appears twice")
        result[key] = raw[start+9:start+13]
    return result


def roles():
    # Physical four-byte words are little endian.
    return {(i, j): value for ids, value in ((range(4036, 4043), b"tem\x00"),
            (range(4047, 4053), b"sey\x00"), ([4053], bytes(4))) for i in ids for j in range(1, 11)}


def verify(prior, values, mask, files):
    assigned, expected = physical(prior), roles()
    order = list(physical(values))
    after, change = physical(files[CANDIDATE]), physical(files[ADDED])
    check(len(order) == 582 and len(assigned) == 441 and len(expected) == 140 and len(after) == 581 and
          UNKNOWN in order and UNKNOWN not in after, "Incorrect coverage")
    check(change == expected and assigned.keys().isdisjoint(expected) and after == {**assigned, **expected},
          "Conditional words or retained choices differ")
    check(list(after) == [k for k in order if k != UNKNOWN] and list(change) == [k for k in order if k in expected],
          "Different attribute order")
    mask2, values2 = bytearray(mask), bytearray(values)
    check(len(mask) == len(values) == 7575, "Incorrect masked length")
    for pos, k in enumerate(order):
        if k not in expected:
            continue
        start = 18+pos*13
        mask2[start:start+4] = bytes([255])*4
        values2[start:start+4] = expected[k]
    check(files[MASK] == mask2 and files[VALUES] == values2 and
          all((v & m) == prev for v, m, prev in zip(values2, mask, values, strict=True)),
          "Wrong known bits or unauthorized change to the voice field")


def controls(index, quick, observations):
    prior = json.loads(quick.read_bytes())
    check(prior.keys() == QUICK.keys(), "Historical references")
    for sha, (_, size) in QUICK.items():
        path = Path(prior[sha])
        pinned(path, size, sha)
        yield "historical_qm", path
    for group, _, path in recordings(index, observations):
        yield group, path


def probe(changes, result, key, label, offset):
    trial = bytearray(result[key])
    trial[offset] ^= 1
    changes[label] = {**result, key: bytes(trial)}


def audit(parent, index, quick, observations, output):
    with ZipFile(BytesIO(pinned(parent, *PARENT))) as before:
        prior = before.read("lobby/qualified-attributes.bin")
        values = before.read("lobby/layout-values.bin")
        mask = before.read("lobby/layout-mask.bin")
    files = {f: (output/f).read_bytes() for f in (ADDED, CANDIDATE, VALUES, MASK)}
    verify(prior, values, mask, files)
    report = json.loads((output/"receipt.json").read_bytes())
    check(report["files"] == {k: dict(bytes=len(v), sha256=digest(v)) for k, v in files.items()} and
          report["source"] == SOURCE and report["build"] == 98858 and report["root"] == ROOT and
          report["qualified_before"] == report["qualified_after"] == 441 and
          report["conditional_defaults"] == 140 and report["conditional_assignments"] == 581 and
          report["unresolved_even_with_defaults"] == [[999, 4034, 1]] and report["target_sync_values"] == 0 and
          report["authentic_target_lobby"] is False and report["selected_by_historical_server"] is False and
          report["playback_verified"] is False, "Attribution or validation claims differ")
    scores = Counter()
    control_order, expected = list(physical(values)), roles()
    for group, path in controls(index, quick, observations):
        with closing(MPQArchive(path)) as arc:
            actual = physical(read_member(arc, "replay.attributes.events"))
        if group != "historical_qm":
            check(list(actual) == control_order, "Reference order differs")
        check(actual[3009, 16] == (b"mmA\x00" if group == "historical_qm" else b"virP"),
              "Unexpected match type")
        check(all(actual[k] == v for k, v in expected.items()), "Recorded choices disagree")
        scores[group] += len(expected)
    check(scores == {"primary": 11200, "extra": 420, "historical_qm": 420}, "Incomplete controls")
    changes = {}
    voice = 18+13*control_order.index(UNKNOWN)
    for name, pos, label in ((ADDED, 18, "different default"), (CANDIDATE, 5, "field count"),
                             (CANDIDATE, 18, "changed attribute"), (VALUES, voice, "invented voice"),
                             (MASK, voice, "voice mask"), (MASK, -1, "mask"), (ADDED, 17, "scope")):
        probe(changes, files, name, label, pos)
    changes["missing row"] = {**files, CANDIDATE: files[CANDIDATE][:-13]}
    stream = files[ADDED]
    changes["reordered additions"] = {**files, ADDED: stream[:9]+stream[22:35]+stream[9:22]+stream[35:]}
    for label, changed in changes.items():
        try:
            verify(prior, values, mask, changed)
        except ValueError:
            continue
        raise ValueError(f"Undetected {label}")
    return dict(control_words=scores, qualified=441, conditional=140, unknown_even_with_defaults=1,
                changed_bits=sum(b.bit_count() for b in files[MASK])-sum(b.bit_count() for b in mask),
                rejections=list(changes), native_playback_verified=False, authenticated_server_lobby=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("parent", "index", "quick", "observations", "output"):
        cli.add_argument(key, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
