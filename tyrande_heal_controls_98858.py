"""Audit Tyrande's Light of Elune command forms in original and recent replays."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from hashlib import md5
import json
from pathlib import Path

from initial_talent_tracker import history
from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical, iter_frames
from tyrande_mark_controls_98858 import (ACTOR, CURRENT, HEAL, INDEX, MEMBER, OLD, ROOT, XML, catalog)
from tyrande_point_modes import CASES
from unit_issues_98785 import identity, OwnerHistory, OWNER_FIELDS

PREVIOUS_SIZE, PREVIOUS, PRIOR_ROOT = CASES[98785]
PRIOR_INDEX = "7b7ecab66a4a3bfc5fd18384a1eb557d7e1bdbb74a8fe9bb37585c646b46c253"
NEW = {**CURRENT,
       "a928ba6bba52edb3deb33ba12e11afe097d8817f08dc93b03492a3021baaf2a9": 1851353,
       "89d72f7255341c8381674cfe7139030d425bb11654a3a57cc5cbd5083290bed0": 1402741,
       "13c88525602100f96ed58ae88364f9f579002ce603b540f8f64862c1f6bc85b1": 834857,
       "eb2dcd4b45d997dd1777910badca68ce4fb3e87080454ed06e1d94168e68ba4d": 1151580}
SIZES = {**OLD, PREVIOUS: PREVIOUS_SIZE, **NEW}


def read(key, path):
    pinned(path, SIZES[key], key)
    old = key in OLD
    build, root = (41810, None) if old else ((98785, PRIOR_ROOT) if key == PREVIOUS else (98858, ROOT))
    p = load_protocol(41810) if old else target_protocol()
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = head["m_version"]
        check([v["m_build"], v["m_baseBuild"], head["m_dataBuildNum"]] == [build] * 3 and
              (old or head["m_ngdpRootKey"]["m_data"].hex() == root), "Different replay version")
        slots = p.decode_replay_initdata(read_member(arc, "replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        tr = list(p.decode_replay_tracker_events(read_member(arc, "replay.tracker.events")))
        game = read_member(arc, "replay.game.events")
    setup, heroes, _ = history(tr)
    users = {u: v[1] for u, v in setup.items()}
    sides = {users[s["m_userId"]]: s["m_teamId"] for s in slots if s.get("m_hero") and s["m_userId"] in users}
    casters = {s["m_userId"] for s in slots if s.get("m_hero") == b"Tyrande" and s["m_control"] == 2 and not s["m_observe"]}
    check(casters and all(heroes[users[u]][1] == ACTOR for u in casters), "Different caster")
    return p, build, game, tr, users, sides, casters


def actor(row, banks, states, users, bits):
    u = row["_userid"]["m_userId"]
    bank = banks[u]
    if not bank or len(bank) != 1:
        return None
    tag = divmod(next(iter(bank)), 1 << bits)
    t = row["_gameloop"]
    state = at(states.get(tag, ()), t)
    return tag if state and state[0] < t and state[1:] == (ACTOR, users[u], True) else None


def classify(row, tag, states, owners, sides, who, bits):
    if row["m_data"] == {"None": None}:
        return "empty"
    check(set(row["m_data"]) == {"TargetUnit"}, "Unexpected target choice")
    snap = row["m_data"]["TargetUnit"]
    obj = identity(row["_gameloop"], snap["m_tag"], states, owners, bits)
    if not obj or obj[2] != tuple(snap[c] for c in OWNER_FIELDS) or obj[2][0] not in sides:
        return "unknown"
    check(sides[who] == sides[obj[2][0]], "Opposing recipient")
    if tag == divmod(snap["m_tag"], 1 << bits):
        return "explicit_self"
    return "allied_hero" if obj[1].startswith("Hero") else "other_ally"


def observe(pair):
    key, path = pair
    p, build, game, tr, users, sides, casters = read(key, path)
    bits, link = (18, 351) if key in OLD else (22, 674)
    states, owners = timeline(tr), OwnerHistory(tr)
    banks = defaultdict(set)
    physical, unselected, chosen = Counter(), Counter(), Counter()
    for row, prev, frame in iter_frames(p, game):
        u, k = row["_userid"]["m_userId"], row["_eventid"]
        if u not in casters:
            continue
        if k in (25, 29, 101, 102):
            banks[u] = None
        if k == 28 and row["m_controlGroupId"] == 10:
            d = row["m_delta"]
            if banks[u] is not None or d["m_removeMask"] == {"ZeroIndices": []}:
                banks[u] = set(remove_items(sorted(banks[u] or ()), d["m_removeMask"])) | set(d["m_addUnitTags"])
        if k != 27 or (row.get("m_abil") or {}).get("m_abilLink") != link:
            continue
        check(row["m_abil"] == dict(m_abilLink=link, m_abilCmdIndex=0, m_abilCmdData=None)
              and row["m_sequence"] is not None and all(row.get(f) is None for f in ("m_unitGroup", "m_vector", "m_otherUnit"))
              and encode_physical(p, row, prev) == frame and (key in OLD or native_encode([native_row(row, prev, p)]) == frame),
              "Different issue shape or frame")
        form = next(iter(row["m_data"]))
        label = f"{form}/{row['m_cmdFlags']}"
        physical[label] += 1
        tag = actor(row, banks, states, users, bits)
        if tag is None:
            unselected[label] += 1
            continue
        role = classify(row, tag, states, owners, sides, users[u], bits)
        chosen[f"{role}/{row['m_cmdFlags']}"] += 1
    check(physical and sum(physical.values()) == sum(chosen.values()) + sum(unselected.values()), "Missing commands")
    return key, dict(build=build, bytes=SIZES[key], game_sha256=digest(game), casters=len(casters),
                     physical=physical, unselected=unselected, selected=chosen)

def translate(form, flags):
    check(form in ("None", "TargetUnit") and isinstance(flags, int) and not isinstance(flags, bool)
          and 0 <= flags < (1 << 32), "Invalid command form")
    check(flags in ({"None": (0x80100, 0x280100), "TargetUnit": (0x100, 0x200100)})[form],
          "Unobserved historical form")
    options = {delete_zero_bit(flags, n) for n in range(9, 16)}
    check(len(options) == 1, "Ambiguous reserved bit")
    return options.pop()


def summarize(cases):
    check(set(cases) == set(SIZES) and len({r["game_sha256"] for r in cases.values()}) == len(SIZES),
          "Wrong control set")
    totals = defaultdict(Counter)
    for k, row in cases.items():
        expected = 41810 if k in OLD else (98785 if k == PREVIOUS else 98858)
        check(row["build"] == expected and row["bytes"] == SIZES[k] and (k in NEW or not row["unselected"]),
              "Inconsistent build, size or selection")
        physical = Counter()
        for label, count in row["selected"].items():
            role, mode = label.split("/")
            check(role in ("allied_hero", "other_ally", "unknown", "empty", "explicit_self")
                  and type(count) is int and count > 0, "Invalid selected role")
            form = "None" if role == "empty" else "TargetUnit"
            physical[f"{form}/{mode}"] += count
        check(all(n > 0 for n in row["unselected"].values()) and
              physical + Counter(row["unselected"]) == row["physical"] and
              any(label.startswith("allied_hero/") for label in row["selected"]),
              "Inconsistent physical totals")
        totals[expected].update(physical)
    comparisons = []
    for label, count in sorted(totals[41810].items()):
        form, old = label.split("/")
        new = translate(form, int(old))
        destination = f"{form}/{new}"
        comparisons.append(dict(form=form, flags=[int(old), new], original=cases[SOURCE]["physical"].get(label, 0),
                                other_41810=count-cases[SOURCE]["physical"].get(label, 0),
                                previous=totals[98785][destination], current=totals[98858][destination]))
    return dict(ability=HEAL, links=[351, 674], cases=cases, selected_modes=totals, comparisons=comparisons,
                added_inputs=0, ability_execution_verified=False, synchronization_verified=False,
                playback_verified=False)


def bind(roster, previous, current, xml, wells):
    catalog(roster, current, xml, wells)
    rows = pinned(previous, 835023, PRIOR_INDEX).decode().splitlines()
    entry, = [s.split("\t") for s in rows if s.startswith(MEMBER + "\t")]
    raw = pinned(xml, 145936, XML)
    check(entry[1:] == [md5(raw).hexdigest(), str(len(raw))], "Previous catalog content key differs")
    return dict(roots=[PRIOR_ROOT, ROOT], inventory=[PRIOR_INDEX, INDEX], tyrande_xml=XML)


def evaluate(args):
    inputs = bind(args.roster, args.previous, args.current, args.xml, args.wells)
    files = {digest(f.read_bytes()): f for f in args.references}
    check(len(files) == len(args.references) and files.keys() == SIZES.keys(), "Incorrect reference set")
    with ProcessPoolExecutor(args.workers) as pool:
        cases = dict(pool.map(observe, files.items()))
    return dict(inputs=inputs, **summarize(cases))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("roster", "previous", "current", "xml", "wells", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("references", nargs="+", type=Path)
    cli.add_argument("--workers", type=int, choices=(1, 2, 3, 4), default=2)
    args = cli.parse_args()
    result = evaluate(args)
    with args.output.open("xb") as file:
        file.write((json.dumps(result, indent=2, sort_keys=True) + "\n").encode())
    print(result["comparisons"])
