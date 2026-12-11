"""Rebuild TEN's implicit point orders and test previously proposed sequence rules on held-out 98858 matches."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from pathlib import Path
import json

from literal_inputs_98785 import GATE_MAP, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import BUILD, ROOT, EXPECTED
from point_sessions_98785 import SINGLE_CHAIN, SINGLE_IMMEDIATE, current_case, join, original_rows, select_rules
from well_resources_98785 import WELLS

PARENT = (141205, "2e93d00b069e34c29ac288647edf794626002f07a04f785f28cef5152a558ecd")
LEDGER = (290054, "d943e2f275eac2a72cbaca8ef9f62cfbdbf0c12f240246c9650ed7fa96cdd6b7")
PREFIX = "bbbaffff41fcf56963aaa5751db3ce2ded7487495d65eaf12b672b06c5484ca5"


def current(path):
    fingerprint = path.name.split(".")[0]
    return current_case((path, fingerprint, EXPECTED[fingerprint]), build=BUILD, root=ROOT)


def verify_map(gate, wells):
    pinned(gate, 2149576, GATE_MAP)
    pinned(wells, 2240899, WELLS)
    sizes = {}
    with closing(MPQArchive(gate)) as original, closing(MPQArchive(wells)) as candidate:
        for name in ("MapInfo", "t3SyncHeightMap"):
            part = read_member(original, name)
            check(read_member(candidate, name) == part, "Changed point geometry: " + name)
            sizes[name] = dict(bytes=len(part), sha256=digest(part))
    return sizes


def evidence(controls, rule):
    scores = [row["sequence_rules"].get(rule, {}) for row in controls]
    return dict(matches=sum(s.get("match", 0) for s in scores),
                contradictions=sum(s.get("different", 0) for s in scores),
                recordings=sum(s.get("match", 0) > 0 for s in scores))


def generate(source, gate, wells, baseline, prior, controls, output, jobs):
    geometry = verify_map(gate, wells)
    paths = [controls/(h+".private.StormReplay") for h in sorted(EXPECTED)]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        refs = list(pool.map(current, paths))
    discovery_text = prior.read_text(encoding="utf-8-sig")
    check(digest(discovery_text.encode()) == "b7b27d7bd284c72a44521587b68cae01cbb23768b8df65d00b3b6828fef7425e",
          "Different previously recorded sequence-rule results")
    discovery = json.loads(discovery_text)
    check(discovery["target_build"] == 98785 and len(discovery["controls"]) == 8,
          "Wrong discovery cohort")
    check(not (set(EXPECTED) & {r["sha256"] for r in discovery["controls"]}), "Overlapping controls")
    selected, flag_bits = select_rules(refs)
    # Both original broad rules with known counterexamples remain excluded.
    selected.intersection_update(discovery["admitted_sequence_rules"])
    heldout = {}
    for rule in (SINGLE_IMMEDIATE, SINGLE_CHAIN):
        samples = [evidence(group, rule) for group in (discovery["controls"], refs)]
        accepted = all(s["recordings"] >= 2 and s["contradictions"] == 0 for s in samples)
        if accepted:
            selected.add(rule)
        heldout[rule] = dict(discovery=samples[0], validation=samples[1], admitted=accepted)
    additions, reasons, counts, withheld, _ = original_rows(source, gate, selected)
    report = join(baseline, additions, output, parent_wire=PARENT, parent_ledger=LEDGER,
                  parent_count=17630, prefix_sha=PREFIX)
    return dict(build=BUILD, root=ROOT, wells_map_sha256=WELLS, geometry=geometry,
                flag_bit_deletion_candidates=flag_bits, controls=refs, heldout=heldout,
                rules=sorted(selected), original_rows_by_kind=counts, withheld=withheld,
                reasons=dict(Counter(r for v in reasons.values() for r in v)), game=report,
                simulation_verified=False, target_sync_records_verified=0)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "gate", "wells", "baseline", "prior", "controls", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--jobs", type=int, choices=range(1,5), default=2)
    args = cli.parse_args()
    report = generate(**vars(args))
    (args.output/"receipt.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({k:report[k] for k in ("heldout", "game")}, indent=2))
