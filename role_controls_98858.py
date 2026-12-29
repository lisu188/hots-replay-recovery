"""Measure owner, bank and tag transitions for Dragon Knight and Abathur inputs."""
from argparse import ArgumentParser
from bisect import bisect_right
from collections import Counter
from contextlib import closing
import json
from pathlib import Path

from click_lifetimes_98858 import births, next_generation
from command_snapshot_owners import OwnerHistory
from dragon_vehicle_cycles import activation_owners, vehicle_cycles
from encoders import encode_tracker_events
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row, pinned
from match_selections import at, groups, remove_items, timeline
from merc_laner_births_98858 import MAP, STOCK
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from reference_cohort_98858 import PINS, recordings
from repair_r8_command_sequences import encode_physical

ALTERAC = "ad75b0a30e029c9b3c25a9bb3f89ac2a2ed6a9144ea0c5e3587475fc68ae2868"
DRAGON, SYM, ABA = "VehicleDragon", "AbathurSymbiote", "HeroAbathur"
NEST, LOCUST, MON = "AbathurToxicNest", "AbathurLocustNormal", "AbathurEvolvedMonstrosity"
WATCH = {DRAGON, SYM, NEST, LOCUST, MON}
LINKS = {DRAGON: (67, 29), SYM: (302, 438), NEST: (35, 496), LOCUST: (32, 487)}
PILOT_RESET = {"ZeroIndices": []}
NO_REMOVAL = {"None": None}
HIVE = 16394


def choose(index, observations):
    for _, key, path in recordings(index, observations):
        with closing(MPQArchive(path)) as arc:
            info = target_protocol().decode_replay_details(read_member(arc, "replay.details"))
        if key == ALTERAC or info["m_cacheHandles"][-1][8:].hex() == STOCK:
            yield key, path


def unit(row):
    if row["_eventid"] == 27:
        return row["m_data"].get("TargetUnit")
    if row["_eventid"] == 105:
        return row["m_target"]
    return None


def objective(tracker, slots, head, build):
    teams = {i: s["m_teamId"]+1 for i, s in enumerate(slots, 1)
             if s.get("m_hero") and s["m_teamId"] in (0, 1)}
    initial, = [r for r in tracker if r["_gameloop"] == 0 and r["_eventid"] == 1
                and r["m_unitTypeName"] == b"VehicleDragon"]
    cycles = vehicle_cycles(tracker, (initial["m_x"], initial["m_y"]), teams, head["m_elapsedGameLoops"])
    check(not activation_owners(cycles, tracker, build)["different"], "Transfer differs from the activation")
    return {c.tag: c for c in cycles}


