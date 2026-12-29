"""Independently recover the eligible unit clicks from the tracker and source frames."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path

from audit_click_extension_98858 import ledger, verify
from audit_defender_targets_98858 import TYPES as CAMPS
from audit_lane_targets_98858 import gates
from defender_targets_98858 import CLOCK
from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from mobile_clicks_98858 import BASE, LEDGER, MEASURE
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import EXPECTED, ROOT
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from well_resources_98785 import WELLS


def lifetimes(events, valid):
    """No clock interpolation. Require a recorded birth and at most one death."""
    actors, all_starts, other = defaultdict(list), defaultdict(list), set()
    for r in events:
        k = r["_eventid"]
        if k not in (1, 2, 3, 4, 6, 12):
            continue
        tag = r["m_unitTagIndex"], r["m_unitTagRecycle"]
        actors[tag].append(r)
        if k in (1, 6):
            all_starts[tag[0]].append((r["_gameloop"], tag))
            if r["m_unitTypeName"].decode() in CAMPS:
                other.add(tag)
    check(len(other) == 46 and valid.isdisjoint(other), "Defender generations")
    out = {}
    for tag in valid | other:
        rows = actors[tag]
        check([r["_eventid"] for r in rows] in ([1], [1, 2]), "Not a single stable lifetime")
        start = rows[0]
        born = start["_gameloop"]
        name = start["m_unitTypeName"].decode()
        side = start["m_upkeepPlayerId"]
        check(start["m_controlPlayerId"] == side and side in ((15,) if tag in other else (11, 12)),
              "Owner discrepancy")
        died = rows[-1]["_gameloop"] if len(rows) == 2 else None
        next_tick = min((t for t, key in all_starts[tag[0]] if key != tag and t >= born), default=None)
        check((next_tick is None or next_tick > born) and (died is None or died > born),
              "Ambiguous or empty lifetime")
        out[tag] = (name, side, born, died, next_tick)
    return out


def allowed_roles(cases):
    roles = set()
    for key in EXPECTED:
        case = cases[key]
        check(case["build"] == 98858, "Witness build")
        for field in ("current_with_both_owners", "death_with_both_owners"):
            for name, count in case[field].items():
                parts = name.split("/")
                if count > 0:
                    roles.add((parts[0], int(parts[1]), int(parts[2]) if len(parts) == 3 else None))
    return roles


def describe(life, t, witnesses):
    name, owner, born, died, reuse = life
    check(born < t < 19521 and (reuse is None or t < reuse), "Ambiguous unit reference")
    age = None if died is None or t < died else t - died
    if age is not None and age > 1 or (name, owner, age) not in witnesses:
        return None, f"{name}/{owner}/{age}"
    label = {None: "live", 0: "death", 1: "one_later"}[age]
    return label, f"{name}/{owner}/{label}"


def recover(old, raw, earlier, lives, excluded, roles):
    rows, ids = [], []
    counts, matched, denied = Counter(), Counter(), Counter()
    previous = cursor = 0
    for i, row in enumerate(old.decode_replay_game_events(raw)):
        width, rem = divmod(row.pop("_bits"), 8)
        tick = row["_gameloop"]
        check(width and not rem and tick >= previous, "Source framing")
        if row["_eventid"] == 39:
            counts["recorded"] += 1
            index, nonce = row["m_unitTag"] >> 18, row["m_unitTag"] & 0x3ffff
            tag = index, nonce
            if i in earlier:
                check(earlier[i] == [tick, 39], "Parent event identity")
                counts["parent"] += 1
            elif tag in excluded:
                denied[excluded[tag]] += 1
            elif tag not in lives:
                counts["other"] += 1
            else:
                label, key = describe(lives[tag], tick, roles)
                if label is None:
                    denied[key] += 1
                else:
                    check(encode_game_events([dict(row, _gameloop=tick-previous)], old) ==
                          raw[cursor:cursor+width], "Original click frame changed")
                    check(0 < index < 1024, "Slot range")
                    counts[label] += 1
                    counts["source_frame_bytes"] += width
                    matched[key] += 1
                    rows.append(dict(row, m_unitTag=index * 4194304 + nonce))
                    ids.append([i, tick, 39])
        previous, cursor = tick, cursor + width
    check(i == 104256 and cursor == len(raw) and counts["recorded"] == 2756 and counts["parent"] == 1677,
          "Incomplete source")
    return rows, ids, counts, matched, denied


def rejects(rows, ids, p):
    labels = []
    for mode in ("generation", "slot", "sender", "loop", "omit", "extra", "ordinal", "reorder", "unshifted"):
        trial, new = deepcopy(rows), deepcopy(ids)
        if mode == "generation":
            trial[0]["m_unitTag"] ^= 1
        elif mode == "slot":
            trial[-1]["m_unitTag"] ^= 1 << 22
        elif mode == "sender":
            trial[1]["_userid"]["m_userId"] ^= 1
        elif mode == "loop":
            trial[-1]["_gameloop"] += 1
        elif mode == "omit":
            del trial[0], new[0]
        elif mode == "extra":
            trial.append(trial[-1])
            new.append(new[-1])
        elif mode == "ordinal":
            new[0][0] += 1
        elif mode == "reorder":
            new[1], new[0] = new[0], new[1]
        else:
            slot, gen = divmod(trial[0]["m_unitTag"], 4194304)
            trial[0]["m_unitTag"] = slot << 18 | gen
        data = encode_game_events(trial, p)
        try:
            verify(rows, ids, data, ledger(new), p)
        except ValueError:
            labels.append(mode)
        else:
            raise ValueError(f"Undetected change {mode}")
    return labels


def audit(source, observations, parent, branch):
    pinned(source, 635140, SOURCE)
    old, p = load_protocol(41810), target_protocol()
    with closing(MPQArchive(source)) as arc:
        raw = read_member(arc, "replay.game.events")
        tracker = read_member(arc, "replay.tracker.events")
    check(digest(raw) == SOURCE_GAME_SHA256, "Original game member")
    cases = json.loads(pinned(observations/"click-lifetimes-98858.json", *MEASURE))["cases"]
    check(cases[SOURCE]["tracker"] == digest(tracker), "Tracker evidence")
    clock = json.loads(pinned(observations/"legacy-camp-wave-lifetimes.json", 5101, CLOCK))["cases"][0]
    check(clock["all_births"] == dict(matches=46, misses=0, false_positives=0) and
          clock["all_neutral_birth_records_removed_same_forecast"], "Camp birth evidence")
    events = list(old.decode_replay_tracker_events(tracker))
    valid, early, shifted = gates(events, tracker, observations)
    excluded = {**dict.fromkeys(early, "first_wave"), **dict.fromkeys(shifted, "changed_placement")}
    earlier = {i: [t, k] for i, t, k in json.loads(pinned(parent/"ordinals.private.json", *LEDGER))}
    pinned(parent/"game-inputs.private.bin", *BASE)
    check(len(earlier) == 27595, "Parent count")
    rows, ids, counts, matched, denied = recover(old, raw, earlier, lifetimes(events, valid), excluded,
                                                  allowed_roles(cases))
    data = (branch/"game-inputs.private.bin").read_bytes()
    index = (branch/"ordinals.private.json").read_bytes()
    verify(rows, ids, data, index, p)
    expected = dict(build=98858, root=ROOT, source=SOURCE, map=WELLS, parent=BASE[1],
                    lifetime_evidence=MEASURE[1], tracker=digest(tracker), camp_clock=CLOCK, added=len(ids),
                    counts=counts, matched=matched, excluded=denied, wire_bytes=len(data), wire_sha256=digest(data),
                    ledger_bytes=len(index), ledger_sha256=digest(index), allocation_verified=False,
                    sync_added=0, native_playback_verified=False)
    check(json.loads((branch/"report.json").read_bytes()) == expected, "Inconsistent report")
    return dict(added=len(ids), original_clicks=counts["recorded"], restored_parent_clicks=counts["parent"],
                deferred=sum(denied.values()), other=counts["other"], counts=counts, rejected=rejects(rows, ids, p),
                wire=digest(data), index=digest(index), allocation_verified=False, sync_added=0, playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source", "observations", "parent", "branch"):
        cli.add_argument(key, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
