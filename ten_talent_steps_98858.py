"""Translate choices on an audited TEN derivative, retaining prior awards and source ordinals."""
from argparse import ArgumentParser
from dataclasses import dataclass
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from audit_ten_hero_map_98858 import catalog_trees
import audit_ten_kael_map_98858 as kael
from check_talent_selector_path_98858 import historical_choices, reconstruct, reproduce
from literal_inputs_98785 import SOURCE, check, pinned
from offline_checkpoint_98858 import record
from recorder_form_98858 import PROJECTIONS
from sparse_extension_98858 import baseline, extend
from talent_extension_98858 import CORPUS, cell_coverage, emit, rows_for
from talent_inverse_98858 import read_report
from ten_hero_effects_98858 import ALIAS
from ten_kael_trace_98858 import RECORDER
from ten_locust_data_98858 import BROOD, OLD_BROOD


@dataclass(frozen=True)
class Step:
    name: str
    parent: str
    module: object
    audit: str
    trace: str
    prior: str
    recorder: tuple
    hero: str
    ordinals: tuple
    initial_count: int
    prior_inputs: int
    aliases: dict
    additions: dict

    @property
    def branch(self):
        return self.name+"-purchases-v1"

    @property
    def inputs(self):
        return self.prior_inputs+len(self.ordinals)

    @property
    def total(self):
        return self.initial_count+len(self.ordinals)


FIRST = {**ALIAS, OLD_BROOD: BROOD}
KAEL = Step("kael", "locust", kael,
            "add7f37fd4d6aefc7f05aa20e133442d1dccc2358923cc70efc38f2ca8a8a0d2",
            "99a8b886742d64f4ed29381d173f7787b168f8853e617c70575a5fb575afda0c",
            "3a5c2c47eb302d5bdb34592754202f11ffc2e44ae8a7a0d082b0feda901693b4",
            RECORDER, "HeroKaelthas", (25892, 40645, 55612, 65471, 67525, 83965, 84674),
            51, 101933, FIRST, {})
STEPS = {KAEL.name: KAEL}
LEVELS = (1, 4, 7, 10, 13, 16, 20)


def verify(step, old, selection, prior, proposed, trace, corpus, tree):
    original, previous, _ = prior
    current, names, _ = proposed
    check(len(selection) == 70 and len(original) == step.initial_count and len(current) == step.total and
          previous.keys() == original.keys() < current.keys() == names.keys() <= selection.keys() and
          tuple(sorted(current.keys()-original.keys())) == step.ordinals, "Different proposed selection set")
    check(all(current[i] == original[i] and names[i] == previous[i] for i in original), "Prior choice changed")
    check({n for n in selection if old["mapping"][n] is not None} == original.keys() and
          all(old["labels"][n] == "not_a_command" for n in selection.keys()-original.keys()), "Other coverage")
    baseline_pairs = rows_for(original, original, previous, selection)
    check(all(old["rows"][old["mapping"][n]] == r and old["labels"][n] == "parent"
              for n, r in baseline_pairs[0].items()), "Prior stream disagrees")
    cell_coverage(corpus)
    samples = []
    raw = trace["choices"]
    check(len({q["ordinal"] for q in raw}) == len(raw) and len(raw) == 7*len({q["player"] for q in raw}),
          "Ambiguous source choices")
    aliases = {**step.aliases, **step.additions}
    records = {q["ordinal"]: q for q in raw}
    for i, q in records.items():
        check(i in current and selection[i]["m_index"] == q["index"] and
              selection[i]["_gameloop"] == q["loop"] and selection[i]["_userid"]["m_userId"]+1 == q["player"],
              "Other selected actor or timestamp")
        owner, tick, tier, col, title = names[i]
        check((q["player"], q["loop"], LEVELS.index(q["level"])+1, aliases.get(q["talent"], q["talent"])) ==
              (owner, tick, tier, title), "Another skill instead of the recorded choice")
        hit, = [j for j, v in enumerate(tree) if (v.tier, v.column) == (tier, col)]
        check(hit == current[i] and tree[hit].talent == title, "Incorrect indexed skill")
        if i not in step.ordinals:
            continue
        count = corpus["coordinates"].get(f"{tier}/{col}/{hit}", 0)
        check(count > 0, "Missing exact tier, column and selector witness")
        samples.append(dict(ordinal=i, loop=tick, tier=tier, column=col, title=title,
                            source_index=q["index"], selector=hit, coordinate_and_index_count=count))
    samples.sort(key=lambda r: r["ordinal"])
    check(tuple(r["ordinal"] for r in samples) == step.ordinals, "Missing trace")
    return baseline_pairs, samples


