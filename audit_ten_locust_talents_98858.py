"""Independent forward reconstruction of the 51 awards and both recorder streams."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from audit_recorder_form_98858 import audit as check_recorder
from audit_sparse_extension_98858 import read_checked
from audit_talent_extension_98858 import CONTROLS
from audit_ten_hero_talents_98858 import check_stream, inverse, witnesses
from audit_ten_locust_map_98858 import CANDIDATE
from build_locust_swarm_98785 import OLD, Q
from check_talent_selector_path_98858 import reproduce
from combined_first_purchases import ALIAS
from literal_inputs_98785 import SOURCE, check, pinned
from offline_checkpoint_98858 import record
from recorder_form_98858 import PROJECTIONS, RULES
from sparse_extension_98858 import baseline
from talent_path_98785 import catalogs, project
from ten_hero_effects_98858 import ALIAS as RENAMED
from ten_locust_data_98858 import BROOD, OLD_BROOD
from ten_locust_talents_98858 import BRANCH, NEW
from ten_locust_trace_98858 import RECORDER


def forward(source, historical, package, manifest, selected, roster, reader, recordings):
    pinned(package, *CANDIDATE)
    folder = selected/"members.private"
    base = folder/"mods/heroesdata.stormmod/base.stormdata"
    stock, patched, defined = catalogs(package, manifest, folder, base/"triggerlibs/gamelib.galaxy", reader)
    counts, matches = witnesses(roster, recordings, stock)
    events, awards, rows = project(source, historical, patched, defined, matches,
                                   {**ALIAS, OLD: Q, **RENAMED, OLD_BROOD: BROOD})
    return counts, events, awards, rows


def validate(group, delta, counts, events, awards, rows):
    check(len(rows) == 70 and len(events) == len(awards) == 51 and
          {r["source_ordinal"] for r in rows if r["result"] == "projected"} == events.keys(),
          "Different selection range")
    changed = {n: events[n] for n in sorted(NEW)}
    check(delta["changes"] == [[i, "not_a_command", "parent"] for i in changed] and
          delta["extra"] == changed and not delta["pairs"], "Different input changes")
    check_stream(delta["rows"], delta["mapping"], events)
    chosen = [a for n, a in zip(sorted(events), awards, strict=True) if n in changed]
    files = reproduce(events, awards, group)
    extra = reproduce(changed, chosen, group/"extension")
    proof = delta["report"]["evidence"]
    check(proof["files"] == files and proof["extension"] == extra and
          proof["map_sha256"] == CANDIDATE[1], "Different award data")
    check([r["ordinal"] for r in proof["additions"]] == list(changed), "Different insertion order")
    for item in proof["additions"]:
        detail, = [r for r in rows if r["source_ordinal"] == item["ordinal"]]
        check(detail["hero"] == "HeroAbathur" and detail["target_talent"] == item["title"]
              and detail["source_index"] == item["source_index"] and detail["target_index"] == item["selector"]
              and (detail["target_tier"], detail["target_column"]) == (item["tier"], item["column"]),
              "Name, selector or tier differs")
    return dict(pairs=len(events), files=files, extension=extra, reference_counts=counts,
                breakdown=Counter(row["result"] for row in rows), earlier_bytes_restored=delta["restored_bytes"],
                sparse_frames_checked=delta["native_frames"])


def audit(source, historical, package, manifest, selected, roster, observations, previous, group,
          old_recorder, recorder, recordings):
    prior = baseline(source, previous, PROJECTIONS[101931])
    raw = pinned(group/"projection.private.zip", *PROJECTIONS[101933])
    delta = read_checked(raw, prior, BRANCH)
    check(json.loads((group/"receipt.json").read_bytes()) == dict(delta["report"], archive=record(raw)),
          "External receipt differs from embedded receipt")
    control = forward(source, historical, package, manifest, selected, roster,
                      observations/"ten-locust-reader-98858.json", recordings)
    checks = validate(group, delta, *control)
    undo = inverse(pinned(old_recorder, *RECORDER), recorder.read_bytes(), control[1], NEW)
    del delta, prior
    result = check_recorder(source, group/"projection.private.zip", recorder, observations/RULES)
    return dict(source=SOURCE, build=98858, map_sha256=CANDIDATE[1], archive=record(raw),
                paired_streams=checks, recorder=result, inverse=undo, purchases=control[3],
                historical_levels_assumed=True, retained_original_sync=308,
                target_sync_values=0, simulation_verified=False, native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "historical", "package", "manifest", "selected", "roster", "observations",
                 "previous", "group", "old_recorder", "recorder"):
        cli.add_argument(name, type=Path)
    cli.add_argument("recordings", type=Path, nargs=len(CONTROLS))
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
