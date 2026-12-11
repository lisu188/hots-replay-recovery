"""Validate the frozen TEN point-gesture rules on ten additional native 98858 matches."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from bounded_point_sequences_98858 import BASE_GAME, BASE_LEDGER, BREAKS, scan
from first_sync_game import game
from implicit_point_issues import eligible
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, named_encode, native_encode, native_row, pinned
from native_game_events import iter_game_events
from opening_birth_wire import target_protocol


CONTROLS = {
    "a89abbacc66e7e3af95b221e0c728c8270a22b2ed93cba7e1675ae86c5a4f621",
    "7419ed4915d7e5212383239721923fa31be2bd9f9f5f2d8904642ed4a66017c5",
    "ba284ffc26a961d55723e67302a040b04c8d776bc81de4639538a58e64edfb36",
    "98186e9a3511794a9b9ee2f1e85451ab160b7be1f5389a7672bdfdd4ded5c1b5",
    "0a6580361c326ab91001e221d2ca1ce94ef36ed5d9136bcf8ec261c73bf183e2",
    "dc3d6545812d8566745026d8e4fa8474d20d77b2c6735afdcd2fa1a7d92fffb4",
    "111471de14fec653217a19f7e985324ff4948f4cfc249b440fd81bbcafb9f99f",
    "23094c5a9e42b543758cef251aa732b3d718852c8c3270af1502bd891f162447",
    "dab7290da3e39a7e74b8ff5a356ddcaba81b7f77863911afb440a9b909a9489e",
    "cf8c4408bdbb199efc8d9e9a7c2275d102af6c1bc5e5f938a7e2e5a689e923e0",
}


def digest(data):
    return sha256(data).hexdigest()


def classify(reports, rules):
    outcomes = defaultdict(Counter)
    counted = Counter()
    for report in reports:
        for label in rules:
            outcomes[label].update(report["scores"].get(label, {}))
    admitted = {label for label, totals in outcomes.items()
                if totals["match"] and not (totals["different"] or totals["absent"])}
    for report in reports:
        for record in report["combinations"]:
            if admitted.intersection(record["labels"]):
                counted.update(record["counts"])
    return admitted, outcomes, counted


def rebuild(source, baseline, candidates, admitted):
    protocol = target_protocol()
    baseline_wire = pinned(baseline/"game-inputs.private.bin", *BASE_GAME)
    ledger = (baseline/"ordinals.private.json").read_bytes()
    check(digest(ledger) == BASE_LEDGER, "Different baseline ordinal list")
    parents = {i:r for (i,t,k),r in zip(json.loads(ledger), protocol.decode_replay_game_events(baseline_wire),strict=True)
               if (t,k) == (r["_gameloop"],r["_eventid"])}
    check(len(parents) == 20545, "Bad baseline row identity")
    wire = pinned(candidates/"game-inputs.private.bin",771,
                  "f142027c243335c65cdc0a1b9944087ee5d7b9f2563144cd56dcf208d87dbd68")
    ordinals = pinned(candidates/"ordinals.private.json",932,
                      "92b98d6d8018316c280f7cb4cfd1e88f08a3577849b81d08bbd4f601543cc19e")
    by_ordinal = {i:r for (i,t,k),r in zip(json.loads(ordinals),protocol.decode_replay_game_events(wire),strict=True)
                  if (t,k) == (r["_gameloop"],r["_eventid"])}
    link_bytes = pinned(candidates/"issuer-links.private.json",2890,
                        "fcbdafec06ed3008a09587e60ff399174fe132552396cbde15836040c73c9413")
    links = {i:(issuer,labels) for i,issuer,labels in json.loads(link_bytes)}
    check(len(links) == 53 and set(links) == set(by_ordinal), "Candidate and issuer ledgers differ")
    original, raw = game(source,SOURCE,41810)
    check(digest(raw) == SOURCE_GAME_SHA256, "Different TEN source stream")
    pending = {}
    rows, order = [], []
    for i, old in enumerate(original.decode_replay_game_events(raw)):
        uid, kind = old["_userid"]["m_userId"], old["_eventid"]
        if kind in BREAKS:
            pending.pop(uid,None)
        if kind == 27:
            pending[uid] = i
        if i not in links:
            continue
        issuer, labels = links[i]
        check(kind in (103,104) and pending.get(uid) == issuer and i not in parents,
              "Candidate belongs to a different source command or overlaps the baseline")
        parent = parents[issuer]
        check(eligible(parent) and parent["_userid"] == old["_userid"] and old["m_sequence"] is None,
              "Unexpected parent or original reference")
        row = {k:v for k,v in old.items() if k != "_bits"}
        row["m_sequence"] = parent["m_sequence"]
        check(row == {k:v for k,v in by_ordinal[i].items() if k != "_bits"},
              "Change extends beyond filling the original sequence field")
        if admitted.intersection(labels):
            rows.append(row)
            order.append([i,old["_gameloop"],kind])
    target_wire = named_encode(rows,protocol)
    native = [native_row(r,0 if j == 0 else rows[j-1]["_gameloop"],protocol) for j,r in enumerate(rows)]
    check(native_encode(native) == target_wire and [f.event for f in iter_game_events(target_wire)] == native,
          "Independent target codec disagrees")
    return target_wire,json.dumps(order,separators=(",",":")).encode()


def validate(source, baseline, candidates, output, controls):
    check(not output.exists(), "Use a fresh destination")
    training = json.loads((candidates/"receipt.json").read_bytes())
    rules = {k for k,v in training["rules"].items() if v["accepted"]}
    check(rules == {"0x80108/closed_previous_issue/continuation","0x80108/closed_previous_issue/first",
                    "0x80108/following_issue/continuation","0x80108/following_issue/final_close",
                    "0x80108/following_issue/first"}, "Frozen candidate rules differ")
    cases = [(p,digest(p.read_bytes()),98858) for p in controls]
    check(len(cases) == len(CONTROLS) and {key for _,key,_ in cases} == CONTROLS
          and CONTROLS.isdisjoint(r["sha256"] for r in training["refs"]), "Control cohort differs or overlaps")
    with ProcessPoolExecutor(max_workers=3) as pool:
        reports = sorted((report for report,_ in pool.map(scan,cases)),key=lambda r:r["sha256"])
    admitted, outcomes, unique = classify(reports,rules)
    wire, ledger = rebuild(source,baseline,candidates,admitted)
    result = dict(build=98858,source=SOURCE,control_sha256=sorted(CONTROLS),rule_counts=dict(sorted(outcomes.items())),
                  admitted=sorted(admitted),unique_physical_rows=dict(unique),candidate_inputs=53,
                  projected=len(json.loads(ledger)),wire_sha256=digest(wire),ledger_sha256=digest(ledger))
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(ledger)
        (stage/"receipt.json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
        stage.rename(output)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("source","baseline","candidates","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    print(json.dumps(validate(**vars(cli.parse_args()))))
