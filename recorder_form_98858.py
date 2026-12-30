"""Write TEN's converted commands the way the recorder of build 98858 writes them.

The projections of this project keep the recorded inputs one for one. Build 41810 had one current command per player
and wrote updates and releases without a number, so it needed records that the current build never writes:

* To continue an open command after another one, it repeated the full order under the old number. The current build
  writes the update or the release with that number and nothing else.
* It repeated a unit target whenever the unit had moved. The current build writes a unit target once.
* It wrote nothing for a command that was displaced and never continued, and nothing after a queued order. The current
  build writes a release for each of them.

The first two rules remove or replace recorded rows. The third adds rows that no recording contains: they are listed as
derived and never counted as recovered inputs. The projection stays unchanged inside the result.
"""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass, field
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from encoders import encode_game_events
from fire_records_98858 import BOUNDARIES, commands, seal
from literal_inputs_98785 import SOURCE, check, digest
from offline_checkpoint_98858 import encoded, record
from opening_birth_wire import target_protocol
from recorder_rules_98858 import BREACHES, NEW_HOLD, ORDER, POINT, STATE, UNIT, order_target, review, same_target, update_target
from sparse_extension_98858 import PREVIOUS, STATUS, TRACE, UNIT as STREAM, baseline, compact
from stored_targets_98858 import stored_targets

# Accepted projections: represented inputs -> archive length and digest.
PROJECTIONS = {94890: (9314175, "26f5e994f26acd1b1524c868bccf2d049baa1d43b32c395695c7cf2e1ddfa717"),
               97245: (10654638, "f3b0594d635e3e872b902fd08057cb5bfdb95f8bfc03d794d3b0ce5249e58e84"),
               101532: (12022269, "a7e08030a9dd4c5f5953c7ff960024d1d11b12f124754efc2430d977cd82796d"),
               101866: (13367537, "8550682ea0b84301edef3ff27a1ec3370067c4e5eb81f662cd713ba9281216e3"),
               101922: (14710694, "d80a684c5f2dfa09397d3864714a17566cdc9c5962680d832a0e92408f858820"),
               101923: (16053411, "1e6e8cd46c10ebbb2c0502d28dc5f8e9c7a2c14015cc4d417ce2ecf6f46edecd"),
               101931: (17397094, "78c427693243044c174f9716a6886c068afa4adf8f7618ef137ac5d730776459"),
               101933: (18740391, "58236b56571cded6eabf7d9c10fb9e01c109a10072b0662aa0c0f87cac10d3fd"),
               101940: (20083901, "b5adb82abee3bbb8a445f227872d486e565ccf6ce3ffebbe288813a825ae55ee")}
RULES = "recorder-rules-98858.json"
RULES_PIN = (1602, "ee1b607f96afc50051f8b233c142bd1b55cd3db733585eed070e6442a9bf8469")
DERIVED = "derived-releases.private.json"
REPORT = "recorder-form.json"
# New fates. The other names keep the meaning they have in the projection.
UNCHANGED, CONTINUED = "unchanged_target", "continued"
NO_OBJECT, FOLLOWER, WITHHELD = "no_target_object", "follower", "command_withheld"
QUEUED, DISPLACED = "queued_order", "displaced_command"
UPDATE = {"TargetPoint": ("NNet.Game.SCmdUpdateTargetPointEvent", POINT),
          "TargetUnit": ("NNet.Game.SCmdUpdateTargetUnitEvent", UNIT)}


@dataclass
class Life:
    """All commands of the recording that share one number while it stays open."""
    issues: list = field(default_factory=list)
    displaced: int | None = None  # the issue that ended it, if the player never came back to it
    released: bool = False


def lives(source):
    """Join every returning order with the command it continues."""
    issues, live, current, found = {c.issue: c for c in commands(source)}, {}, {}, []
    for i, e in enumerate(source):
        user = e["_userid"]["m_userId"]
        if e["_eventid"] in BOUNDARIES:
            live.pop(user, None)
            current.pop(user, None)
            continue
        c = issues.get(i)
        if c is None:
            continue
        mine, before = live.setdefault(user, {}), current.get(user)
        life = mine.get(c.key)
        if life is None:
            life = Life()
            found.append(life)
        if before is not None and before is not life and before.issues[-1].hold and not before.released:
            before.displaced = i
        life.issues.append(c)
        life.displaced, life.released, current[user] = None, c.released, life
        if c.hold and not c.released and c.key is not None:
            mine[c.key] = life
        else:
            mine.pop(c.key, None)
    return found


def issue_target(source, c, stored):
    """The target of a command. A repeated order without one keeps the target that was already set."""
    if c.target is not None:
        return update_target(source[c.target])
    return order_target(source[c.issue]) if c.issue == c.template else stored[c.issue]


