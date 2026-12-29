"""Compare TEN's projected setup with every recording of the 98858 cohort.

Two questions are answered. Does an ordered resource list always come with the same pair of checksums? And which values
of the projected setup occur in no current recording? The cohort contains only tournament games, so three public Quick
Matches of later builds show which of those values belong to TEN's own mode.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from literal_inputs_98785 import SOURCE, check, digest, pinned

SETUP = "b190c33898a0a81e47658295eb11cc61272e885055e0f0485b75fdf8c9097532"  # setup/setup-parts.json at 28,414 inputs
# These belong to one match or one map, so a difference says nothing about the projection.
PER_MATCH = {"m_cacheHandles", "m_gameCacheName", "m_mapAuthorName", "m_mapFileName", "m_mapFileSyncChecksum",
             "m_mapSizeX", "m_mapSizeY", "m_modFileSyncChecksum", "m_randomValue"}
ABSENT = "absent"


def fields(description):
    """Flatten a game description to {name: value}. Slot fields keep the values of all slots in order."""
    found = {k: v for k, v in description.items() if k not in PER_MATCH | {"m_gameOptions", "m_slotDescriptions"}}
    found.update({"m_gameOptions." + k: v for k, v in description["m_gameOptions"].items()})
    slots = description["m_slotDescriptions"]
    found.update({"m_slotDescriptions." + k: [slot[k] for slot in slots] for k in slots[0]})
    return found


def shown(value):
    return json.dumps(value) if isinstance(value, (list, tuple)) else value


def without_example(target, source, cohort, quick=()):
    """List every target value that no recording contains, with its origin and the builds of matching Quick Matches."""
    rows = []
    for name, value in sorted(target.items()):
        seen = Counter(json.dumps(d.get(name, ABSENT)) for d in cohort)
        if json.dumps(value) not in seen:
            before = source.get(name, ABSENT)
            rows.append(dict(field=name, target=shown(value), in_2016=shown(before), kept_from_2016=before == value,
                             in_current_recordings=[shown(json.loads(v)) for v, _ in seen.most_common(3)],
                             in_quick_matches=[build for build, d in quick if json.dumps(d.get(name, ABSENT)) == json.dumps(value)]))
    return rows


def checksum_pairs(rows):
    """Group (handles, mod checksum, map checksum, title) by ordered resource list and require one pair for each."""
    lists = defaultdict(list)
    for handles, mod, area, title in rows:
        lists[handles].append((mod, area, title))
    found = []
    for handles, group in sorted(lists.items(), key=lambda x: (-len(x[1]), x[0])):
        pairs = {(mod, area) for mod, area, _ in group}
        check(len(pairs) == 1, "One resource list comes with different checksums")
        (mod, area), = pairs
        found.append(dict(recordings=len(group), titles=sorted({t for _, _, t in group}), resources=len(handles),
                          mod_checksum=hex(mod), map_checksum=hex(area)))
    check(len({(r["mod_checksum"], r["map_checksum"]) for r in found}) == len(found), "Two resource lists share their checksums")
    return found


def measure(source, setup, index, quick, observations):
    from conditional_lobby_98858 import QUICK
    from mpq_mixed_sectors import read_member
    from mpq_reader import MPQArchive
    from opening_birth_wire import target_protocol
    from project_resource_setup_98785 import render
    from protocol_loader import load_protocol
    from reference_cohort_98858 import PINS, recordings

    def description(data):
        return data["m_syncLobbyState"]["m_gameDescription"]

    def mode(protocol, archive):
        """Who may join, how heroes are picked, and when the game starts: `Amm`, `stan`, `fcfs` mean Quick Match."""
        scope = protocol.decode_replay_attributes_events(read_member(archive, "replay.attributes.events"))["scopes"][16]
        return [scope[k][0]["value"].decode("ascii") for k in (3009, 4010, 4018)]
    check(digest(source.read_bytes()) == SOURCE and digest(setup.read_bytes()) == SETUP, "Different source or projected setup")
    target = target_protocol()
    with closing(MPQArchive(source)) as archive:
        old = load_protocol(41810)
        before, own_mode = description(old.decode_replay_initdata(read_member(archive, "replay.initData"))), mode(old, archive)
    projected = description(target.decode_replay_initdata(render(json.loads(setup.read_bytes()), 0)))
    rows, cohort = [], []
    for _, key, path in recordings(index, observations):
        check(digest(path.read_bytes()) == key, "Different recording")
        with closing(MPQArchive(path)) as archive:
            found = description(target.decode_replay_initdata(read_member(archive, "replay.initData")))
            title = target.decode_replay_details(read_member(archive, "replay.details"))["m_title"].decode("utf-8")
        cohort.append(fields(found))
        rows.append((tuple(h.hex() for h in found["m_cacheHandles"]), found["m_modFileSyncChecksum"],
                     found["m_mapFileSyncChecksum"], title))
    names, matches = json.loads(quick.read_bytes()), []
    check(names.keys() == QUICK.keys(), "Different Quick Matches")
    for key, (build, size) in sorted(QUICK.items(), key=lambda x: x[1]):
        pinned(Path(names[key]), size, key)
        protocol = target if build > 96477 else load_protocol(build)
        with closing(MPQArchive(Path(names[key]))) as archive:
            check(mode(protocol, archive) == own_mode, "TEN and the Quick Match have different modes")
            matches.append((build, fields(description(protocol.decode_replay_initdata(read_member(archive, "replay.initData"))))))
    own = tuple(h.hex() for h in projected["m_cacheHandles"])
    lists = {row[0] for row in rows}
    check(own not in lists, "A recording uses the adapted map")
    return dict(format="setup-cohort-v1", source_sha256=SOURCE, cohort_sha256=PINS[1], recordings=len(rows),
                resource_lists=checksum_pairs(rows),
                adapted_map=dict(resources=len(own), recordings_with_the_same_list=0, mod_checksum=None,
                                 leading_resources_shared_with_every_recording=next(
                                     (i for i, h in enumerate(own) if any(x[i:i + 1] != (h,) for x in lists)), len(own))),
                fields_compared=len(fields(projected)), mode_attributes=own_mode, quick_matches=[build for build, _ in matches],
                values_without_a_current_example=without_example(fields(projected), fields(before), cohort, matches))


def main():
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("source", "setup", "index", "quick", "observations"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--output", type=Path)
    args = vars(cli.parse_args())
    output = args.pop("output")
    text = json.dumps(measure(**args), indent=2, sort_keys=True) + "\n"
    if output:
        with output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
    print(text, end="")


if __name__ == "__main__":
    main()
