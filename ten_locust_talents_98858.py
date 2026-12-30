"""Add Locust Brood and Locust Nest to the 49-choice TEN candidate."""
from argparse import ArgumentParser
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from audit_ten_locust_map_98858 import CANDIDATE, trees
from check_talent_selector_path_98858 import historical_choices, reconstruct, reproduce
from literal_inputs_98785 import SOURCE, check, digest, pinned
from offline_checkpoint_98858 import record
from recorder_form_98858 import PROJECTIONS
from sparse_extension_98858 import baseline, extend
from talent_extension_98858 import CORPUS, cell_coverage, emit, rows_for
from talent_inverse_98858 import read_report
from ten_hero_effects_98858 import ALIAS
from ten_hero_talents_98858 import PACKAGE, catalog_trees
from ten_locust_data_98858 import BROOD, NEST, OLD_BROOD

BRANCH = "locust-purchases-v1"
AUDIT = "a031992e30e96ab2b5931197dc359a268b0fa10c7b51d49c84c724d6894ceb92"
EARLIER = "41615bc37a728a76535c66825cdd52ccfa4055835653542d245ffeaf09b3677e"
NEW = {67599: (9, 11946, 6, 3, BROOD), 85330: (9, 15709, 7, 4, NEST)}


def prove_prior(old, original, proposed, previous, current, selection):
    check(len(selection) == 70 and len(original) == 49 and len(proposed) == 51 and
          previous.keys() == original.keys() < proposed.keys() == current.keys() <= selection.keys() and
          proposed.keys()-original.keys() == NEW.keys(), "Different purchase set")
    check(all(current[i] == previous[i] and proposed[i] == original[i] for i in original), "Prior choice changed")
    check({n for n in selection if old["mapping"][n] is not None} == original.keys() and
          all(old["labels"][n] == "not_a_command" for n in selection.keys()-original.keys()),
          "Changed selection coverage")
    for n, (player, tick, tier, col, talent) in NEW.items():
        check(current[n] == (player, tick, tier, col, talent) and
              selection[n]["_userid"]["m_userId"] == 8 and selection[n]["_gameloop"] == tick,
              "Another sender or tier")
    prior = rows_for(original, original, previous, selection)
    check(all(old["rows"][old["mapping"][n]] == r and old["labels"][n] == "parent"
              for n, r in prior[0].items()), "Prior stream disagrees")
    return prior


def coordinates(corpus, proposed, current, selection, tree):
    counts = cell_coverage(corpus)
    samples = []
    for n in sorted(NEW):
        _, tick, t, c, title = current[n]
        hit, = [i for i, v in enumerate(tree) if (v.tier, v.column) == (t, c)]
        check(counts[t, c] > 0 and proposed[n] == hit and tree[hit].talent == title and not tree[hit].requires,
              "No positional support")
        samples.append(dict(ordinal=n, loop=tick, tier=t, column=c, title=title,
                            source_index=selection[n]["m_index"], selector=hit, coordinate_count=counts[t, c],
                            coordinate_and_index_count=corpus["coordinates"].get(f"{t}/{c}/{hit}", 0)))
    check([r["selector"] for r in samples] == [18, 23], "Different map-specific selectors")
    return samples


def translate(old, source, historical, parent, package, manifest, selected, earlier, observations):
    pinned(parent, *PACKAGE)
    pinned(package, *CANDIDATE)
    previous = read_report(earlier/"receipt.json", EARLIER)
    check(previous["archive"] == record(old["raw"]) and previous["evidence"]["map_sha256"] == PACKAGE[1],
          "Different prior map or projection")
    audited = read_report(observations/"audit-ten-locust-map-98858.json", AUDIT)
    check(audited["map_sha256"] == CANDIDATE[1] and audited["prior_map"] == PACKAGE[1] and
          audited["changed_cells"] == 3, "Wrong variant")
    before, base = catalog_trees(parent, manifest, selected, observations/"ten-hero-reader-98858.json")
    after, available = catalog_trees(package, manifest, selected, observations/"ten-locust-reader-98858.json")
    trees(before, after)
    check(base == available, "Different definitions")
    events, choices, selection = historical_choices(source, historical)
    def rebuild(catalog, aliases):
        revised = [(*r[:5], aliases.get(r[4], r[5]), r[-1]) for r in choices]
        return reconstruct(events, revised, catalog, available)
    old_ids, old_names, _ = rebuild(before, ALIAS)
    new_ids, new_names, notes = rebuild(after, {**ALIAS, OLD_BROOD: BROOD})
    prior = prove_prior(old, old_ids, new_ids, old_names, new_names, selection)
    check(reproduce(*prior, earlier) == previous["evidence"]["files"], "Changed 49-pair stream")
    additions = coordinates(read_report(observations/"talent-fourth-98858.json", CORPUS),
                            new_ids, new_names, selection, after["HeroAbathur"])
    proof = dict(source=SOURCE, original=70, prior=49, admitted=51, still_missing=19, additions=additions,
                 map_sha256=CANDIDATE[1], prior_receipt=EARLIER, audit=AUDIT, stock_control_report=CORPUS,
                 selector_diagnostics=notes, assumed_source_levels=True, assumed_tiers_enabled=True,
                 same_hero_required_for_coordinates=False, native_playback_verified=False,
                 effect_execution_verified=False)
    return rows_for(new_ids, new_ids, new_names, selection), rows_for(NEW, new_ids, new_names, selection), proof


def place(old, pairs, new, proof, stage):
    files = emit(stage, *pairs)
    additions = emit(stage/"extension", *new)
    evidence = dict(proof, files=files, extension=additions)
    check(all(new[0][i] == pairs[0][i] for i in NEW), "Different extra rows")
    data, report = extend(old, new[0], {n: "parent" for n in new[0]}, {}, BRANCH, evidence)
    check((report["represented"], report["frames"], report["unresolved"]) == (101933, 86534, 2066),
          "Unexpected stream counts")
    receipt = dict(report, archive=record(data))
    (stage/"projection.private.zip").write_bytes(data)
    (stage/"receipt.json").write_bytes((json.dumps(receipt, indent=2, sort_keys=True)+"\n").encode())
    return data, receipt


def build(source, historical, parent, package, manifest, selected, earlier, observations, output):
    check(not output.exists() and not output.is_symlink(), "Use a fresh destination")
    old = baseline(source, earlier/"projection.private.zip", PROJECTIONS[101931])
    delta = translate(old, source, historical, parent, package, manifest, selected, earlier, observations)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"candidate"
        _, report = place(old, *delta, stage)
        check(not output.exists() and not output.is_symlink(), "Destination appeared")
        stage.rename(output)
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "historical", "parent", "package", "manifest", "selected",
                 "earlier", "observations", "output"):
        cli.add_argument(name, type=Path)
    print(json.dumps(build(**vars(cli.parse_args())), indent=2, sort_keys=True))
