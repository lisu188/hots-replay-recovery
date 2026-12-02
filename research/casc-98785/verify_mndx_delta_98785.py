"""Verify the complete and gameplay-scoped MNDX differences between 98348 and 98785."""

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from contextlib import closing
from pathlib import Path

from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive


OLD_ROOT = "c3b3c8bc82e3a5a62e550fdde9a40c28"
NEW_ROOT = "3df8639047d04a9cdb8b3afdae20a3d8"
OLD_TSV = "dbcbedbcbfe2e98919c52ef8cc49e312736310e7d50c3dc88ea396941c9084ac"
NEW_TSV = "7b7ecab66a4a3bfc5fd18384a1eb557d7e1bdbb74a8fe9bb37585c646b46c253"
DELTA_TSV = "e8936ca6ad4c1d0132ff7cae9b4a05fa6e7ba57b3850b0af6584b17406f6ed39"
DRAGON = "mods/heroesmapmods/battlegroundmapmods/dragonshire.stormmod/"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def in_scope(path):
    return (path.endswith(".galaxy") or ("/gamedata/" in path and path.endswith(".xml"))
            or path.startswith(DRAGON))


def load_table(path, checksum, pair_count):
    require(hashlib.sha256(path.read_bytes()).hexdigest() == checksum, "Unexpected TSV digest")
    rows = {}
    with path.open(encoding="utf-8", newline="") as src:
        for name, *fields in csv.reader(src, delimiter="\t"):
            require(name not in rows and len(fields) == 2 * pair_count, "Malformed TSV row")
            pairs = []
            for key, size in zip(fields[::2], fields[1::2]):
                if key:
                    require(re.fullmatch("[0-9a-f]{32}", key) and size.isdecimal(), "Invalid content key or size")
                    pairs.append((key, int(size)))
                else:
                    require(size == "" and pair_count == 2, "Invalid absent member")
                    pairs.append(None)
            rows[name] = tuple(pairs)
    return rows


def changes(old, new):
    return {path: (old.get(path, (None,))[0], new.get(path, (None,))[0])
            for path in old.keys() | new.keys() if old.get(path) != new.get(path)}


def counts(delta):
    return dict(Counter("added" if first is None else "removed" if second is None else "changed"
                        for first, second in delta.values()))


def identify_maps(depot_dir, all_delta):
    maps = {path: pair for path, pair in all_delta.items() if path.endswith(".s2ma")}
    require(counts(maps) == {"added": 2, "removed": 2}, "Unexpected depot map delta")
    receipt = json.loads((depot_dir / "members.json").read_bytes())
    added = {path for path, (old, _) in maps.items() if old is None}
    require(receipt["root_md5"] == NEW_ROOT and receipt["blocked_http_attempts"] == 0
            and len(receipt["members"]) == len(added)
            and {r["casc_path"] for r in receipt["members"]} == added, "Wrong depot receipt")
    result = []
    for row in sorted(receipt["members"], key=lambda r: r["casc_path"]):
        filename = depot_dir / "members.private" / row["casc_path"]
        data = filename.read_bytes()
        require(hashlib.sha256(data).hexdigest() == row["sha256"] == filename.stem
                and len(data) == row["bytes"]
                and (hashlib.md5(data).hexdigest(), len(data)) == maps[row["casc_path"]][1],
                "Depot archive differs from MNDX")
        with closing(MPQArchive(filename)) as archive:
            files = read_member(archive, "(listfile)").decode().splitlines()
            string_tables = [name for name in files if "enus." in name.lower()
                             and name.lower().endswith("gamestrings.txt")]
            require(len(string_tables) == 1, "Expected a unique enUS string table")
            lines = read_member(archive, string_tables[0]).decode("utf-8-sig").splitlines()
            names = [line.split("=", 1)[1] for line in lines if line.startswith("DocInfo/Name=")]
            require(len(names) == 1, "Expected a unique enUS DocInfo/Name")
            result.append(dict(sha256=filename.stem, bytes=len(data), enus_docinfo_name=names[0]))
    return result


def verify(old_file, new_file, all_file, all_report, depot_dir):
    old = load_table(old_file, OLD_TSV, 1)
    new = load_table(new_file, NEW_TSV, 1)
    full = load_table(all_file, DELTA_TSV, 2)
    summary = json.loads(all_report.read_bytes())
    require((summary["old_root_md5"], summary["new_root_md5"], summary["tsv_sha256"]) ==
            (OLD_ROOT, NEW_ROOT, DELTA_TSV), "Wrong complete inventory")
    tally = counts(full)
    require(tally == {k: summary[k] for k in ("changed", "added", "removed")}, "Complete delta differs")
    for k, extra in (("old_visited", "removed"), ("new_visited", "added")):
        require(summary[k] == summary["equal"] + tally["changed"] + tally[extra], "Bad global partition")
    subset = changes(old, new)
    require(all(in_scope(p) for p in old.keys() | new.keys()) and subset ==
            {p: d for p, d in full.items() if in_scope(p)}, "Filtered inventories disagree")
    dragon = {p for p in old if p.startswith(DRAGON)}
    require(dragon == {p for p in new if p.startswith(DRAGON)} and dragon.isdisjoint(full),
            "Dragon Shire module changed")
    return dict(complete=summary, scoped_old_paths=len(old), scoped_new_paths=len(new),
                scoped_equal=len(old.keys() & new.keys() - subset.keys()),
                scoped_differences=counts(subset), dragon_module_equal_paths=len(dragon),
                changed_galaxy_files=sorted(p for p in full if p.endswith(".galaxy")),
                added_depot_maps=identify_maps(depot_dir, full), scoped_delta=[
                    dict(path=p, old_ckey=before[0] if before else None,
                         old_bytes=before[1] if before else None,
                         new_ckey=after[0] if after else None,
                         new_bytes=after[1] if after else None)
                    for p, (before, after) in sorted(subset.items())])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("old_file", "new_file", "all_file", "all_report", "depot_dir"):
        cli.add_argument(name, type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2))
