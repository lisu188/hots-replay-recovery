"""Check the first current tier-two column-four witness and the other December additions."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from literal_inputs_98785 import check, digest
from native_controls_98858 import ROOT
from talent_inverse_98858 import installed, read_report, scan

PRIOR = "28da17cd9994b09e827760ea1f4782a1413269cee6203dc03da0c8ef7672f6ea"
CONTROL = "c33a33c6fc580e78db3f288ade91cf5599a709056ecc1408b6789c8f09f75775"
WITNESS = ("HeroLostVikingsController", 7, 2, 4, "GenericTalentMercenaryLord")
ADDITIONAL = {
    "34dced2b01ee0c02ceaf003939247e7cdd4b019df53433d1fdad5f4fde08ce1e":
        (1364806, "8912756530832514ca771b2e189b266933406da5ca0bdf68744c4827d9b43903", 27939),
    "5d80210e85e365c788158e42e690e13d97c98ead9e947d26f89fcbec6f06d218":
        (914942, "39637b09f878fab5e0fcd251753958cda753cefc72ae8242a55b27c6d133c094", 27933),
    "829539b7b86ca83a9a19e17e5e72c72cfba1eec58b072e8fb7e561b1919c230a":
        (866642, "ab9565e23eb75d2c4fef0987a61d660807aae481f2a259d506b4b586673b4b56", 27952),
    "974a6472414d83f09cb2a71363c8bb0eb92a56525eea6109da559f0fbaaffa32":
        (1621537, "7af553ed41614987f9843c3292c21e7a571862f862ec7d2ca3bfbfa41e19a478", 27952),
    "a928ba6bba52edb3deb33ba12e11afe097d8817f08dc93b03492a3021baaf2a9":
        (1851353, "c422095473040c17c81139f642133db853fff6de40d7ea1d70c4010ee960db80", 27911),
    "b40cb844262e107b2245513231f9c47362045ffd179baa95ca00be80ab28c6d9":
        (938925, "bfb33add2c8df6aa4b6360dbfc90ebb8373a60c520cca09dc7d74a33f4d3f541", 27946),
    "c33a33c6fc580e78db3f288ade91cf5599a709056ecc1408b6789c8f09f75775":
        (1361819, "10d7fa0f223a261bbe69c4645773b04b53b51caa859028628cdef6aa6cc79825", 27911),
    "f03a3dbb255a21b15e72fb4ff1fc104033c9822ac28855a9c15da5f8b3f5d647":
        (1059242, "6363d94ba183e33035a9197dfaf34d42e34d71043008110c37bc8db77bb0a842", 27908),
}


def collect(prior, results):
    earlier = prior["captures"]
    summary = prior["summary"]
    check(prior["build"] == 98858 and prior["root"] == ROOT and len(earlier) == summary["recordings"] == 72
          and summary["tier_two_fourth"] == 0 and summary["pairs"] == 4726, "Unexpected previous corpus")
    games = {o["game"] for o in earlier.values()}
    cells = Counter(summary["coordinates"])
    check(len(games) == len(earlier) and cells.total() == summary["pairs"], "Incomplete earlier sample")
    added, fourth = {}, []
    for key, proof, picks in results:
        check(key in ADDITIONAL and key not in earlier and key not in added and proof["game"] not in games,
              "Unknown or repeated recording")
        check((proof["bytes"], proof["game"], proof["sheet"]) == ADDITIONAL[key] and
              proof["excluded"] == 0 and proof["physical_pairs"] == len(picks) > 0, "Partial or changed recording")
        games.add(proof["game"])
        added[key] = proof
        for item in picks:
            hero, index, tier, column, talent = item
            cells[f"{tier}/{column}/{index}"] += 1
            if (tier, column) == (2, 4):
                fourth.append((key, tuple(item)))
    check(added.keys() == ADDITIONAL.keys() and fourth == [(CONTROL, WITNESS)], "Different fourth column")
    check(cells.total() == 5267 and cells["2/4/7"] == 1 and not cells["2/4/6"], "Different selector distribution")
    return dict(build=98858, root=ROOT, prior=PRIOR, recordings=len(games), pairs=cells.total(),
                added_pairs=cells.total()-summary["pairs"], added_captures=added, coordinates=cells,
                witness=CONTROL, choice=WITNESS, exact_selector_six_at_cell=False, simulation_verified=False)


def run(roster, previous, files, workers):
    paths = {digest(f.read_bytes()):f for f in files}
    check(len(files) == len(paths) and paths.keys() == ADDITIONAL.keys(), "Different control set")
    trees, schedules = installed(roster)
    jobs = [(key, paths[key], *ADDITIONAL[key], trees, schedules) for key in sorted(paths)]
    prior = read_report(previous, PRIOR)
    with ProcessPoolExecutor(workers) as pool:
        return collect(prior, pool.map(scan, jobs))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("roster", "previous", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("files", nargs="+", type=Path)
    cli.add_argument("--workers", type=int, choices=(1, 2, 3, 4), default=2)
    a = cli.parse_args()
    report = run(a.roster, a.previous, a.files, a.workers)
    with a.output.open("xb") as f:
        f.write((json.dumps(report, indent=2, sort_keys=True) + "\n").encode())
    print(report["recordings"], report["pairs"], report["choice"])
