"""Place eight more actual TEN selections in the sparse current stream and emit 49 award pairs."""
from argparse import ArgumentParser
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from audit_ten_hero_map_98858 import PACKAGE, TREES, catalog_trees, compare_trees
from check_talent_selector_path_98858 import historical_choices, reconstruct
from literal_inputs_98785 import SOURCE, check, pinned
from offline_checkpoint_98858 import record
from recorder_form_98858 import PROJECTIONS
from sparse_extension_98858 import baseline, extend
from talent_extension_98858 import CORPUS, cell_coverage, emit, rows_for
from talent_inverse_98858 import read_report
from ten_hero_effects_98858 import ALIAS, CHOICES

BRANCH = "two-hero-talents-v1"
AUDIT = "2fc030094be418f1c9c30f7f8dda1d4c682e5e7da893e7423a6f599cc458adfe"
EFFECTS = "3dc961a1d5dd7a165258d4dbee5db70555c1b1349354b27b795c2f1a0a226ba6"
PARENT = (2242323, "5ef348208cd767b73954e5881e722ecd7e60f6f36a5b6477fce4ed9eeca9584e")
ADDITIONS = {23457: 9, 36521: 11, 50051: 12, 55188: 11, 65350: 14, 67563: 17, 81111: 17, 83327: 21}


def source_names(effect):
    expected = {("Hero"+hero, level, title) for hero, buys in CHOICES.items() for level, title in buys}
    rows = effect["choices"]
    check(len(rows) == len(expected) and {
        ("Hero"+r["hero"], r["level"], r["current"]) for r in rows} == expected, "Other purchases")
    renamed = {r["source"]: r["current"] for r in rows if r["source"] != r["current"]}
    check(renamed == ALIAS, "Other name changes")
    return renamed


def validate(old, prior, after, before_names, names, selection, corpus):
    check(len(selection) == 70 and len(prior) == 41 and len(after) == 49 and
          prior.keys() == before_names.keys() and after.keys() == names.keys() and
          prior.keys() < after.keys() <= selection.keys() and
          {n: after[n] for n in after.keys()-prior.keys()} == ADDITIONS, "Different selection range")
    mapped = {i for i in selection if old["mapping"][i] is not None}
    check(mapped == prior.keys() and {n for n, r in enumerate(old["source"]) if r["_eventid"] == 110}
          == selection.keys(), "Different previous selections")
    prior_events, _ = rows_for(prior, prior, before_names, selection)
    check(all(old["labels"][n] == "parent" and old["rows"][old["mapping"][n]] == prior_events[n] and
              prior[n] == after[n] and names[n] == before_names[n] for n in prior) and
          all(old["labels"][n] == "not_a_command" for n in selection.keys()-prior.keys()), "Prior change")
    cell_coverage(corpus)
    sequence, additions = {}, []
    for n in sorted(ADDITIONS):
        owner, tick, tier, col, talent = names[n]
        evidence = corpus["coordinates"].get(f"{tier}/{col}/{after[n]}", 0)
        check(evidence > 0 and tick == selection[n]["_gameloop"], "Missing tier, column and selector witness")
        sequence.setdefault(owner, []).append((tier, talent))
        additions.append(dict(ordinal=n, loop=tick, tier=tier, column=col, title=talent,
                              source_index=selection[n]["m_index"], selector=after[n],
                              stock_tier_column_index_samples=evidence))
    levels = (1, 4, 7, 10, 13, 16, 20)
    check(len(sequence) == 2 and sorted(sequence.values()) == sorted(
          [(levels.index(lv)+1, label) for lv, label in buys] for buys in CHOICES.values()),
          "Different unlock sequence")
    return additions


def choices(source, historical, parent, package, manifest, selected, observations, old):
    audit = read_report(observations/"audit-ten-hero-map-98858.json", AUDIT)
    check(audit["map_sha256"] == PACKAGE[1] and audit["effective_tree_sha256"] == TREES and
          audit["source_map"] == PARENT[1], "Different audited tree")
    aliases = source_names(read_report(observations/"ten-hero-effects-98858.json", EFFECTS))
    corpus = read_report(observations/"talent-fourth-98858.json", CORPUS)
    pinned(parent, *PARENT)
    pinned(package, *PACKAGE)
    earlier, prior_defined = catalog_trees(parent, manifest, selected, observations/"ten-sphere-reader-98858.json")
    current, defined = catalog_trees(package, manifest, selected, observations/"ten-hero-reader-98858.json")
    compare_trees(earlier, current)
    check(prior_defined == defined, "Definition set changed")
    history, decisions, selection = historical_choices(source, historical)
    original, before, _ = reconstruct(history, decisions, earlier, prior_defined)
    renamed = [(*r[:5], aliases.get(r[4], r[5]), r[-1]) for r in decisions]
    indices, labels, diagnostics = reconstruct(history, renamed, current, defined)
    added = validate(old, original, indices, before, labels, selection, corpus)
    proof = dict(source=SOURCE, map_sha256=PACKAGE[1], resolved_tree_sha256=TREES, effect_comparison=EFFECTS,
                 audit=AUDIT, stock_control_report=CORPUS, original=70, prior=len(original), admitted=len(indices),
                 still_missing=len(selection)-len(indices), additions=added, selector_diagnostics=diagnostics,
                 assumed_source_levels=True, assumed_tiers_enabled=True, effect_execution_verified=False,
                 same_hero_required_for_coordinates=False, native_playback_verified=False)
    return rows_for(indices, indices, labels, selection), rows_for(ADDITIONS, indices, labels, selection), proof


def assemble(old, pairs, extension, proof, stage):
    added, _ = extension
    check(set(added) == set(ADDITIONS) and all(added[n] == pairs[0][n] for n in added),
          "Incorrect selection subset")
    files = emit(stage, *pairs)
    subset = emit(stage/"extension", *extension)
    evidence = dict(proof, files=files, extension=subset)
    data, report = extend(old, added, {n: "parent" for n in added}, {}, BRANCH, evidence)
    check(report["represented"] == 101931 and report["frames"] == 86532 and
          report["unresolved"] == 2068, "Unexpected input counts")
    receipt = dict(report, archive=record(data))
    (stage/"projection.private.zip").write_bytes(data)
    (stage/"receipt.json").write_bytes((json.dumps(receipt, indent=2, sort_keys=True)+"\n").encode())
    return data, receipt


def build(source, historical, parent, package, manifest, selected, observations, projection, output):
    check(not output.exists() and not output.is_symlink(), "Use a fresh destination")
    old = baseline(source, projection, PROJECTIONS[101923])
    inputs = choices(source, historical, parent, package, manifest, selected, observations, old)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"candidate"
        _, report = assemble(old, *inputs, stage)
        check(not output.exists() and not output.is_symlink(), "Destination appeared")
        stage.rename(output)
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "historical", "parent", "package", "manifest", "selected",
                 "observations", "projection", "output"):
        cli.add_argument(name, type=Path)
    print(json.dumps(build(**vars(cli.parse_args())), indent=2, sort_keys=True))
