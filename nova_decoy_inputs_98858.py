"""Translate only the TEN command groups bound to the two targeted cloaked decoys."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from ability_orders_98858 import abilities, translations
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE, check, digest
from nova_decoy_controls_98858 import CLOAKED, PLAIN, measure
from offline_checkpoint_98858 import record
from role_controls_98858 import collect, unit
from sparse_extension_98858 import baseline, extend
from unit_orders_98858 import additions, evidence

BASE = (13367537, "8550682ea0b84301edef3ff27a1ec3370067c4e5eb81f662cd713ba9281216e3")
MEASURED = (3277, "aa0860181c6f023e36d64f7a43684c8cb0faa03ec7d4c26903fa0f402aba252c")
BRANCH = "nova-decoys-v1"


def check_cast(old, i):
    e, dest = old["source"][i], old["mapping"][i]
    check(dest is not None and e["_eventid"] == 27 and e["m_abil"]["m_abilLink"] == 244 and
          set(e["m_data"]) == {"TargetPoint"}, "No recorded decoy order")
    check(old["rows"][dest] == dict(e, m_abil=dict(e["m_abil"], m_abilLink=521), m_vector=None),
          "Decoy order changed")


def scope(old, targets):
    """Derive a closed set of source ordinals. Never offer an alias to other commands."""
    operands, allowed, issues = set(), set(), set()
    for i, e in enumerate(old["source"]):
        q = unit(e)
        if not q or q["m_snapshotUnitLink"] not in (89, 207):
            continue
        tag, number, order = targets[i]
        check((tag, number) == (divmod(q["m_tag"], 1 << 18), q["m_snapshotUnitLink"]), "Different decoy")
        check_cast(old, order)
        if number == 89:
            check(old["mapping"][i] is not None and unit(old["rows"][old["mapping"][i]])["m_snapshotUnitLink"] == 743,
                  "Different existing decoy translation")
        else:
            operands.add(i)
    check(operands == {i for i, (_, number, _) in targets.items() if number == 207} and len(operands) == 31,
          "Missing decoy operand")
    for issue, _, _, paired, _, _, followers, reason in old["ledger"]["commands"]:
        entry = paired if paired is not None else issue
        if entry not in operands:
            continue
        block = {entry, issue, *followers}
        check(reason and allowed.isdisjoint(block) and all(old["mapping"][j] is None for j in block),
              "Decoy already represented")
        check(all(j in operands and targets[j][0] == targets[entry][0] for j in block if unit(old["source"][j])),
              "Switched unit")
        allowed.update(block)
        issues.add(issue)
    check(operands <= allowed and len(allowed) == 56 and len(issues) == 16, "Mixed decoy commands")
    return operands, allowed, issues


def translate(old, view, history, proof, forms, targets):
    operands, allowed, issues = scope(old, targets)
    check(proof["numbers"].get(PLAIN) == 743 and not proof["numbers"].get(CLOAKED), "Conflicting unit evidence")
    enriched = dict(proof, numbers=dict(proof["numbers"], **{CLOAKED: 743}))
    records, updates, merged, info = additions(old, view, history, enriched, 42, forms)
    check(updates.keys() == allowed == records.keys() | merged.keys() and
          {i for i, row in records.items() if unit(row)} == operands and
          {i+1 if i+1 in merged else i for i, row in records.items() if row["_eventid"] == 27} == issues,
          "Reached unrelated commands")
    check(Counter(row["_eventid"] for row in records.values()) == {27: 16, 103: 12, 104: 2, 105: 15},
          "Changed command group")
    return extend(old, records, updates, merged, BRANCH, dict(info, controls=MEASURED[1]))


def build(source, projection, intervals, observations):
    raw = (observations/"nova-decoy-controls-98858.json").read_bytes().replace(b"\r\n", b"\n")
    check((len(raw), digest(raw)) == MEASURED, "Rebuild the decoy evidence")
    report, targets = measure(source, 635140, SOURCE)
    check(json.loads(raw)["source"] == report, "Source evidence changed")
    old, view, proof = baseline(source, projection, BASE), collect(source, SOURCE), evidence(observations)
    forms, shapes = translations(old, view["states"], *abilities(observations))
    proof["forms"] |= shapes
    return translate(old, view, windows(source, intervals)[3:], proof, forms, targets)

if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("source", "projection", "intervals", "observations", "output"):
        cli.add_argument(name, type=Path)
    args = vars(cli.parse_args())
    output = args.pop("output")
    check(not output.exists(), "Use a fresh private destination")
    raw, receipt = build(**args)
    with output.open("xb") as stream:
        stream.write(raw)
    print(json.dumps(dict(receipt, archive=record(raw)), indent=2, sort_keys=True))
