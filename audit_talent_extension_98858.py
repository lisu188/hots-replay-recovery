"""Independently project the 41 TEN purchases from seven 98858 recordings in forward order."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from build_locust_swarm_98785 import OLD, Q
from check_talent_selector_path_98858 import READER, WELL, reproduce
from combined_first_purchases import ALIAS
from literal_inputs_98785 import SOURCE, check, digest, pinned
from talent_fourth_98858 import CONTROL, WITNESS
from talent_path_98785 import catalogs, control_case, project, roster_trees

CONTROLS = {
    "4420b31e760c5f7b84be9a13b3482cff782443b79e7cb1312e68947071b18430": 1464596,
    "4dc5914f8f6ee3d8a2d12617aeac7430e01932442c29ce49731bf94eddce4afd": 1306615,
    "a5a1ea962634a363637ca4188646f4f749a548221b20b337e68abdea536eba2c": 943736,
    "d8e531923e8e9c91773085c1dcda6ef404a81503a21ce1d41032d591b3ab942e": 1273855,
    "e0e0a0294059514fbc56f59a1fc3355c5354c1569e151619bd65f50707dc013a": 1201758,
    "efae33cc2b3e66afc3cff542c37613a80b6e6380a9a8ba5f19ca137c5a8e3892": 1246978,
    CONTROL: 1361819,
}
RECEIPT = "872fce299b3fe59298a7892b3e3ed2745575a31803ae6debab3e63b01468c159"


def forward(job):
    return control_case(job, 98858)


def validate(result, files, subset, choices, previous):
    check(files == result["files"] and subset == result["extension"], "Emitted streams disagree")
    added = set(choices) - previous
    check(len(choices) == 41 and len(previous) == 28 and previous < choices.keys()
          and added == set(result["direct"] + result["dependent"]), "Different historical coverage")
    received = {x["ordinal"]: x["after"] for x in result["changes"]}
    check({n:choices[n]["m_index"] for n in added} == received and len(received) == len(result["changes"]),
          "Invalid translated indices")


def audit(a):
    rows = json.loads(pinned(a.branch/"receipt.json",5029,RECEIPT))
    pinned(a.package,2240899,WELL)
    check(json.loads(a.reader.read_bytes())["resolved_tree_sha256"] == READER, "Tree reader")
    directory = a.selected/"members.private"
    script = directory/"mods/heroesdata.stormmod/base.stormdata/triggerlibs/gamelib.galaxy"
    stock, patched, defined = catalogs(a.package,a.manifest,directory,script,a.reader)
    all_trees = roster_trees([a.roster],98858)
    check(all(all_trees[key] == cells for key,cells in stock.items()), "Stock layout differs")
    inputs = {digest(f.read_bytes()):f for f in a.references}
    check(inputs.keys() == CONTROLS.keys() and len(inputs) == len(a.references), "Reference mismatch")
    jobs = [(inputs[k],k,CONTROLS[k],all_trees) for k in sorted(inputs)]
    references, counts = set(), {}
    with ProcessPoolExecutor(a.workers) as pool:
        for record, picks in pool.map(forward, jobs):
            key = record["sha256"]
            fourth = [(h,i,t,c,n) for h,i,t,c,n in picks if (t,c) == (2,4)]
            check(fourth == ([WITNESS] if key == CONTROL else []), "Fourth-column selection mismatch")
            references.update(picks)
            counts[key] = record["physical_pairs"]
    check(sum(counts.values()) == 447 and counts[CONTROL] == 70, "Wrong forward tally")
    choices, awards, details = project(a.source,a.historical,patched,defined,references,{**ALIAS,OLD:Q})
    ledger = rows["prior_files"]["ordinals.private.json"]
    previous = {i for i,_,_ in json.loads(pinned(a.previous/"ordinals.private.json",ledger["bytes"],ledger["sha256"]))}
    pairs = list(zip(sorted(choices),awards,strict=True))
    files = reproduce(choices,awards,a.branch)
    subset = reproduce({i:choices[i] for i,_ in pairs if i not in previous},
                       [award for i,award in pairs if i not in previous],a.branch/"extension")
    validate(rows,files,subset,choices,previous)
    return dict(target_build=98858,source=SOURCE,map_sha256=WELL,control_pairs=counts,
                choices_receipt=RECEIPT,files=files,classifications=Counter(r["result"] for r in details),
                purchases=details,simulation_verified=False,playback_verified=False,target_sync_records_derived=0)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","historical","package","manifest","selected","roster","reader","previous",
                 "branch","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("references",nargs="+",type=Path)
    cli.add_argument("--workers",type=int,choices=(1,2,3),default=2)
    a = cli.parse_args()
    report = audit(a)
    with a.output.open("xb") as f:
        f.write((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    print(report["classifications"])
