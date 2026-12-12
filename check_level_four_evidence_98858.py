"""Audit new level-four choices and exact target talent witnesses in verified build 98858 captures."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from literal_inputs_98785 import check, digest
from match_end_score_98858 import GROUPS
from talent_path_98785 import control_case, roster_trees


CAPTURES = {
    "33331fd87de2bf36ef45568f5e1a584679fdb6fc34ce4d839aa016f8f34e3ed6": (1660748,27850),
    "4491014c8b9bd98d38b6691460c24342326f3acdae219ba197bd11203c9f397a": (874431,27895),
    "49512a2218341ad2c3586e261c6a00622293d42f8cf44829e732bef55e921852": (903779,27887),
    "ad75b0a30e029c9b3c25a9bb3f89ac2a2ed6a9144ea0c5e3587475fc68ae2868": (1319576,27882),
    "c1c4b10e93a708db1cb2b337c08750a3406f0e979f9d48b1ee01bb4a75324335": (896307,27839),
}


def scan(job):
    return control_case(job,98858)


def verify(roster, projection, cohort, refs):
    raw = projection.read_bytes().replace(b"\r\n", b"\n")
    check(len(raw)==35421 and digest(raw)=="5c0ecc44c0559fc2a695a628a2899b25b8570a590a81ad241e0bb3ccf7ba1d0a",
          "Unexpected projection measurements")
    ten = json.loads(raw)
    check(ten["target_build"] == 98858 and ten["classifications"]["projected"] == 28
          and ten["prior_build_cell"] is None, "Unexpected talent projection")
    trees = roster_trees([roster], 98858)
    candidates = {name for name,tree in trees.items()
                  if any((v.tier,v.column)==(2,4) for v in tree)}
    cohort_raw = cohort.read_bytes().replace(b"\r\n", b"\n")
    check(digest(cohort_raw)==GROUPS, "Unexpected current cohort")
    known = set().union(*json.loads(cohort_raw)["rule_groups"][1:])
    check(len(known)==24 and known.isdisjoint(CAPTURES), "Current cohort overlaps new recordings")
    paths = {digest(path.read_bytes()):path for path in refs}
    check(len(paths)==len(refs)==29 and paths.keys()==known|CAPTURES.keys(), "Different capture set")
    observed = {}
    evidence = {}
    jobs = [(path,sha,CAPTURES.get(sha,(path.stat().st_size,None))[0],trees) for sha,path in sorted(paths.items())]
    with ProcessPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(scan,jobs))
    for (ref,sha,size,_),(stats,rows) in zip(jobs,results,strict=True):
        sheet = CAPTURES.get(sha,(size,None))[1]
        eligible = sorted(row for row in rows if row[0] in candidates and row[2]==2)
        observed[sha] = dict(sheet=sheet, bytes=size, physical_pairs=stats["physical_pairs"],
                             second_tier_candidates=eligible)
        evidence[sha] = Counter(rows)
    samples = []
    for purchase in ten["purchases"]:
        if purchase["result"]!="projected":
            continue
        key = tuple(purchase[k] for k in ("hero","target_index","target_tier","target_column","target_talent"))
        by_recording = {h:counts[key] for h,counts in evidence.items() if counts[key]}
        if by_recording:
            samples.append(dict(source_ordinal=purchase["source_ordinal"], purchase=key,
                                previously_exact=purchase["native_exact_pick"], witnesses=by_recording))
    return dict(build=98858, root="38e51a5494abb1b49d61d36343cf9ec3",
                captures=dict(sorted(observed.items())), paired_physical_events=sum(v.total() for v in evidence.values()),
                tier_two_fourth_column=sum(r[3]==4 for v in observed.values() for r in v["second_tier_candidates"]),
                exact_matches=samples, newly_exact=sum(not item["previously_exact"] for item in samples))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("roster",type=Path)
    cli.add_argument("projection",type=Path)
    cli.add_argument("cohort",type=Path)
    cli.add_argument("refs",nargs="+",type=Path)
    cli.add_argument("--report",required=True,type=Path)
    args = cli.parse_args()
    result = verify(args.roster,args.projection,args.cohort,args.refs)
    with args.report.open("xb") as f:
        f.write((json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