def translate(step, old, source, historical, parent, package, manifest, selected, earlier, observations):
    pinned(parent, *step.module.PARENT)
    pinned(package, *step.module.CANDIDATE)
    previous = read_report(earlier/"receipt.json", step.prior)
    check(previous["archive"] == record(old["raw"]) and previous["evidence"]["map_sha256"] == step.module.PARENT[1],
          "Different prior map or projection")
    audited = read_report(observations/f"audit-ten-{step.name}-map-98858.json", step.audit)
    trace = read_report(observations/f"ten-{step.name}-trace-98858.json", step.trace)
    check(audited["map_sha256"] == step.module.CANDIDATE[1] and audited["prior_map"] == step.module.PARENT[1] and
          trace["source"] == SOURCE, "Wrong variant")
    before, base = catalog_trees(parent, manifest, selected, observations/f"ten-{step.parent}-reader-98858.json")
    after, available = catalog_trees(package, manifest, selected, observations/f"ten-{step.name}-reader-98858.json")
    step.module.trees(before, after)
    check(base <= available, "Removed definitions")
    events, choices, selection = historical_choices(source, historical)

    def rebuild(catalog, definitions, aliases):
        revised = [(*r[:5], aliases.get(r[4], r[5]), r[-1]) for r in choices]
        return reconstruct(events, revised, catalog, definitions)

    prior = rebuild(before, base, step.aliases)
    proposed = rebuild(after, available, {**step.aliases, **step.additions})
    corpus = read_report(observations/"talent-fourth-98858.json", CORPUS)
    pairs, additions = verify(step, old, selection, prior, proposed, trace, corpus, after[step.hero])
    check(reproduce(*pairs, earlier) == previous["evidence"]["files"], "Changed prior paired stream")
    ids, labels, notes = proposed
    proof = dict(source=SOURCE, original=70, prior=step.initial_count, admitted=step.total,
                 still_missing=70-step.total, additions=additions, trace=step.trace,
                 map_sha256=step.module.CANDIDATE[1], prior_receipt=step.prior, audit=step.audit,
                 stock_control_report=CORPUS, selector_diagnostics=notes, assumed_source_levels=True,
                 assumed_tiers_enabled=True, same_hero_required_for_coordinates=False,
                 native_playback_verified=False, effect_execution_verified=False)
    return rows_for(ids, ids, labels, selection), rows_for(step.ordinals, ids, labels, selection), proof


def place(step, old, pairs, new, proof, stage):
    files = emit(stage, *pairs)
    additions = emit(stage/"extension", *new)
    evidence = dict(proof, files=files, extension=additions)
    check(all(new[0][i] == pairs[0][i] for i in step.ordinals), "Different extra rows")
    data, report = extend(old, new[0], {n: "parent" for n in new[0]}, {}, step.branch, evidence)
    check((report["represented"], report["frames"], report["unresolved"]) ==
          (step.inputs, len(old["rows"])+len(step.ordinals), 104257-258-step.inputs), "Unexpected stream counts")
    receipt = dict(report, archive=record(data))
    (stage/"projection.private.zip").write_bytes(data)
    (stage/"receipt.json").write_bytes((json.dumps(receipt, indent=2, sort_keys=True)+"\n").encode())
    return data, receipt


def build(variant, source, historical, parent, package, manifest, selected, earlier, observations, output):
    step = STEPS[variant]
    check(not output.exists() and not output.is_symlink(), "Use a fresh destination")
    old = baseline(source, earlier/"projection.private.zip", PROJECTIONS[step.prior_inputs])
    delta = translate(step, old, source, historical, parent, package, manifest, selected, earlier, observations)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"candidate"
        _, report = place(step, old, *delta, stage)
        check(not output.exists() and not output.is_symlink(), "Destination appeared")
        stage.rename(output)
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("variant", choices=STEPS)
    for name in ("source", "historical", "parent", "package", "manifest", "selected",
                 "earlier", "observations", "output"):
        cli.add_argument(name, type=Path)
    print(json.dumps(build(**vars(cli.parse_args())), indent=2, sort_keys=True))