def rewrite(source, rows, mapping, labels):
    """Return the new rows by (source ordinal, step), the new fates and the derived releases."""
    anchor = {}
    for i, k in enumerate(mapping):
        if k is not None:
            anchor.setdefault(k, i)
    check(list(anchor) == list(range(len(rows))), "Projection rows are not in recorded order")
    cells, fate, derived = {(i, 0): rows[k] for k, i in anchor.items()}, list(labels), []
    stored = stored_targets(source)

    def silent(*ordinals):
        for i in ordinals:
            if mapping[i] is not None:
                cells.pop((anchor[mapping[i]], 0), None)
            fate[i] = UNCHANGED

    def release(at, step, key, why, issue):
        cells[at, step] = {"_event": "NNet.Game.SCommandManagerStateEvent", "_eventid": STATE,
                           "_gameloop": source[at]["_gameloop"], "_userid": source[at]["_userid"],
                           "m_state": 0, "m_sequence": key}
        derived.append((at, step, issue, why))

    for life in lives(source):
        opened = target = None
        for c in life.issues:
            frame, goal = mapping[c.issue], issue_target(source, c, stored)
            if opened is None:
                if frame is None:
                    continue  # still needs a translation, with everything that refers to it
                opened, first, target = rows[frame], c, goal
                held = bool(opened["m_cmdFlags"] & NEW_HOLD)
            elif same_target(target, goal):
                silent(*(i for i in (c.target, c.issue) if i is not None))
            else:
                target = goal
                value = order_target(rows[frame]) if frame is not None else goal if goal[0] == "TargetPoint" else None
                if value is not None:
                    name, kind = UPDATE[value[0]]
                    e = source[c.issue]
                    cells[c.issue, 0] = {"_event": name, "_eventid": kind, "_gameloop": e["_gameloop"],
                                         "_userid": e["_userid"], "m_sequence": c.key, "m_target": value[1]}
                    fate[c.issue] = CONTINUED
            for n in c.followers if held else ():
                e = source[n]
                if e["_eventid"] != STATE:
                    goal = update_target(e)
                    if same_target(target, goal):
                        silent(n)
                        continue
                    target = goal
                if fate[n] == WITHHELD and e["_eventid"] != UNIT:
                    cells[n, 0], fate[n] = dict(e, m_sequence=c.key), FOLLOWER
        if opened is None:
            continue
        if not held and opened["m_abil"] is None:
            release(first.issue, 1, first.key, QUEUED, first.issue)
        elif held and not life.released and life.displaced is not None:
            release(life.displaced, 2, first.key, DISPLACED, first.issue)
    return cells, fate, derived


def build(source, projection, rules):
    raw = projection.read_bytes()
    size = {pin: n for n, pin in PROJECTIONS.items()}
    pin = len(raw), digest(raw)
    check(pin in size, "Unknown projection")
    old = baseline(source, projection, pin)
    proof = rules.read_bytes().replace(b"\r\n", b"\n")
    check((len(proof), digest(proof)) == RULES_PIN, "Unrecognized rule evidence")
    measured = json.loads(proof)
    cells, fate, derived = rewrite(old["source"], old["rows"], old["mapping"], old["labels"])
    order = sorted(cells)
    place = {cell: k for k, cell in enumerate(order)}
    rows, p = [cells[cell] for cell in order], target_protocol()
    wire = encode_game_events(rows, p)
    after = review(p.decode_replay_game_events(wire))
    check(not any(after[name] for name in BREACHES) and not after["reference_without_an_earlier_order"] and
          after["most_open"] <= measured["current"]["most_open"], "The result breaks a measured rule")
    first = {}
    for i, k in enumerate(old["mapping"]):
        if k is not None:
            first.setdefault(k, i)
    mapping = [None if fate[i] in (UNCHANGED, NO_OBJECT) else place.get((i if k is None else first[k], 0))
               for i, k in enumerate(old["mapping"])]
    names = old["names"] + [UNCHANGED, CONTINUED]
    files = {
        PREVIOUS: raw,
        STREAM: wire,
        TRACE: compact(mapping),
        STATUS: compact(dict(names=names, rows=[names.index(v) for v in fate])),
        DERIVED: compact(dict(columns=["output", "issue", "after", "reason"],
                              rows=sorted([place[at, step], issue, at, why] for at, step, issue, why in derived))),
    }
    causes = dict(old["ledger"]["unresolved"])
    unresolved = [i for i, k in enumerate(mapping) if k is None and fate[i] not in (UNCHANGED, NO_OBJECT)]
    gap = unresolved[0]
    report = dict(
        format="recorder-form-v1", source=SOURCE, build=98858, rules_sha256=digest(proof),
        projection=dict(record(raw), represented=size[pin], frames=len(old["rows"]),
                        commands=dict(sorted(review(old["rows"]).items()))),
        source_inputs=len(mapping), with_a_record=sum(k is not None for k in mapping),
        without_a_new_target=fate.count(UNCHANGED), no_target_object=fate.count(NO_OBJECT), unresolved=len(unresolved),
        unresolved_by_cause=dict(sorted(Counter(causes[i] for i in unresolved).items())),
        changes=dict(sorted(Counter("%s -> %s" % pair for pair in zip(old["labels"], fate) if pair[0] != pair[1]).items())),
        frames=len(rows), derived_releases=dict(sorted(Counter(why for *_, why in derived).items())),
        commands=dict(sorted(after.items())), first_gap=dict(ordinal=gap, loop=old["source"][gap]["_gameloop"],
                                                             event=old["source"][gap]["_eventid"]),
        retained_original_sync=308, target_sync_values=0, complete=False, native_playback_verified=False,
        files={name: record(value) for name, value in files.items()})
    files[REPORT] = encoded(report)
    return seal(files), report


def main():
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    cli.add_argument("source", type=Path, help="original TEN recording")
    cli.add_argument("projection", type=Path, help="accepted projection archive")
    cli.add_argument("--rules", type=Path, default=Path(__file__).with_name("observations")/RULES)
    cli.add_argument("--private-output", type=Path)
    args = cli.parse_args()
    archive, report = build(args.source, args.projection, args.rules)
    if args.private_output:
        with args.private_output.open("xb") as stream:
            stream.write(archive)
    print(json.dumps(dict(report, archive=record(archive)), indent=2))


if __name__ == "__main__":
    main()
