"""Re-evaluate historical command-interval patterns against two recent builds."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from bounded_point_sequences_98858 import BREAKS, EXPECTED, EXTRA, delta_rows, scan, summarize
from command_interval_sequences import SELECTED, candidates
from implicit_point_issues import eligible
from literal_inputs_98785 import SOURCE, check, named_encode, native_encode, pinned
from native_game_events import iter_game_events
from opening_birth_wire import target_protocol
from validate_point_sequences_98858 import CONTROLS


def predictors(commands, old):
    """Use only the issuing sequence, events, shapes and timings to propose a reference."""
    starts = [i for i,(_,r,_,_) in enumerate(commands) if r["_eventid"] in BREAKS or r["_eventid"] == 27]
    tick_count = Counter(r["_gameloop"] for _,r,_,_ in commands)
    for left,right in zip(starts,starts[1:] + [len(commands)]):
        issuer, issue, _, _ = commands[left]
        if not eligible(issue) or issue["m_cmdFlags"] != (0x100108 if old else 0x80108):
            continue
        following = commands[right][1] if right < len(commands) and commands[right][1]["_eventid"] == 27 else None
        rows = commands[left+1:right]
        if not rows:
            continue
        tick = issue["_gameloop"]
        first = rows[0][1]
        first_same = (first["_eventid"] == 104 and first["_gameloop"] == tick
                      and first["m_target"] != issue["m_data"]["TargetPoint"])
        labels = {}
        if first_same:
            labels[rows[0][0]] = ["same_loop_first_changed"]
            if tick_count[tick] == 2:
                labels[rows[0][0]].append("same_loop_only_pair")
                for ordinal,row,_,_ in rows[1:]:
                    if row["_eventid"] != 104 or tick_count[row["_gameloop"]] != 1:
                        break
                    labels[ordinal] = ["only_pair_then_solitary_points"]
        for (ordinal,_,_,_), _, types in candidates(issue,rows,following):
            keep = set(SELECTED).intersection(types)
            if keep:
                labels.setdefault(ordinal,[]).extend(sorted(keep))
        for ordinal,row,prev,physical in rows:
            if ordinal in labels:
                yield ordinal,row,prev,physical,issuer,issue["m_sequence"],labels[ordinal]


def score(case):
    return scan(case,predictors)


def run(source, baseline, prior, controls, output):
    check(not output.exists(),"Use a fresh destination")
    previous_text = prior.read_text(encoding="utf-8-sig")
    check(sha256(previous_text.encode()).hexdigest()=="79b5cfa3d77b9069a5c8d2a111b04275855e8b7f06eb364f92417379cb63d478",
          "Different 98785 control cohort")
    previous = {h for g in json.loads(previous_text)["groups"] for h in g["replay_sha256"]}
    cohorts = (previous,set(EXPECTED)|EXTRA,CONTROLS)
    cases = []
    for path in controls:
        key = sha256(path.read_bytes()).hexdigest()
        cases.append((path,key,98785 if key in previous else 98858))
    check(tuple(map(len,cohorts))==(14,7,10) and len(cases)==31 and
          {k for _,k,_ in cases}==set.union(*cohorts), "Different physical control set")
    with ProcessPoolExecutor(max_workers=3) as pool:
        reports = sorted((report for report,_ in pool.map(score,cases)),key=lambda r:r["sha256"])
    origin, originals = score((source,SOURCE,41810))
    decisions = {}
    for rule in sorted(origin["scores"]):
        groups = [summarize([r for r in reports if r["sha256"] in keys],rule) for keys in cohorts]
        accepted = all(g["witnesses"]>=3 and not g["differences"] and not g["absent"] for g in groups)
        decisions[rule] = dict(groups=groups, accepted=accepted, historical=origin["scores"][rule])
    target = target_protocol()
    wire = pinned(baseline/"game-inputs.private.bin",184066,
                  "b048d1dfa6bd9447cf26cb8228b9c62802f18cc93a3d06ee742b253536182918")
    ledger = (baseline/"ordinals.private.json").read_bytes()
    check(sha256(ledger).hexdigest()=="86c027fd620b210b2aff90698e8a1299ce231ecdaaa7cc5f3be900268ffa285f",
          "Wrong 20,843-input ledger")
    baseline_rows = {i:r for (i,t,k),r in zip(json.loads(ledger),target.decode_replay_game_events(wire),strict=True)
                     if (r["_gameloop"],r["_eventid"])==(t,k)}
    check(len(baseline_rows)==20843,"Ordinal identity mismatch")
    rows, order, links = [], [], []
    skipped = Counter()
    for ordinal,(issuer,seq,labels,old) in sorted(originals.items()):
        admitted = [label for label in labels if decisions[label]["accepted"]]
        if not admitted:
            skipped["no_accepted_pattern"] += 1
            continue
        if old["m_sequence"] not in (None,seq):
            raise ValueError("An explicit historical sequence contradicts the prediction")
        parent = baseline_rows.get(issuer)
        if parent is None:
            skipped["issuer_missing_from_baseline"] += 1
            continue
        check(eligible(parent) and parent["m_sequence"]==seq and parent["_userid"]==old["_userid"],
              "Incorrect earlier issuing command")
        row = {k:v for k,v in old.items() if k!="_bits"}
        row["m_sequence"] = seq
        if ordinal in baseline_rows:
            check(row=={k:v for k,v in baseline_rows[ordinal].items() if k!="_bits"},"Earlier projection conflicts")
            skipped["exact_overlap"] += 1
            continue
        rows.append(row)
        order.append([ordinal,row["_gameloop"],row["_eventid"]])
        links.append([ordinal,issuer,admitted])
    wire = named_encode(rows,target)
    native = delta_rows(rows,target)
    check(native_encode(native)==wire and [f.event for f in iter_game_events(wire)]==native and
          [{k:v for k,v in r.items() if k!="_bits"} for r in target.decode_replay_game_events(wire)]==rows,
          "Independent codec did not reproduce target frames")
    index = json.dumps(order,separators=(",",":")).encode()
    receipt = dict(build=98858,source=SOURCE,control_groups=[sorted(c) for c in cohorts],decisions=decisions,
                   new=len(rows),new_by_kind=dict(Counter(r["_eventid"] for r in rows)),skipped=dict(skipped),
                   wire_bytes=len(wire),wire_sha256=sha256(wire).hexdigest(),
                   ledger_bytes=len(index),ledger_sha256=sha256(index).hexdigest())
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(index)
        (stage/"issuer-links.private.json").write_text(json.dumps(links,separators=(",",":")),encoding="utf-8")
        (stage/"receipt.json").write_bytes((json.dumps(receipt,indent=2)+"\n").encode())
        stage.rename(output)
    return receipt


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("source","baseline","prior","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    receipt = run(**vars(cli.parse_args()))
    print(json.dumps({k:v for k,v in receipt.items() if k!="control_groups"}))
