"""Compare the recorder form of TEN's commands with the recording, command by command.

The builder edits a projection. This audit never calls it. It takes the command structure from the project's independent
index, gives every row of the finished stream its recorded origin, and replays each command twice: once as recorded and
once as written. A record may only be missing if it repeats the target, has no object on 98858, or was unresolved before.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict, deque
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from audit_fire_records_98858 import bare
from audit_offline_checkpoint_98858 import independently_index
from literal_inputs_98785 import SOURCE, check, digest, native_row
from native_game_events import encode_game_events, iter_game_events
from offline_checkpoint_98858 import record
from opening_birth_wire import target_protocol
from recorder_form_98858 import DERIVED, PREVIOUS, PROJECTIONS, REPORT, STATUS, STREAM, TRACE
from recorder_rules_98858 import BREACHES, review
from sparse_extension_98858 import baseline

RELEASE = "release"
KINDS = {27: None, 103: RELEASE, 104: "TargetPoint", 105: "TargetUnit"}
WRITTEN = {"parent", "order", "merged", "follower", "continued"}
SILENT = {"unchanged_target", "no_target_object"}


def recorded(e):
    """What one source record says about its command."""
    if e["_eventid"] == 27:
        (kind, value), = e["m_data"].items()
        return kind, value
    return KINDS[e["_eventid"]], e.get("m_target")


def repeats(old, new):
    """Recorded targets of build 41810. A point is new beyond 256 units, a unit when its tag differs."""
    if old[0] != new[0]:
        return False
    if new[0] == "TargetPoint":
        dx, dy = old[1]["x"] - new[1]["x"], old[1]["y"] - new[1]["y"]
        return dx * dx + dy * dy <= 256 * 256
    if new[0] == "TargetUnit" and new[1]["m_tag"] == 0:
        return old[1] == new[1]
    return new[0] != "TargetUnit" or old[1]["m_tag"] == new[1]["m_tag"]


def carries(row, said):
    """Does a written row contain the recorded target? Unit tags are compared by slot and generation.

    Type link and upkeep player belong to the projection: earlier stages translate both with their own evidence.
    """
    kind, value = recorded(row)
    if kind != said[0]:
        return False
    if kind != "TargetUnit":
        return value == said[1]
    old, new = said[1]["m_tag"], value["m_tag"]
    return ((old >> 18, old & 0x3FFFF) == (new >> 22, new & 0x3FFFFF) and
            all(value[k] == v for k, v in said[1].items()
                if k not in ("m_tag", "m_snapshotUnitLink", "m_snapshotUpkeepPlayerId")))


def histories(source, trace):
    """List, per player and number, what the recording says about the command and who displaced it."""
    check(not {e["_eventid"] for e in source} & {25, 29, 102}, "Unexpected reset, control group or join")
    left = {e["_userid"]["m_userId"]: i for i, e in enumerate(source) if e["_eventid"] == 101}
    found, issues, stored = {}, defaultdict(list), {}
    for issue, last, _, paired, _, number, followers, _ in trace:
        user = source[issue]["_userid"]["m_userId"]
        check(issue < left.get(user, len(source)), "Command after leaving")
        if issues[user]:
            found[issues[user][-1]]["next"] = issue
        said = recorded(source[issue if paired is None else paired])
        if said == (RELEASE, None):
            said = stored[user]  # a fire record without an update keeps the target
        key = user, number if number is not None else ("unnumbered", issue)
        if key in found:
            check(found[key]["items"][-1][1] != (RELEASE, None), "Number of a released command")
        life = found.setdefault(key, dict(items=[], next=None))
        life["items"].append(((issue,) if paired is None else (paired, issue), said))
        life["items"] += [((n,), recorded(source[n])) for n in followers]
        stored[user] = [s for _, s in life["items"] if s != (RELEASE, None)][-1]
        life["next"] = None
        issues[user].append(key)
    return found


def inspect(source, old, new):
    """Raise unless every difference between projection and result follows from the recording."""
    rows, mapping, labels = new["rows"], new["mapping"], new["labels"]
    check(len({len(v) for v in (source, mapping, labels, old["mapping"], old["labels"])}) == 1, "Incomplete accounting")
    origin, changed = defaultdict(list), set()
    for i, (e, before, now, was, label) in enumerate(zip(source, old["mapping"], mapping, old["labels"], labels, strict=True)):
        check((now is not None) == (label in WRITTEN), "Label contradicts its destination")
        if now is not None:
            origin[now].append(i)
        if was != label:
            check(label == "unchanged_target" or label == "continued" and e["_eventid"] == 27 or
                  (was, label) == ("command_withheld", "follower"), "Unexpected change of a fate")
            changed.add(i)
        else:
            check((before is None) == (now is None) and (now is None or rows[now] == old["rows"][before]),
                  "Changed or lost record")
    extra = {k: (issue, after, why) for k, issue, after, why in new["derived"]}
    check(len(extra) == len(new["derived"]) and sorted([*origin, *extra]) == list(range(len(rows))),
          "Row without exactly one origin")
    last = (-1, 0)
    for k, row in enumerate(rows):
        at = origin[k][0] if k not in extra else extra[k][1]
        place = at, 0 if k not in extra else 1 if extra[k][0] == at else 2
        check(place > last, "Rows out of recorded order")
        last = place
        check(all((source[i]["_gameloop"], source[i]["_userid"]) == (row["_gameloop"], row["_userid"])
                  for i in origin.get(k, (at,))), "Changed tick or player")

    written, explained, used, counts = defaultdict(deque), set(), set(), Counter()
    for k, row in enumerate(rows):
        if row["_eventid"] in KINDS:
            written[row["_userid"]["m_userId"], row["m_sequence"]].append(k)

    def derived(queue, issue, after, why):
        k = queue.popleft() if queue else None
        check(extra.get(k) == (issue, after, why) and rows[k]["_eventid"] == 103 and rows[k]["m_state"] == 0,
              "Missing or misplaced derived release")
        used.add(k)
        counts[why] += 1

    trace, _ = independently_index(source, old["mapping"], old["labels"])
    for key, life in histories(source, trace).items():
        queue, known, held, released = written.pop(key, deque()), None, None, False
        for ordinals, said in life["items"]:
            places, issue = {mapping[i] for i in ordinals}, ordinals[-1]
            check(len(places) == 1, "Split command")
            place, = places
            if held is None:
                if place is None:
                    check(changed.isdisjoint(ordinals), "Unresolved record changed its reason")
                    continue
                check(queue and queue.popleft() == place and rows[place]["_eventid"] == 27 and carries(rows[place], said)
                      and changed.isdisjoint(ordinals), "Command does not start with its order")
                opener, known, held = issue, said, bool(rows[place]["m_cmdFlags"] & 0x80000)
                if not held and rows[place]["m_abil"] is None:
                    derived(queue, issue, issue, "queued_order")
                continue
            names = {labels[i] for i in ordinals}
            if said == (RELEASE, None):
                released = True
                if held:
                    check(place is not None and queue and queue.popleft() == place and
                          (rows[place]["_eventid"], rows[place].get("m_state")) == (103, 0), "Lost release")
                else:
                    check(names == {"no_target_object"}, "Release without an object")
            elif not held and source[issue]["_eventid"] != 27:
                check(names == {"no_target_object"}, "Update without an object")
            elif repeats(known, said):
                check(place is None and names == {"unchanged_target"}, "Repeated target kept")
                explained.update(ordinals)
                counts["repeated"] += len(ordinals)
                continue
            else:
                known = said
                if place is None:
                    check(said[0] == "TargetUnit" and changed.isdisjoint(ordinals), "Lost target")
                    counts["still_unresolved_target"] += 1
                    continue
                check(queue and queue.popleft() == place and rows[place]["_eventid"] in (104, 105) and
                      carries(rows[place], said), "Update differs from the recording")
                check((source[issue]["_eventid"] == 27) == (names == {"continued"}), "Wrong name of an update")
                was = old["mapping"][issue]
                check(was is None or recorded(old["rows"][was]) == recorded(rows[place]), "Target differs from the projection")
            explained.update(i for i in ordinals if i in changed)
        if held and not released and life["next"] is not None:
            derived(queue, opener, life["next"], "displaced_command")
        check(not queue, "Unexplained row of a command")
    check(not written and used == extra.keys(), "Row of an unknown command")
    check(changed == explained, "Unexplained change")
    result = review(rows)
    check(not any(result[name] for name in BREACHES), "Result breaks a measured rule")
    return dict(sorted(counts.items())), dict(sorted(result.items()))


def audit(source, projection, path, rules):
    before = projection.read_bytes()
    pin = len(before), digest(before)
    check(pin in PROJECTIONS.values(), "Unknown projection")
    old, raw = baseline(source, projection, pin), path.read_bytes()
    with ZipFile(BytesIO(raw)) as z:
        names = z.namelist()
        check(len(names) == 6 and set(names) == {PREVIOUS, STREAM, TRACE, STATUS, DERIVED, REPORT} and not z.testzip(),
              "Corrupt or unexpected member")
        data = {name: z.read(name) for name in names}
    report = json.loads(data[REPORT])
    check(report["files"] == {n: record(v) for n, v in data.items() if n != REPORT} and data[PREVIOUS] == old["raw"],
          "Changed member")
    p, wire = target_protocol(), data[STREAM]
    rows = [bare(r) for r in p.decode_replay_game_events(wire)]
    native = [native_row(r, rows[k-1]["_gameloop"] if k else 0, p) for k, r in enumerate(rows)]
    check(encode_game_events(native) == wire and
          all(f.event == e for f, e in zip(iter_game_events(wire), native, strict=True)), "Second codec differs")
    status, ledger = json.loads(data[STATUS]), json.loads(data[DERIVED])
    check(ledger["columns"] == ["output", "issue", "after", "reason"], "Ledger columns")
    labels, mapping = [status["names"][n] for n in status["rows"]], json.loads(data[TRACE])
    counts, commands = inspect(old["source"], old, dict(rows=rows, mapping=mapping, labels=labels, derived=ledger["rows"]))
    totals = Counter(labels)
    reached = len(mapping) - mapping.count(None)
    _, missing = independently_index(old["source"], old["mapping"], old["labels"])
    causes = Counter(cause for i, cause in missing if labels[i] not in WRITTEN | SILENT)
    unresolved = sum(causes.values())
    gap = next(i for i, label in enumerate(labels) if label not in WRITTEN | SILENT)
    moves = Counter("%s -> %s" % pair for pair in zip(old["labels"], labels) if pair[0] != pair[1])
    expected = dict(
        format="recorder-form-v1", source=SOURCE, build=98858, rules_sha256=digest(rules.read_bytes().replace(b"\r\n", b"\n")),
        projection=dict(record(old["raw"]), represented=len(mapping) - old["mapping"].count(None), frames=len(old["rows"]),
                        commands=dict(review(old["rows"]))),
        source_inputs=len(mapping), with_a_record=reached, without_a_new_target=totals["unchanged_target"],
        no_target_object=totals["no_target_object"], unresolved=unresolved, unresolved_by_cause=dict(causes),
        changes=dict(moves), frames=len(rows),
        derived_releases={k: counts[k] for k in ("queued_order", "displaced_command")}, commands=commands,
        first_gap=dict(ordinal=gap, loop=old["source"][gap]["_gameloop"], event=old["source"][gap]["_eventid"]),
        retained_original_sync=308, target_sync_values=0, complete=False, native_playback_verified=False,
        files=report["files"])
    check(report == expected and reached + totals["unchanged_target"] + totals["no_target_object"] + unresolved ==
          len(mapping) == 104257, "Inconsistent report")
    return dict(archive=record(raw), frames_checked_by_two_codecs=len(rows), commands_compared=commands["orders"],
                counts=counts, records_with_a_changed_fate=sum(moves.values()), unresolved=unresolved,
                target_sync_values=0, native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("source", "projection", "path"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--rules", type=Path, default=Path(__file__).with_name("observations")/"recorder-rules-98858.json")
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
