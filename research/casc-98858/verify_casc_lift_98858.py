"""Verify the 98785 to 98858 installed-data delta and the independent-well map inputs."""

import argparse
from contextlib import closing
from hashlib import md5, sha256
import json
from pathlib import Path

from build_attackable_wells_98785 import MODE, SCRIPT, UNIT, catalog, scripts
from literal_inputs_98785 import check, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive

DRAGON = "mods/heroesmapmods/battlegroundmapmods/dragonshire.stormmod/"
CORE = "mods/core.stormmod/base.stormdata/gamedata/"
GAME = "mods/heroesdata.stormmod/base.stormdata/"
ROOTS = (
    (36565480, "869380c17dafcc90ef7bfb55f2f53a9299eb546d442b073de290a1011e0aaaa1"),
    (36569760, "350b2a1a9e80f9ddcf45cde2a07c07d8ee90832fb7f6832b15b94ce46f4201b0"),
)
INDICES = (
    "7b7ecab66a4a3bfc5fd18384a1eb557d7e1bdbb74a8fe9bb37585c646b46c253",
    "d8774f6488b50ce60ac2648ab84adace098b42f03f4f9d8248c47cdb0ae8afe5",
)
FULL_DELTA = "3e97a58372866559350396bd00b40902e4a83c06e05be4d052d8cad76e91ef71"


def rows(data, width):
    result = {}
    for line in data.decode("utf-8-sig").splitlines():
        name, *fields = line.split("\t")
        check(name not in result and len(fields) == width, "Invalid manifest row")
        result[name] = fields
    return result


def in_scope(path):
    return path.endswith(".galaxy") or ("/gamedata/" in path and path.endswith(".xml")) or path.startswith(DRAGON)


def reference(path, fingerprint):
    record = json.loads(path.read_bytes())
    canonical = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    check(sha256(canonical).hexdigest() == fingerprint, "Unexpected reference receipt")
    return record


def verify(old, new, delta, selected, ten_receipt, well_receipt, parent, candidate):
    old_index_path = old / "catalog.private.tsv"
    indices = []
    roots = []
    for directory, root_id, index_sha in zip((old, new), ROOTS, INDICES):
        root = pinned(directory / "root.private.mndx", *root_id)
        roots.append(dict(bytes=len(root), sha256=root_id[1], content_md5=md5(root).hexdigest()))
        indices.append(rows(pinned(directory / "catalog.private.tsv", 835023, index_sha), 2))
    before, after = indices
    full = pinned(delta, 26955, FULL_DELTA)
    all_changes = rows(full, 4)
    added = sum(not r[0] for r in all_changes.values())
    removed = sum(not r[2] for r in all_changes.values())
    changed = len(all_changes) - added - removed
    check((changed, added, removed) == (22, 133, 1), "Unexpected full changes")
    check(before.keys() == after.keys() and len(after) == 5753, "Scoped member names differ")
    manifest_changes = {n: [*before[n], *after[n]] for n in before if before[n] != after[n]}
    check(manifest_changes == {n: r for n, r in all_changes.items() if in_scope(n)}, "Scoped delta differs")
    check(len(manifest_changes) == 8 and all(n.endswith(".xml") and not n.startswith(DRAGON)
                                            for n in manifest_changes), "Unexpected changed files")

    receipt = json.loads((selected / "members.json").read_bytes())
    check((receipt["version"], receipt["root_md5"], receipt["blocked_http_attempts"]) ==
          ("2.57.1.98858", roots[1]["content_md5"], 0), "Wrong installed-data extraction")
    files = selected / "members.private"
    digests = {}
    for entry in receipt["members"]:
        path = entry["casc_path"]
        check(path in after and path not in digests, "Unexpected extraction path")
        data = pinned(files / path, entry["bytes"], entry["sha256"])
        check(after[path] == [md5(data).hexdigest(), str(len(data))], "Extraction disagrees with MNDX")
        digests[path] = {"bytes": len(data), "sha256": entry["sha256"]}
    check(manifest_changes.keys() <= digests.keys(), "Missing changed member")
    ten = reference(ten_receipt, "2e6b15d4ccfb286fb8c66210c8b0488d33970679aee34a6647fcf3e5eac74d7f")
    check(len(ten) == 15 and all(digests[n] == record["98785"] and before[n] == after[n]
                                for n, record in ten.items()), "TEN roster or shared input changed")

    def member(path):
        check(path in digests and before[path] == after[path], "Well input changed")
        return files / path

    # catalog() checks the historical TSV's long-pinned alternate-model row. The line
    # on the independently read current root is identical, as checked by member().
    patches, static = catalog(member(CORE+"unitdata.xml"), member(GAME+"gamedata/unitdata.xml"),
                              member(DRAGON+"base.stormdata/gamedata/unitdata.xml"), member(MODE),
                              old_index_path, member(GAME+"gamedata/behaviordata.xml"))
    prior = reference(well_receipt, "f6ee6391a377a53275eccab957c168761c7ca2f7d3b7a11059a18a465d886efa")
    check(prior["stock_well_records"] == static, "Stock well semantics differ from the prior model")
    pinned(parent, 2226033, prior["parent_sha256"])
    pinned(candidate, prior["candidate_bytes"], prior["candidate_sha256"])
    with closing(MPQArchive(parent)) as p, closing(MPQArchive(candidate)) as c:
        old_units = read_member(p, UNIT)
        check(old_units.count(b"</Catalog>") == 1, "Duplicate catalog root")
        expected_units = old_units.replace(b"</Catalog>", b"    "+b"\r\n    ".join(patches)+b"\r\n</Catalog>")
        expected_script = scripts(read_member(p, SCRIPT), member(GAME+"triggerlibs/gamelib.galaxy"))
        check(read_member(c, UNIT) == expected_units and read_member(c, SCRIPT) == expected_script,
              "Candidate differs from the patch generated using current stock")
    return dict(builds=[98785, 98858], roots=roots, index_sha256=list(INDICES),
                full_delta_sha256=FULL_DELTA, full_delta=dict(changed=changed, added=added, removed=removed),
                scoped_names=len(after), galaxy=sum(n.endswith(".galaxy") for n in after),
                gamedata_xml=sum(n.endswith(".xml") and "/gamedata/" in n for n in after),
                dragon_module=sum(n.startswith(DRAGON) for n in after),
                changed_paths={n: {"old_ckey": r[0], "old_bytes": int(r[1]), "new_ckey": r[2],
                                   "new_bytes": int(r[3])} for n, r in sorted(manifest_changes.items())},
                physical_members=dict(sorted(digests.items())), identical_ten_inputs=sorted(ten),
                well_model=dict(stock_records=static, candidate_sha256=prior["candidate_sha256"],
                                unit_member_sha256=sha256(expected_units).hexdigest(),
                                map_script_sha256=sha256(expected_script).hexdigest()),
                native_playback_verified=False, target_sync_records_derived_here=0)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("old", "new", "delta", "selected", "ten_receipt", "well_receipt", "parent", "candidate"):
        cli.add_argument(key, type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2))
