"""Resolve the 80 current recordings plus three distinct held-out recordings by content."""
from argparse import ArgumentParser
import json
from pathlib import Path

from literal_inputs_98785 import check, digest, pinned
from native_controls_98858 import ROOT

PINS = (12796, "0267cbc661484684e03eb067a45b092a842d0e4703a8b891cb649f9ccb55e09c")
FIRST = "847dd3538c40676a16dd15a0de923add1ff6491796e2d6da8f7d7ec096dd8df4"


def reference(observations):
    profile = json.loads(pinned(observations/"reference-cohort-98858.json", *PINS))
    base, extra = profile["primary"], profile["extra"]
    lengths = profile["bytes_by_sha256"]
    check(profile["build"] == 98858 and profile["root"] == ROOT and
          len(base) == 80 and len(extra) == 3 and digest(json.dumps(base).encode()) == FIRST and
          len(lengths) == 83 and lengths.keys() == set(base + extra), "Recording cohort identity")
    return profile


def recordings(index, observations):
    profile = reference(observations)
    names = json.loads(index.read_bytes())
    check(names.keys() == profile["bytes_by_sha256"].keys(), "Different reference set")
    for group in ("primary", "extra"):
        for key in profile[group]:
            path = Path(names[key])
            pinned(path, profile["bytes_by_sha256"][key], key)
            yield group, key, path


def locate(roots, observations):
    lengths = reference(observations)["bytes_by_sha256"]
    possible = set(lengths.values())
    paths = {}
    for folder in roots:
        check(folder.is_dir(), "A folder of recordings is required")
        for item in folder.rglob("*"):
            if item.is_symlink() or not item.is_file() or item.stat().st_size not in possible:
                continue
            with item.open("rb") as stream:
                if stream.read(4) != b"MPQ\x1b":
                    continue
            key = digest(item.read_bytes())
            if key in lengths:
                paths.setdefault(key, str(item.resolve()))
    check(paths.keys() == lengths.keys(), f"Located {len(paths)} of {len(lengths)} pinned recordings")
    return paths


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("observations", type=Path)
    cli.add_argument("private_index", type=Path)
    cli.add_argument("roots", type=Path, nargs="+")
    a = cli.parse_args()
    paths = locate(a.roots, a.observations)
    with a.private_index.open("xb") as stream:
        stream.write((json.dumps(paths, indent=2, sort_keys=True) + "\n").encode())
    print(f"Verified {len(paths)} distinct current recordings")
