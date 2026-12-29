"""Check TEN's orders with a stored target against the recording, without calling the builder.

For every added row the audit walks back through the records of the same player: to the last target, to the last full
order and to the order that a point update or release belongs to. It also replays the selections of both streams.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path

from audit_sparse_extension_98858 import read_checked
from literal_inputs_98785 import check
from offline_checkpoint_98858 import record
from sparse_extension_98858 import baseline
from stored_targets_98858 import BASE, EVIDENCE_PIN

BRANCH = "stored-targets-v1"
OWN = ("_gameloop", "_userid", "m_sequence", "m_data")  # what differs between two orders with one descriptor
TARGETS = {104: "TargetPoint", 105: "TargetUnit"}


def form(row):
    return json.dumps({k: v for k, v in row.items() if k not in OWN}, sort_keys=True)


def select(bank, delta):
    """Apply one selection change. Indices count the selected units in the order of their tags."""
    (kind, value), = delta["m_removeMask"].items()
    check(kind in ("None", "Mask", "ZeroIndices"), "Unexpected kind of removal")
    units = sorted(bank)
    if kind == "Mask":
        units = [tag for n, tag in enumerate(units) if not value[1] >> n & 1]
    elif kind == "ZeroIndices":
        units = [units[n] for n in value]
    return {*units, *delta["m_addUnitTags"]}


def equal_selections(old):
    """Return the ordinals at which the player's selection is the same set of units in both streams."""
    recorded, written, equal = defaultdict(set), defaultdict(set), set()
    for i, (e, k) in enumerate(zip(old["source"], old["mapping"], strict=True)):
        user = e["_userid"]["m_userId"]
        if e["_eventid"] == 28:
            check(e["m_controlGroupId"] == 10, "Unexpected control group")
            recorded[user] = select(recorded[user], e["m_delta"])
            if k is not None:
                written[user] = select(written[user], old["rows"][k]["m_delta"])
        if recorded[user] and {tag >> 18 << 22 | tag & 0x3FFFF for tag in recorded[user]} == written[user]:
            equal.add(i)
    return equal


def inspect(old, extra):
    """Raise unless the added rows are exactly those that follow from the recording. Return what was added."""
    source, labels, equal = old["source"], old["labels"], equal_selections(old)
    forms, family = defaultdict(set), defaultdict(list)
    for i, e in enumerate(source):
        user, kind = e["_userid"]["m_userId"], e["_eventid"]
        check(kind not in (25, 29, 102), "Unexpected reset, control group or join")
        if kind in (27, 103, 104, 105):
            family[user].append(i)
        if kind == 27 and labels[i] == "parent":
            forms[user, form(e)].add(form(old["rows"][old["mapping"][i]]))
    wanted, counts = {}, Counter()
    for user, ordinals in family.items():
        number = None  # of the player's last command, if this stage adds it
        for n, i in enumerate(ordinals):
            e, kind = source[i], source[i]["_eventid"]
            if kind == 27 or kind == 103 and e["m_state"]:
                number = None
                if labels[i] != "target_omitted":
                    continue
                before = source[ordinals[n - 1]]
                check(before["_eventid"] not in (104, 105) or before["m_sequence"] is None, "The record in front holds a target")
                back = [source[j] for j in reversed(ordinals[:n]) if source[j]["_eventid"] != 103]
                last = next(r for r in back if r["_eventid"] == 27)
                target = last["m_data"] if back[0] is last else {TARGETS[back[0]["_eventid"]]: back[0]["m_target"]}
                if "TargetPoint" not in target:
                    counts["left open: the stored target is a unit"] += 1
                    continue
                check(last["m_abil"] is None and last["m_cmdFlags"] >> 20 & 1 and e["m_state"] == 2 and i in equal,
                      "Not a repeated ordinary order of the same units")
                number = e["m_sequence"]
                check(number is not None and all(source[j]["m_sequence"] != number for j in ordinals[:n]), "Used number")
                accepted, = forms[user, form(last)]
                wanted[i] = dict(json.loads(accepted), _gameloop=e["_gameloop"], _userid=e["_userid"],
                                 m_sequence=number, m_data=target)
                counts["orders"] += 1
            elif number is not None and e["m_sequence"] is None:
                check(kind != 105, "Unit target without a translation")
                wanted[i] = dict(e, m_sequence=number)
                counts["point updates" if kind == 104 else "releases"] += 1
    check(wanted == extra, "An added row is missing, unexplained or differs from the recording")
    return dict(sorted(counts.items()))


def audit(source, projection, result):
    old, raw = baseline(source, projection, BASE), result.read_bytes()
    case = read_checked(raw, old, BRANCH)
    counts = inspect(old, case["extra"])
    check(not case["pairs"] and {i: after for i, _, after in case["changes"]} ==
          {i: "order" if row["_eventid"] == 27 else "follower" for i, row in case["extra"].items()}, "Wrong fate")
    check(case["report"]["evidence"] == dict(counts=counts, reference=EVIDENCE_PIN[1]), "Different evidence")
    return dict(archive=record(raw), added=counts, frames_checked_by_two_codecs=case["native_frames"],
                restored_frames=len(old["rows"]), restored_bytes=case["restored_bytes"],
                represented=case["report"]["represented"], unresolved=case["report"]["unresolved"],
                target_sync_values=0, native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("source", "projection", "result"):
        cli.add_argument(name, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
