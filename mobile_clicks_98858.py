"""Translate Dragon Shire clicks with a modeled birth and a witnessed click age."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from click_lifetimes_98858 import births, next_generation
from command_snapshot_owners import OwnerHistory
from defender_targets_98858 import camp_evidence
from encoders import encode_game_events
from lane_targets_98858 import TYPES, birth_evidence
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from match_selections import at, timeline
from mobile_target_controls_98858 import DEFENDERS
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import EXPECTED, ROOT
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical
from unit_click_inputs import clicks
from well_resources_98785 import WELLS

BASE = (301320, "2c546788fb223cd4a30cb4be28318de7d1b23d49287f2de72b8457a584cd4abc")
LEDGER = (457103, "6e5a55a583b0b60907cdeea844bb675097f092d55689f293c9abeeb042048538")
MEASURE = (24321, "7f5e7680b189688213342dd0cf4910a9ac5b298883792d6553a5631c7be6ac5d")


def witnesses(path, tracker):
    receipt = json.loads(pinned(path, *MEASURE))
    cases = receipt["cases"]
    check(set(cases) == set(EXPECTED) | {SOURCE} and receipt["root"] == ROOT and
          cases[SOURCE]["tracker"] == digest(tracker), "Click reference cohort")
    live, deaths = Counter(), Counter()
    for key in EXPECTED:
        check(cases[key]["build"] == 98858, "Not a target click reference")
        live.update(cases[key]["current_with_both_owners"])
        deaths.update(cases[key]["death_with_both_owners"])
    return live, deaths


def allowed(name, owner, age, live, deaths):
    """Use a positive observation for this unit and side, including exact lag for a dead unit."""
    if age is None:
        return live[f"{name}/{owner}"] > 0
    return age in (0, 1) and deaths[f"{name}/{owner}/{age}"] > 0


def phase(row, note, state, owners, ends, index):
    tag = divmod(row["m_unitTag"], 1 << 18)
    loop = row["_gameloop"]
    tick, name, who, alive = note
    check(next_generation(index, tag, loop) == "current", "Missing or superseded generation")
    check(who in ((15,) if name in DEFENDERS else (11, 12)), "Unexpected unit side")
    pair, why = owners.lookup(row["m_unitTag"], loop, 18)
    check(pair == (who, who), "Controller and upkeep mismatch")
    if alive:
        check(why == "alive" and tick < loop, "Unconfirmed prior life")
        return None
    prior = at(state[tag], tick - 1)
    check((*tag, tick) in ends and prior and prior[1:] == (name, who, True),
          "Unverified death transition")
    expected = "constant_lifetime_role_" + ("transition_loop" if loop == tick else "dead")
    check(why == expected and tick <= loop, "Ambiguous transition")
    return loop - tick


def extend(old, raw, tracker, groups, parent, refs):
    valid, first, shifted = groups
    index = births(tracker)
    owners = OwnerHistory(tracker)
    state = timeline(tracker)
    ends = {(r["m_unitTagIndex"], r["m_unitTagRecycle"], r["_gameloop"])
            for r in tracker if r["_eventid"] == 2}
    defenders = {(r["m_unitTagIndex"], r["m_unitTagRecycle"]) for r in tracker
                 if r["_eventid"] == 1 and r["m_unitTypeName"].decode() in DEFENDERS}
    check(len(defenders) == 46 and defenders.isdisjoint(valid | first | shifted),
          "Defender generation differs")
    rows, ledger = [], []
    counts, matched, held = Counter(), Counter(), Counter()
    for i, prev, row, frame in clicks(old, raw):
        check(encode_physical(old, row, prev) == frame, "Recorded click does not re-encode")
        counts["recorded"] += 1
        if i in parent:
            check(parent[i]["_eventid"] == 39, "Earlier click changed kind")
            counts["parent"] += 1
            continue
        loop = row["_gameloop"]
        tag = divmod(row["m_unitTag"], 1 << 18)
        note = at(state.get(tag, ()), loop)
        if not note or note[1] not in TYPES and note[1] not in DEFENDERS:
            counts["other"] += 1
            continue
        check(loop < 19521, "Outside modeled match")
        if tag in first or tag in shifted:
            held["first_wave" if tag in first else "changed_placement"] += 1
            continue
        check(tag in (defenders if note[1] in DEFENDERS else valid), "Unmodeled birth")
        age = phase(row, note, state, owners, ends, index)
        name, who = note[1:3]
        if not allowed(name, who, age, *refs):
            held[f"{name}/{who}/{age}"] += 1
            continue
        a, b = tag
        check(0 < a < (1 << 10) and 0 <= b < (1 << 18), "Tag cannot fit new layout")
        label = "live" if age is None else "death" if age == 0 else "one_later"
        counts[label] += 1
        counts["source_frame_bytes"] += len(frame)
        matched[f"{name}/{who}/{label}"] += 1
        rows.append(dict(strip(row), m_unitTag=(a << 22) | b))
        ledger.append([i, loop, 39])
    check(counts["recorded"] == 2756 and counts["parent"] == 1677 and counts["other"] == 220 and
          len(rows) + sum(held.values()) == 859, "Incorrect coverage")
    return rows, ledger, counts, matched, held


def project(a):
    check(not a.output.exists(), "Use a fresh private destination")
    pinned(a.source, 635140, SOURCE)
    old, new = load_protocol(41810), target_protocol()
    parent = read_parent(a.parent, BASE, LEDGER, new)
    check(len(parent) == 27595, "Terrain parent required")
    with closing(MPQArchive(a.source)) as arc:
        raw = read_member(arc, "replay.game.events")
        tracker = read_member(arc, "replay.tracker.events")
        head = old.decode_replay_header(arc.header["user_data_header"]["content"])
    check(digest(raw) == SOURCE_GAME_SHA256, "Source input mismatch")
    events = list(old.decode_replay_tracker_events(tracker))
    refs = witnesses(a.observations / "click-lifetimes-98858.json", tracker)
    groups = birth_evidence(a, events, head["m_elapsedGameLoops"])
    camp = camp_evidence(a.source, a.legacy, a.wells, a.observations)
    check(camp["verified_births"] == 46, "Camp clock mismatch")
    rows, ids, counts, matched, held = extend(old, raw, events, groups, parent, refs)
    wire = encode_game_events(rows, new)
    ledger = json.dumps(ids, separators=(",", ":")).encode()
    check([strip(r) for r in new.decode_replay_game_events(wire)] == rows, "Click decode mismatch")
    report = dict(build=98858, root=ROOT, source=SOURCE, map=WELLS, parent=BASE[1],
                  lifetime_evidence=MEASURE[1], tracker=digest(tracker), camp_clock=camp["clock"],
                  added=len(rows), counts=counts, matched=matched, excluded=held,
                  wire_bytes=len(wire), wire_sha256=digest(wire), ledger_bytes=len(ledger),
                  ledger_sha256=digest(ledger), allocation_verified=False,
                  sync_added=0, native_playback_verified=False)
    with TemporaryDirectory(dir=a.output.parent) as temp:
        dest = Path(temp)/"clicks"
        dest.mkdir()
        (dest/"game-inputs.private.bin").write_bytes(wire)
        (dest/"ordinals.private.json").write_bytes(ledger)
        (dest/"report.json").write_bytes((json.dumps(report, indent=2, sort_keys=True) + "\n").encode())
        dest.rename(a.output)
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source", "legacy", "stock", "wells", "mechanics", "paths", "observations", "parent", "output"):
        cli.add_argument(key, type=Path)
    print(json.dumps(project(cli.parse_args()), indent=2, sort_keys=True))
