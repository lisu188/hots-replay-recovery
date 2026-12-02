"""Merge pinned TEN game streams in original source-ordinal order."""

import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from encoders import encode_game_events
from literal_inputs_98785 import CURRENT, ROOT_KEY, check, native_row
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol

WIRE = "game-inputs.private.bin"
LEDGER = "ordinals.private.json"


def fingerprint(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def pinned(path, expected):
    data = path.read_bytes()
    check(fingerprint(data) == expected, "Input length or SHA-256 differs")
    return data


def pinned_receipt(path, expected):
    """Reconstruct the exact pinned public receipt after Git normalizes text line endings."""
    data = path.read_bytes()
    if fingerprint(data) == expected:
        return data
    lf = data.replace(b"\r\n", b"\n")
    for candidate in (lf, lf.replace(b"\n", b"\r\n")):
        if fingerprint(candidate) == expected:
            return candidate
    raise ValueError("Receipt length or SHA-256 differs")


def source_identities(source, expected):
    pinned(source, expected)
    protocol = load_protocol(41810)
    with closing(MPQArchive(source)) as archive:
        header = protocol.decode_replay_header(archive.header["user_data_header"]["content"])
        version = header["m_version"]
        check(
            (version["m_build"], version["m_baseBuild"], header["m_dataBuildNum"]) == (41810,) * 3,
            "Unexpected historical replay",
        )
        raw = archive.read_file("replay.game.events")
    identities = []
    bits = 0
    for event in protocol.decode_replay_game_events(raw):
        identities.append(identity(event))
        bits += event["_bits"]
    check(bits == len(raw) * 8, "Historical stream did not fully parse")
    return identities


def identity(event):
    return (event["_gameloop"], event["_eventid"], event["_userid"]["m_userId"])


def decode_current(wire, ledger, source, protocol):
    rows = {}
    previous_tick, previous_ordinal, bits = 0, -1, 0
    native = []
    for triple, event, physical in zip(
        ledger, protocol.decode_replay_game_events(wire), iter_game_events(wire), strict=True
    ):
        check(
            isinstance(triple, list) and len(triple) == 3 and all(type(k) is int for k in triple),
            "Invalid ledger entry",
        )
        ordinal, tick, kind = triple
        check(previous_ordinal < ordinal < len(source), "Repeated, reordered, or out-of-range ordinal")
        check(
            (tick, kind) == identity(event)[:2] and identity(event) == source[ordinal],
            "Target identity differs from original user, tick or event type",
        )
        bits += event.pop("_bits")
        frame = native_row(event, previous_tick, protocol)
        check(frame == physical.event, "Native target reader disagrees")
        native.append(frame)
        rows[ordinal] = event
        previous_ordinal, previous_tick = ordinal, tick
    check(
        bits == len(wire) * 8
        and native_encode(native) == wire
        and encode_game_events(list(rows.values()), protocol) == wire,
        "Input failed exact physical recovery",
    )
    return rows


def extend(known, incoming):
    for ordinal, row in incoming.items():
        if ordinal in known:
            check(known[ordinal] == row, "Conflicting target payloads at source ordinal " + str(ordinal))
        else:
            known[ordinal] = row


def validate_talents(receipt_path, folder, branch, expected_map, source):
    raw = pinned_receipt(receipt_path, branch["talent_receipt"])
    info = json.loads(raw)
    check(
        info["target_build"] == CURRENT
        and info["target_root_key"] == ROOT_KEY
        and info["source_sha256"] == source["sha256"]
        and info["map_sha256"] == expected_map["sha256"],
        "Talent source or target map differs",
    )
    game = info["game"]
    for key, name in (("wire", "game"), ("ledger", "ledger")):
        check(
            branch[key] == {"bytes": game[name + "_bytes"], "sha256": game[name + "_sha256"]},
            "Talent branch differs",
        )
    awards = (folder / "talent-awards.sparse.private.bin").read_bytes()
    check(sha256(awards).hexdigest() == game["award_sha256"], "Sparse tracker awards differ")
    return {
        "game_rows": game["projected_inputs"],
        "awards": game["awards"],
        "award_file": fingerprint(awards),
        "map_sha256": info["map_sha256"],
        "parent_sha256": game["parent_sha256"],
        "talent_receipt": fingerprint(raw),
    }


def map_transition(spec, current, previous, receipt):
    if "parent_map" not in spec:
        check(previous is None and receipt is None, "Undeclared map transition")
        return None
    check(previous is not None and receipt is not None, "Missing parent map or map transition receipt")
    pinned(previous, spec["parent_map"])
    data = pinned_receipt(receipt, spec["map_delta_receipt"])
    transition = json.loads(data)
    check(
        transition["target_build"] == CURRENT
        and transition["parent_sha256"] == spec["parent_map"]["sha256"]
        and transition["candidate_sha256"] == spec["map"]["sha256"]
        and transition["candidate_bytes"] == spec["map"]["bytes"],
        "Map transition identities differ",
    )
    with closing(MPQArchive(previous)) as before, closing(MPQArchive(current)) as after:
        manifest = before.read_file("(listfile)")
        check(after.read_file("(listfile)") == manifest, "Map membership changed")
        names = manifest.decode().splitlines()
        check(len(names) == len(set(names)), "Duplicate map member")
        changed = {}
        for name in names:
            left, right = read_member(before, name), read_member(after, name)
            if left != right:
                changed[name] = {"before": sha256(left).hexdigest(), "after": sha256(right).hexdigest()}
    check(
        changed == transition["changed_members"]
        and sorted(changed) == sorted(spec["changed_map_members"])
        and len(names) - len(changed) == transition["unchanged_members"],
        "Map changes differ from branch evidence",
    )
    return {
        "from": spec["parent_map"],
        "to": spec["map"],
        "delta_receipt": fingerprint(data),
        "changed_members": sorted(changed),
        "unchanged_members": len(names) - len(changed),
    }


def build(spec, folders, source_path, map_path, binding, output, parent_map=None, map_delta=None):
    check(not output.exists(), "Use a fresh output directory")
    check(spec["build"] == CURRENT and spec["target_root_key"] == ROOT_KEY, "Unknown target build or root")
    pinned(map_path, spec["map"])
    lineage = map_transition(spec, map_path, parent_map, map_delta)
    source = source_identities(source_path, spec["source"])
    check(len(source) == spec["source_rows"], "Source game population differs")
    protocol = target_protocol()
    union, branch_indices, reads, stats = {}, {}, {}, {}
    talent = None
    names = [b["name"] for b in spec["inputs"]]
    check(
        len(names) == len(set(names)) and set(names) == set(folders), "Missing, duplicate, or extra branch"
    )
    for branch in spec["inputs"]:
        name, folder = branch["name"], folders[branch["name"]]
        wire = pinned(folder / WIRE, branch["wire"])
        entries = json.loads(pinned(folder / LEDGER, branch["ledger"]))
        rows = decode_current(wire, entries, source, protocol)
        check(len(rows) == branch["rows"], "Branch population differs")
        required = set()
        for parent in branch["parents"]:
            check(
                parent in branch_indices and branch_indices[parent] <= rows.keys(),
                "Missing required parent rows",
            )
            required.update(branch_indices[parent])
        for separate in branch["disjoint_from"]:
            check(
                separate in branch_indices and not branch_indices[separate].intersection(rows),
                "Declared separate branches overlap",
            )
        extra = set(rows) - required
        if branch.get("added_types") is not None:
            check(
                set(rows[i]["_eventid"] for i in extra) <= set(branch["added_types"]),
                "Unexpected added class",
            )
        check(len(extra) == branch["beyond_parents"], "Delta from declared parents differs")
        common = set(rows).intersection(union)
        extend(union, rows)
        indices = set(rows)
        branch_indices[name], reads[name] = indices, branch["wire"]
        stats[name] = {
            "rows": len(rows),
            "above_declared_parents": len(extra),
            "already_present": len(common),
            "new_to_union": len(rows) - len(common),
            "wire": branch["wire"],
            "ledger": branch["ledger"],
        }
        if "talent_receipt" in branch:
            check(talent is None and binding is not None, "Missing or duplicate target talent receipt")
            talent = validate_talents(binding, folder, branch, spec["map"], spec["source"])
            check(talent["game_rows"] == len(rows), "Unexpected talent game count")
            check(
                branch["physical_parent"] in branch["parents"]
                and reads[branch["physical_parent"]]["sha256"] == talent["parent_sha256"],
                "Talent ancestry differs",
            )
    if binding is not None:
        check(talent is not None, "Supplied talent receipt was unused")
    order = sorted(union)
    rows = [union[i] for i in order]
    joined = encode_game_events(rows, protocol)
    triples = [[i, union[i]["_gameloop"], union[i]["_eventid"]] for i in order]
    ordinal_wire = json.dumps(triples, separators=(",", ":")).encode()
    actual = decode_current(joined, triples, source, protocol)
    check(actual == union, "Union failed physical round trip")
    for name, indices in branch_indices.items():
        reconstructed = encode_game_events([actual[i] for i in sorted(indices)], protocol)
        check(
            fingerprint(reconstructed) == reads[name]
            and reconstructed == (folders[name] / WIRE).read_bytes(),
            "Could not recover every byte of a constituent stream",
        )
    prefix = next((i for i in range(len(source)) if i not in actual), len(source))
    with TemporaryDirectory(dir=output.parent) as tmp:
        directory = Path(tmp) / "stage"
        directory.mkdir()
        (directory / WIRE).write_bytes(joined)
        (directory / LEDGER).write_bytes(ordinal_wire)
        directory.rename(output)
    return {
        "build": CURRENT,
        "target_root_key": ROOT_KEY,
        "map": spec["map"],
        "map_transition": lineage,
        "source": spec["source"],
        "branches": stats,
        "talents": talent,
        "source_rows": len(source),
        "game_rows": len(order),
        "additional_rows_vs_baseline": len(order) - len(branch_indices[spec.get("baseline", names[0])]),
        "omitted_rows": len(source) - len(order),
        "continuous_rows": prefix,
        "continuous_last_loop": source[prefix - 1][0] if prefix else None,
        "first_missing": list(source[prefix][:2]) if prefix < len(source) else None,
        "by_event_id": dict(sorted(Counter(r["_eventid"] for r in rows).items())),
        "wire": fingerprint(joined),
        "ledger": fingerprint(ordinal_wire),
        "zero_conflicting_ordinals": True,
        "all_constituent_wires_recovered": True,
        "verified_target_sync_records": 0,
        "target_execution_verified": False,
    }


def assignments(values):
    results = {}
    for item in values:
        name, sep, path = item.partition("=")
        check(sep and name and path and name not in results, "Expected unique name=directory bindings")
        results[name] = Path(path)
    return results


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("manifest", "source", "map", "output"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--input", action="append", default=[], metavar="NAME=DIRECTORY")
    cli.add_argument("--talent-receipt", type=Path)
    cli.add_argument("--parent-map", type=Path)
    cli.add_argument("--map-delta", type=Path)
    args = cli.parse_args()
    result = build(
        json.loads(args.manifest.read_bytes()),
        assignments(args.input),
        args.source,
        args.map,
        args.talent_receipt,
        args.output,
        args.parent_map,
        args.map_delta,
    )
    print(json.dumps(result, indent=2))