def collect(path, key):
    modern = key != SOURCE
    if not modern:
        pinned(path, 635140, SOURCE)
    proto = target_protocol() if modern else load_protocol(41810)
    build, bits = (98858, 22) if modern else (41810, 18)
    with closing(MPQArchive(path)) as arc:
        head = proto.decode_replay_header(arc.header["user_data_header"]["content"])
        v = head["m_version"]
        check((v["m_build"], v["m_baseBuild"], head["m_dataBuildNum"]) == (build,)*3, "Build")
        check(not modern or head["m_ngdpRootKey"]["m_data"].hex() == ROOT, "Current root")
        info = proto.decode_replay_details(read_member(arc, "replay.details"))
        if key != ALTERAC:
            check(info["m_cacheHandles"][-1][8:].hex() == (STOCK if modern else MAP), "Wrong map")
        setup = proto.decode_replay_initdata(read_member(arc, "replay.initData"))
        game = read_member(arc, "replay.game.events")
        tracker = read_member(arc, "replay.tracker.events")
    check(modern or digest(game) == SOURCE_GAME_SHA256, "TEN game member")
    tr = list(proto.decode_replay_tracker_events(tracker))
    players = {r["m_userId"]: r["m_playerId"] for r in tr if r["_eventid"] == 9 and r["m_userId"] is not None}
    check(len(players) == len(set(players.values())) == 10, "Incomplete roster")
    slots = setup["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    cycles = objective(tr, slots, head, build) if key != ALTERAC else {}
    if key in (SOURCE, ALTERAC):
        cut = [r["_gameloop"] for r in tr if r.get("m_eventName") == b"TalentChosen"
               and any(e["m_value"] == b"AbathurSymbioteHivemind" for e in r["m_stringData"])]
        check(cut == ([HIVE] if modern else []), "Hivemind boundary changed")
    history = timeline(tr)
    prior = pos = verified = 0
    for row in tr:
        t, k = row["_gameloop"], row["_eventid"]
        n, b = divmod(row["_bits"], 8)
        check(n and not b, "Tracker size")
        tag = row.get("m_unitTagIndex"), row.get("m_unitTagRecycle")
        if ((k in (1, 2, 3) and tag in history and history[tag][0][1] in WATCH)
                or row.get("m_eventName") == b"DragonKnightActivated"):
            check(encode_tracker_events([{**row, "_gameloop": t-prior}], proto) == tracker[pos:pos+n],
                  "Tracker frame differs")
            verified += 1
        pos, prior = pos+n, t
    check(pos == len(tracker), "Tracker length")
    selections, clicks, shots, pings, interrupt = [], [], [], [], []
    prior = pos = 0
    for i, row in enumerate(proto.decode_replay_game_events(game)):
        n, b = divmod(row["_bits"], 8)
        t, k, u = row["_gameloop"], row["_eventid"], row["_userid"]["m_userId"]
        check(not b and n and t >= prior, "Game frame size or time")
        if k in (25, 29, 101, 102):
            interrupt.append((i, t, u, k))
        operand = unit(row)
        word = operand["m_tag"] if operand else row.get("m_unit") if k == 36 else None
        state = at(history.get(divmod(word, 1 << bits), ()), t) if word else None
        if k in (28, 39) or (state and state[1] in WATCH):
            frame = game[pos:pos+n]
            check(encode_physical(proto, row, prior) == frame, "Physical game frame")
            bare = strip(row)
            check(not modern or native_encode([native_row(bare, prior, proto)]) == frame, "Independent frame")
            entries = selections if k == 28 else clicks if k == 39 else pings if k == 36 else shots
            entries.append((i, bare, prior, frame))
        pos, prior = pos+n, t
    check(pos == len(game), "Game length")
    return dict(game=digest(game), tracker=digest(tracker), players=players, states=history,
                owners=OwnerHistory(tr), gen=births(tr), selections=selections, interrupt=interrupt, clicks=clicks,
                shots=shots, pings=pings, bits=bits, rows=i+1, cycles=cycles, verified_tracker=verified)


def owner_at(view, tag, loop):
    h = view["owners"]
    slot, gen = tag
    offset = bisect_right(h.times[slot], loop)-1
    check(offset >= 0, "Owner absent")
    occupant = h.states[slot][offset]
    check(occupant.recycle == gen and next_generation(view["gen"], tag, loop) == "current", "Slot reused")
    return occupant.pair, occupant.alive


def classify(view, tag, t):
    stamp, name, who, live = at(view["states"][tag], t)
    owners, active = owner_at(view, tag, t)
    check(who == owners[0] and live == active, "Tracker views disagree")
    role = "neutral" if who == 0 else "shrine" if who in (11, 12) else "player"
    if name == DRAGON:
        cycle = view["cycles"][tag]
        if role == "player":
            check(cycle.pilot == who and stamp >= cycle.activated, "Wrong driver")
            upkeep = 10+cycle.team if view["bits"] == 22 else who
        else:
            upkeep = who
    else:
        upkeep = who
    check(owners == (who, upkeep), "Unexpected owner pair")
    return name, role, owners, live, stamp


def pilot_selections(view):
    results, spectators = {}, 0
    bits = view["bits"]
    for i, row, _, _ in view["selections"]:
        d, t = row["m_delta"], row["_gameloop"]
        for g, word in groups(d):
            tag = divmod(word, 1 << bits)
            if tag not in view["cycles"]:
                continue
            cycle = view["cycles"][tag]
            actor = view["players"].get(row["_userid"]["m_userId"])
            if actor is None:
                spectators += 1
                continue
            name, role, pair, live, stamp = classify(view, tag, t)
            check(name == DRAGON and role == "player" and actor == cycle.pilot == pair[0] and
                  live and stamp == cycle.activated and 1 <= t-stamp <= 3, "Selection transfer")
            check(tag not in results and row["m_controlGroupId"] == 10 and d["m_subgroupIndex"] == 0 and
                  d["m_removeMask"] == PILOT_RESET and d["m_addUnitTags"] == [word] and
                  g == dict(m_unitLink=LINKS[DRAGON][bits == 22], m_subgroupPriority=14,
                            m_intraSubgroupPriority=1, m_count=1), "Unexpected pilot bank")
            results[tag] = (i, t-stamp)
    check(set(results) == {tag for tag, c in view["cycles"].items() if c.activated is not None},
          "Activation without a matching selection")
    return results, spectators



def symbiote_pairs(view):
    """Only keep complete two-event returns to the lone primary before Hivemind or a mixed selection."""
    h, bits = view["states"], view["bits"]
    tag, = [k for k, seq in h.items() if seq[0][1] == ABA]
    actor = h[tag][0][2]
    user, = [u for u, p in view["players"].items() if p == actor]
    word = (tag[0] << bits) | tag[1]
    bank, pairs, opened, initial = set(), [], None, None
    for i, row, _, _ in view["selections"]:
        t = row["_gameloop"]
        if bits == 22 and t >= HIVE:
            break
        if row["_userid"]["m_userId"] != user:
            continue
        d = row["m_delta"]
        old = bank
        added = d["m_addUnitTags"]
        if len(added) > 1:
            check(bits == 18 and opened is None and old == {word} and
                  [h[divmod(x, 1 << bits)][0][1] for x in added] == [MON, SYM], "Mixed selection boundary")
            break
        check(row["m_controlGroupId"] == 10 and d["m_subgroupIndex"] == 0, "Other bank or subgroup")
        bank = set(remove_items(sorted(old), d["m_removeMask"])) | set(added)
        if initial is None:
            check(not old and bank == {word}, "First Abathur selection")
            initial = i
            continue
        if d["m_removeMask"] == PILOT_RESET:
            check(bits == 22 and opened is None and len(bank) == 1, "Unexpected hero replacement")
            continue
        check(word in old & bank, "Primary disappeared during attachment")
        if added:
            child, = added
            group, = d["m_addSubgroups"]
            key = divmod(child, 1 << bits)
            start, name, who, live = h[key][0]
            check(d["m_removeMask"] == NO_REMOVAL and opened is None and old == {word} and
                  group == dict(m_unitLink=LINKS[SYM][bits == 22], m_subgroupPriority=9,
                                m_intraSubgroupPriority=1, m_count=1), "Unsupported Symbiote")
            check((name, who, live) == (SYM, actor, True) and t-start in (1, 2) and
                  owner_at(view, key, t) == ((actor, actor), True), "Symbiote birth or owner")
            opened = i, key, t-start
        else:
            check(opened is not None and not d["m_addSubgroups"] and bank == {word}, "Unpaired close")
            first, key, delay = opened
            last, name, who, live = h[key][-1]
            mask = d["m_removeMask"]["Mask"]
            check((name, who, live) == (SYM, actor, False) and t-last in (1, 2) and mask in ((1, 1), (2, 2)),
                  "Lifetime or removal mask")
            pairs.append((first, i, delay, mask[0], t-last, next_generation(view["gen"], key, t)))
            opened = None
    check(initial is not None and pairs and not any(u == user and initial <= i <= pairs[-1][1]
          for i, _, u, _ in view["interrupt"]), "Interrupted Symbiote selection sequence")
    return pairs


def observations(key, view):
    bits = view["bits"]
    pilots, outside = pilot_selections(view)
    pairs = symbiote_pairs(view) if key in (SOURCE, ALTERAC) else []
    stats = Counter()
    for i, row, _, _ in view["shots"]+view["clicks"]+view["pings"]:
        k, t, target = row["_eventid"], row["_gameloop"], unit(row)
        word = target["m_tag"] if target else row["m_unitTag"] if k == 39 else row["m_unit"]
        tag = divmod(word, 1 << bits)
        state = at(view["states"].get(tag, ()), t)
        if not state or state[1] not in WATCH:
            continue
        name, role, owners, active, stamp = classify(view, tag, t)
        phase = "prior_live" if active and stamp < t else "change" if active else "dead"
        stats[f"{name}/{role}/{k}/{phase}"] += 1
        if target:
            check(name in LINKS or (name == MON and bits == 18), "Unknown unit link")
            link = LINKS[name][bits == 22] if name != MON else 36
            check((target["m_targetUnitFlags"], target["m_timer"], target["m_snapshotUnitLink"]) == (111, 0, link)
                  and (target["m_snapshotControlPlayerId"], target["m_snapshotUpkeepPlayerId"]) == owners,
                  "Snapshot differs from owner or link")
            stats[f"{name}/snapshot_link/{link}"] += 1
            if name == DRAGON and role == "player":
                stats["pilot_snapshot"] += 1
                if k == 27 and row["m_abil"] is None and row["m_cmdFlags"] == (524552 if bits == 22 else 1048840):
                    stats["pilot_implicit_target"] += 1
    return dict(game=view["game"], tracker=view["tracker"], rows=view["rows"],
                tracker_frames=view["verified_tracker"], measurements=stats,
                role_links={k: LINKS[k][bits == 22] for k in LINKS if stats[f"{k}/snapshot_link/{LINKS[k][bits == 22]}"]},
                cycles=len(view["cycles"]), pilot_selections=len(pilots), other_user_vehicle_selections=outside,
                selection_delays=Counter(str(delay) for _, delay in pilots.values()), symbiote_pairs=len(pairs),
                symbiote_add_delays=Counter(str(d) for _, _, d, *_ in pairs),
                symbiote_removals=Counter(f"{mask}/{delta}/{status}" for _, _, _, mask, delta, status in pairs))


def summarize(cases):
    check(len(cases) == 14 and {SOURCE, ALTERAC} <= cases.keys() and
          len({c["game"] for c in cases.values()}) == 14, "Role cohort changed")
    controls = {k: c for k, c in cases.items() if k != SOURCE}
    aggregate = Counter()
    delays = Counter()
    for c in controls.values():
        aggregate.update(c["measurements"])
        delays.update(c["selection_delays"])
    check(sum(c["cycles"] > 0 for c in controls.values()) == 12 and delays == {"1": 33, "2": 18, "3": 1} and
          sum(c["other_user_vehicle_selections"] for c in controls.values()) == 1 and
          aggregate["pilot_snapshot"] == 2999 and aggregate[DRAGON+"/snapshot_link/29"] == 3289 and
          aggregate[LOCUST+"/snapshot_link/487"] == 16 and aggregate[NEST+"/snapshot_link/496"] == 6 and
          cases[ALTERAC]["symbiote_pairs"] == 75 and cases[SOURCE]["symbiote_pairs"] == 30 and
          cases[SOURCE]["pilot_selections"] == 4, "Unexpected role support")
    return dict(build=98858, root=ROOT, source=SOURCE, reference_table=PINS[1], cases=cases,
                current=aggregate, pilot_selection_delays=delays, source_mixed_selection_excluded=True,
                target_allocation_verified=False, target_sync_values=0, native_playback_verified=False)


def measure(source, index, observations_dir):
    cases = {}
    for key, path in [(SOURCE, source), *choose(index, observations_dir)]:
        cases[key] = observations(key, collect(path, key))
    return summarize(cases)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source", "index", "observations_dir", "output"):
        cli.add_argument(key, type=Path)
    args = vars(cli.parse_args())
    dest = args.pop("output")
    check(not dest.exists(), "Use a fresh destination")
    report = measure(**args)
    with dest.open("xb") as stream:
        stream.write((json.dumps(report, sort_keys=True, indent=2)+"\n").encode())
    print(report["pilot_selection_delays"], report["current"]["pilot_snapshot"])
