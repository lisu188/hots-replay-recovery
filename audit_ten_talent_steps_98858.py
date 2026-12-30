"""Independent forward reconstruction of additional awards and both recorder streams."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from audit_recorder_form_98858 import audit as check_recorder
from audit_sparse_extension_98858 import read_checked
from audit_talent_extension_98858 import CONTROLS
from audit_ten_hero_talents_98858 import check_stream, inverse, witnesses
from build_locust_swarm_98785 import OLD, Q
from check_talent_selector_path_98858 import reproduce
from combined_first_purchases import ALIAS
from literal_inputs_98785 import SOURCE, check, pinned
from offline_checkpoint_98858 import record
from recorder_form_98858 import PROJECTIONS, RULES
from sparse_extension_98858 import baseline
from talent_path_98785 import catalogs, project
from ten_talent_steps_98858 import STEPS


def forward(step, source, historical, package, manifest, selected, roster, reader, recordings):
    pinned(package, *step.module.CANDIDATE)
    folder = selected/"members.private"
    base = folder/"mods/heroesdata.stormmod/base.stormdata"
    stock, patched, defined = catalogs(package, manifest, folder, base/"triggerlibs/gamelib.galaxy", reader)
    counts, matches = witnesses(roster, recordings, stock)
    events, awards, rows = project(source, historical, patched, defined, matches,
                                   {**ALIAS, OLD: Q, **step.aliases, **step.additions})
    return counts, events, awards, rows


def validate(step, group, delta, counts, events, awards, rows):
    check(len(rows) == 70 and len(events) == len(awards) == step.total and
          {r["source_ordinal"] for r in rows if r["result"] == "projected"} == events.keys(),
          "Different selection range")
    changed = {n: events[n] for n in step.ordinals}
    check(delta["changes"] == [[i, "not_a_command", "parent"] for i in changed] and
          delta["extra"] == changed and not delta["pairs"], "Different input changes")
    check_stream(delta["rows"], delta["mapping"], events)
    chosen = [a for n, a in zip(sorted(events), awards, strict=True) if n in changed]
    files = reproduce(events, awards, group)
    extra = reproduce(changed, chosen, group/"extension")
    proof = delta["report"]["evidence"]
    check(proof["files"] == files and proof["extension"] == extra and
          proof["map_sha256"] == step.module.CANDIDATE[1], "Different award data")
    check([r["ordinal"] for r in proof["additions"]] == list(changed), "Different insertion order")
    for item in proof["additions"]:
        detail, = [r for r in rows if r["source_ordinal"] == item["ordinal"]]
        check(detail["hero"] == step.hero and detail["target_talent"] == item["title"]
              and detail["source_index"] == item["source_index"] and detail["target_index"] == item["selector"]
              and (detail["target_tier"], detail["target_column"]) == (item["tier"], item["column"]),
              "Name, selector or tier differs")
    return dict(pairs=len(events), files=files, extension=extra, reference_counts=counts,
                breakdown=Counter(row["result"] for row in rows), earlier_bytes_restored=delta["restored_bytes"],
                sparse_frames_checked=delta["native_frames"])


def audit(variant, source, historical, package, manifest, selected, roster, observations, previous, group,
          old_recorder, recorder, recordings):
    step = STEPS[variant]
    prior = baseline(source, previous, PROJECTIONS[step.prior_inputs])
    raw = pinned(group/"projection.private.zip", *PROJECTIONS[step.inputs])
    delta = read_checked(raw, prior, step.branch)
    check(json.loads((group/"receipt.json").read_bytes()) == dict(delta["report"], archive=record(raw)),
          "External receipt differs from embedded receipt")
    control = forward(step, source, historical, package, manifest, selected, roster,
                      observations/f"ten-{step.name}-reader-98858.json", recordings)
    checks = validate(step, group, delta, *control)
    undo = inverse(pinned(old_recorder, *step.recorder), recorder.read_bytes(), control[1], step.ordinals)
    del delta, prior
    result = check_recorder(source, group/"projection.private.zip", recorder, observations/RULES)
    return dict(source=SOURCE, build=98858, map_sha256=step.module.CANDIDATE[1], archive=record(raw),
                paired_streams=checks, recorder=result, inverse=undo, purchases=control[3],
                historical_levels_assumed=True, retained_original_sync=308,
                target_sync_values=0, simulation_verified=False, native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("variant", choices=STEPS)
    for name in ("source", "historical", "package", "manifest", "selected", "roster", "observations",
                 "previous", "group", "old_recorder", "recorder"):
        cli.add_argument(name, type=Path)
    cli.add_argument("recordings", type=Path, nargs=len(CONTROLS))
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
