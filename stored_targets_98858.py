"""Write TEN's repeated orders whose recording leaves out the target.

Build 41810 stored no target when an ordinary order was repeated at most 256 units from the last recorded point. A
recording holds every input of the simulation, so the old game cannot have used a point that is missing from it: the
command kept the point that was already set. `stored_target_evidence_98858.py` confirms this on 24 recordings.

The projection already accepts everything else about these orders. This stage adds the order with the stored point, its
releases and its point updates. Nothing else changes.
"""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from fire_records_98858 import NEW_HOLD, OLD_HOLD, SHAPE_PIN, SHAPES, shape, source_descriptor
from literal_inputs_98785 import SOURCE, check, digest
from offline_checkpoint_98858 import record
from recorder_rules_98858 import BOUNDARIES, ORDER, POINT, STATE, UNIT, order_target, update_target
from sparse_extension_98858 import baseline, extend

BASE = (9314175, "26f5e994f26acd1b1524c868bccf2d049baa1d43b32c395695c7cf2e1ddfa717")
EVIDENCE = "observations/stored-target-evidence-98858.json"
EVIDENCE_PIN = (1018, "8f9a78dafc722da74d548d81e07501716c8b83c79b1cb25d7e832d31f193ac73")
BRANCH = "stored-targets-v1"
OPEN = "target_omitted"


def stored_targets(source):
    """Return, for every fire record without a target update of its own, the target its player had set last."""
    last, own, found = {}, {}, {}
    for i, e in enumerate(source):
        user, kind = e["_userid"]["m_userId"], e["_eventid"]
        if kind in BOUNDARIES:
            last.pop(user, None)
            own.pop(user, None)
        elif kind == ORDER:
            last[user] = order_target(e)
        elif kind in (POINT, UNIT):
            last[user] = update_target(e)
            if e["m_sequence"] is not None:
                own[user] = e["m_sequence"]
        elif kind == STATE and e["m_state"] and own.pop(user, None) is None and user in last:
            found[i] = last[user]
    return found


def additions(old, forms):
    """Return the new rows and fates by source ordinal."""
    source, labels, mapping = old["source"], old["labels"], old["mapping"]
    stored, used, records, updates, counts = stored_targets(source), set(), {}, {}, Counter()
    for issue, template, witness, paired, _, number, followers, why in old["ledger"]["commands"]:
        event = source[issue]
        key = event["_userid"]["m_userId"], number
        fresh = key not in used
        used.add(key)
        if why != OPEN:
            continue
        kind, point = stored[issue]
        if kind != "TargetPoint":
            counts["left open: the stored target is a unit"] += 1
            continue
        last, accepted = source[template], source[witness]
        check(event["_eventid"] == STATE and event["m_state"] == 2 and paired is None and fresh and number is not None and
              last["m_abil"] is None and last["m_cmdFlags"] & OLD_HOLD, "Not a repeated ordinary order")
        check(labels[witness] == "parent" and accepted["_userid"] == event["_userid"] == last["_userid"] and
              source_descriptor(accepted) == source_descriptor(last), "Descriptor without an accepted form")
        row = dict(old["rows"][mapping[witness]], _gameloop=event["_gameloop"], _userid=event["_userid"],
                   m_sequence=number, m_data={"TargetPoint": point})
        check(row["m_cmdFlags"] & NEW_HOLD and forms.get(shape(row), {}).get("recordings"), "Form without a current recording")
        records[issue], updates[issue] = row, "order"
        counts["orders"] += 1
        for n in followers:
            e = source[n]
            check(labels[n] == "command_withheld" and e["m_sequence"] is None and
                  (e["_eventid"] == POINT or e["_eventid"] == STATE and e["m_state"] == 0), "Unexpected later record")
            records[n], updates[n] = dict(e, m_sequence=number), "follower"
            counts["point updates" if e["_eventid"] == POINT else "releases"] += 1
    return records, updates, dict(sorted(counts.items()))


def evidence(folder):
    def read(name, pin):
        raw = (folder/name).read_bytes().replace(b"\r\n", b"\n")
        check((len(raw), digest(raw)) == pin, "Different evidence")
        return json.loads(raw)
    proof = read(Path(EVIDENCE).name, EVIDENCE_PIN)
    seen = proof["later_points"]["recorded_by_41810"]
    check(seen["repeat/within_256"] == seen["update/within_256"] == 0, "The stored point is not established")
    return read(Path(SHAPES).name, SHAPE_PIN)["order_shapes"]


def build(source, projection, observations):
    old = baseline(source, projection, BASE)
    records, updates, counts = additions(old, evidence(observations))
    return extend(old, records, updates, {}, BRANCH, dict(counts=counts, reference=EVIDENCE_PIN[1]))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("source", "projection", "observations", "output"):
        cli.add_argument(name, type=Path)
    args = vars(cli.parse_args())
    output = args.pop("output")
    check(not output.exists(), "Use a fresh private destination")
    raw, receipt = build(**args)
    with output.open("xb") as stream:
        stream.write(raw)
    print(json.dumps(dict(receipt, archive=record(raw)), indent=2, sort_keys=True))
