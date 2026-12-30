"""Reconstruct the paired TEN input and tracker events from seven physical 98858 references."""
from argparse import ArgumentParser
from bisect import bisect_left
from collections import Counter
import json
from pathlib import Path

from audit_gate_order_98858 import recorder_image
from audit_recorder_form_98858 import audit as check_recorder
from audit_sparse_extension_98858 import read_checked
from audit_talent_extension_98858 import CONTROL, CONTROLS, WITNESS, forward
from audit_ten_hero_map_98858 import PACKAGE
from build_locust_swarm_98785 import OLD, Q
from check_talent_selector_path_98858 import reproduce
from combined_first_purchases import ALIAS
from encoders import encode_game_events
from literal_inputs_98785 import check, digest, pinned
from offline_checkpoint_98858 import record
from opening_birth_wire import target_protocol
from recorder_form_98858 import PROJECTIONS, RULES
from sparse_extension_98858 import baseline
from talent_path_98785 import catalogs, project, roster_trees
from ten_hero_effects_98858 import ALIAS as CHANGED
from ten_hero_talents_98858 import ADDITIONS, BRANCH

RECORDER = (16851383, "c8d31806cdbb49fa2dadd8314adbe3ad23149555ced79be5f363dd7ccc7d4225")


def witnesses(roster, recordings, stock):
    sources = {digest(f.read_bytes()): f for f in recordings}
    check(sources.keys() == CONTROLS.keys() and len(recordings) == len(sources), "Reference mismatch")
    trees = roster_trees([roster], 98858)
    check(all(trees[h] == t for h, t in stock.items()), "Inconsistent base trees")
    counts, matches = {}, set()
    for key in sorted(sources):
        meta, picks = forward((sources[key], key, CONTROLS[key], trees))
        check(meta["sha256"] == key and [p for p in picks if p[2:4] == (2, 4)] ==
              ([WITNESS] if key == CONTROL else []), "Unexpected fourth column")
        counts[key] = meta["physical_pairs"]
        matches.update(picks)
    check(sum(counts.values()) == 447 and counts[CONTROL] == 70, "Changed physical tally")
    return counts, matches


def pairs(source, historical, package, manifest, selected, reader, roster, recordings):
    pinned(package, *PACKAGE)
    folder = selected/"members.private"
    base = folder/"mods/heroesdata.stormmod/base.stormdata"
    stock, patched, defined = catalogs(package, manifest, folder, base/"triggerlibs/gamelib.galaxy", reader)
    counts, matches = witnesses(roster, recordings, stock)
    events, awards, rows = project(source, historical, patched, defined, matches, {**ALIAS, OLD: Q, **CHANGED})
    return counts, events, awards, rows


def check_stream(rows, mapping, events):
    positions = [mapping[i] for i in sorted(events)]
    check(positions == [i for i, row in enumerate(rows) if row["_eventid"] == 110],
          "Different number or order of selections")
    for n, pos in zip(sorted(events), positions, strict=True):
        check({k: v for k, v in rows[pos].items() if k != "_bits"} == events[n], "Wrong selector or owner")


def inverse(previous, current, events, additions):
    prior, old_rows, before, previous_labels, releases = recorder_image(previous)
    actual, rows, mapping, labels, after = recorder_image(current)
    check_stream(rows, mapping, events)
    inserted = [mapping[n] for n in sorted(additions)]
    check(len(mapping) == len(before) == len(labels) == len(previous_labels) == 104257 and
          all(before[n] is None and previous_labels[n] == "not_a_command" and labels[n] == "parent"
              for n in additions) and len(rows) == len(old_rows)+len(inserted), "Other recorder changes")

    def undo(i):
        if i is None:
            return None
        check(i not in inserted, "New selection shared by another input")
        return i-bisect_left(inserted, i)

    check([[undo(j), *reason] for j, *reason in after] == releases, "Other releases")
    check(all((labels[k], undo(n)) == (previous_labels[k], before[k]) for k, n in enumerate(mapping)
              if k not in additions), "Other recorder assignment changed")
    restored = [e for j, e in enumerate(rows) if j not in inserted]
    check(restored == old_rows or all({k: v for k, v in a.items() if k != "_bits"} ==
          {k: v for k, v in b.items() if k != "_bits"} for a, b in zip(restored, old_rows, strict=True)),
          "Other recorder event changed")
    check(encode_game_events(restored, target_protocol()) == prior, "Did not restore earlier recorder bytes")
    return dict(prior_frames=len(restored), frames=len(rows), input_bytes_restored=len(prior),
                current_bytes=len(actual), unchanged_releases=len(releases))


def validate(group, delta, counts, events, awards, rows):
    check(len(rows) == 70 and len(events) == len(awards) == 49 and
          {r["source_ordinal"] for r in rows if r["result"] == "projected"} == events.keys(),
          "Different award count")
    changes = {n: events[n] for n in sorted(ADDITIONS)}
    check(delta["changes"] == [[i, "not_a_command", "parent"] for i in changes] and
          delta["extra"] == changes and not delta["pairs"], "Different input changes")
    check_stream(delta["rows"], delta["mapping"], events)
    selected = [a for n, a in zip(sorted(events), awards, strict=True) if n in changes]
    files = reproduce(events, awards, group)
    extra = reproduce(changes, selected, group/"extension")
    proof = delta["report"]["evidence"]
    check(proof["files"] == files and proof["extension"] == extra and
          proof["map_sha256"] == PACKAGE[1], "Different selection artifacts")
    for changed in proof["additions"]:
        row, = [r for r in rows if r["source_ordinal"] == changed["ordinal"]]
        check((row["target_talent"], row["source_index"], row["target_index"], row["target_tier"],
               row["target_column"]) == (changed["title"], changed["source_index"], changed["selector"],
               changed["tier"], changed["column"]), "Incorrect reported selector")
    check([r["ordinal"] for r in proof["additions"]] == list(changes), "Other reported selection changes")
    return dict(pairs=len(events), files=files, extension=extra, reference_counts=counts,
                breakdown=Counter(row["result"] for row in rows),
                new_exact_hero_picks_in_seven=sorted(r["source_ordinal"] for r in rows
                                                   if r["source_ordinal"] in changes and r["native_exact_pick"]),
                earlier_bytes_restored=delta["restored_bytes"], sparse_frames_checked=delta["native_frames"])


def audit(source, historical, package, manifest, selected, roster, observations, previous, group,
          old_recorder, recorder, recordings):
    old = baseline(source, previous, PROJECTIONS[101923])
    raw = pinned(group/"projection.private.zip", *PROJECTIONS[101931])
    delta = read_checked(raw, old, BRANCH)
    check(json.loads((group/"receipt.json").read_bytes()) == dict(delta["report"], archive=record(raw)),
          "External receipt differs from embedded receipt")
    control = pairs(source, historical, package, manifest, selected,
                    observations/"ten-hero-reader-98858.json", roster, recordings)
    checks = validate(group, delta, *control)
    result = check_recorder(source, group/"projection.private.zip", recorder, observations/RULES)
    undo = inverse(pinned(old_recorder, *RECORDER), recorder.read_bytes(), control[1], ADDITIONS)
    return dict(archive=record(raw), paired_streams=checks, recorder=result, inverse=undo,
                historical_levels_assumed=True, retained_original_sync=308,
                target_sync_values=0, simulation_verified=False, native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "historical", "package", "manifest", "selected", "roster", "observations",
                 "previous", "group", "old_recorder", "recorder"):
        cli.add_argument(name, type=Path)
    cli.add_argument("recordings", type=Path, nargs=len(CONTROLS))
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
