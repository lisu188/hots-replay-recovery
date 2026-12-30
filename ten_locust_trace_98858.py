"""Verify the historical timer, brood groups, nest replacements and active-item orders in TEN."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from ten_bomb_cost_98858 import TRACKER, verify_frame_series

RECORDER = (18194997, "2529d6a059df8af7315c5675728c5f2a8a7ccdf648dd60cf4603e4c1e002a93a")
NORMAL, SIEGE = b"AbathurLocustNormal", b"AbathurLocustBombardStrain"
SWARM, PLACE = b"AbathurLocustSwarm", b"AbathurLocustNestItem"
NEST = b"AbathurLocustNest"
ORDERS = {SWARM: (197, 67599, b"AbathurCombatStyleLocustSwarm"), PLACE: (206, 85330, b"AbathurMasteryLocustMaster")}


def tag(r):
    return r["m_unitTagIndex"]*262144+r["m_unitTagRecycle"]


def cell(r):
    return r["m_x"], r["m_y"]


def timeline(rows):
    births, deaths, ordinals = {}, {}, set()
    for i, r in enumerate(rows):
        if r["_eventid"] == 1 and r["m_controlPlayerId"] == 9 and b"Locust" in r["m_unitTypeName"]:
            check(tag(r) not in births, "Repeated unit")
            births[tag(r)] = r
            ordinals.add(i)
        elif r["_eventid"] == 2 and tag(r) in births:
            check(tag(r) not in deaths, "Repeated death")
            deaths[tag(r)] = r
            ordinals.add(i)
    check(Counter(r["m_unitTypeName"] for r in births.values()) ==
          {NORMAL: 34, SIEGE: 80, SWARM: 1, PLACE: 1, NEST: 4} and len(deaths) == 112, "Inventory")
    return births, deaths, ordinals


def evolutions(game, tracker, ordinals):
    """Check all six handovers. The source unit disappears one loop after the new unit arrives."""
    sources = {tag(r): (j, r) for j, r in enumerate(tracker) if r["_eventid"] == 1}
    selected = {}
    for i, cast in enumerate(game):
        if cast["_eventid"] != 27 or cast["_userid"]["m_userId"] != 8 or (
                cast["m_abil"] or {}).get("m_abilLink") != 45:
            continue
        key = cast["m_data"]["TargetUnit"]["m_tag"]
        tick = cast["_gameloop"]
        birth, original = sources[key]
        new, = [j for j, r in enumerate(tracker) if r["_gameloop"] == tick and
                r.get("m_unitTypeName") == b"AbathurEvolvedMonstrosity" and r["_eventid"] == 1]
        death, = [j for j, r in enumerate(tracker) if r["_eventid"] == 2 and tag(r) == key]
        check(original["_gameloop"] <= tick and tracker[new]["m_controlPlayerId"] == 9 and
              key != tag(tracker[new]) and tracker[death]["_gameloop"] == tick+1 and
              cell(tracker[new]) == cell(tracker[death]) and tracker[death]["m_killerUnitTagIndex"] is None,
              "Different target handover")
        selected[i] = original["m_unitTypeName"]
        ordinals.update((birth, new, death))
    check(len(selected) == 6 and [i for i, name in selected.items() if b"Locust" in name] == [50189],
          "Other evolution history")
    return selected


def core_loss(tracker, ordinals):
    cores = {tag(r): j for j, r in enumerate(tracker) if r.get("m_unitTypeName") == b"KingsCore"
             and r["_eventid"] == 1 and r["_gameloop"] == 0}
    death, = [j for j, r in enumerate(tracker) if r["_eventid"] == 2 and tag(r) in cores]
    end = tracker[death]["_gameloop"]
    check(len(cores) == 2 and end == 19521 and tracker[-1]["_gameloop"] == 19680 and
          not any(r["_eventid"] == 1 and r["_gameloop"] > end for r in tracker),
          "Unexpected terminal spawns")
    ordinals.update((*cores.values(), death))
    return end


def lifetimes(game, tracker, births, deaths, ordinals, end):
    stats = {NORMAL: Counter(), SIEGE: Counter()}
    changed = []
    for key, born in births.items():
        name = born["m_unitTypeName"]
        if name not in stats:
            continue
        siege = born["_gameloop"] > game[50077]["_gameloop"]
        check(name == (SIEGE if siege else NORMAL), "Different strain transition")
        if key not in deaths:
            check(0 <= end-born["_gameloop"] < 400, "Overdue lifetime")
            stats[name]["still_in_window"] += 1
            continue
        death = deaths[key]
        elapsed = death["_gameloop"]-born["_gameloop"]
        check(0 < elapsed <= 400, "Lifetime out of bounds")
        if death["m_killerPlayerId"] != 9:
            check(elapsed < 400 and death["m_killerPlayerId"] in (1, 2, 3, 4, 5, 11), "Different external death")
            stats[name]["earlier_external"] += 1
            continue
        check(death["m_killerUnitTagIndex"] is None and death["m_killerUnitTagRecycle"] is None,
              "Another credited unit")
        if elapsed == 400:
            stats[name]["owner_at_400"] += 1
            continue
        cast = game[50189]
        check((elapsed, born["_gameloop"], name, death["_gameloop"]) == (290, 8440, NORMAL, 8730) and
              cast["_eventid"] == 27 and cast["_userid"]["m_userId"] == 8 and cast["_gameloop"] == 8729 and
              cast["m_data"]["TargetUnit"]["m_tag"] == key and cast["m_abil"]["m_abilLink"] == 45,
              "Different early owner removal")
        new, = [j for j, r in enumerate(tracker) if r["_eventid"] == 1 and
                r["_gameloop"] == cast["_gameloop"] and cell(r) == cell(death)]
        check(tracker[new]["m_unitTypeName"] == b"AbathurEvolvedMonstrosity" and
              tracker[new]["m_controlPlayerId"] == 9 and tag(tracker[new]) != key, "No transformation")
        ordinals.add(new)
        changed.append(elapsed)
        stats[name]["converted_to_monstrosity"] += 1
    check(changed == [290] and stats[NORMAL] == {"owner_at_400": 7, "earlier_external": 26,
          "converted_to_monstrosity": 1} and stats[SIEGE] == {"owner_at_400": 42, "earlier_external": 33,
          "still_in_window": 5}, "Changed lifespan evidence")
    return {key.decode(): dict(v) for key, v in stats.items()}


def buttons(game, tracker, births, deaths, ordinals):
    items = {}
    chosen = set()
    for j, row in enumerate(tracker):
        if row.get("m_eventName") != b"TalentChosen" or row["m_intData"] != [dict(m_key=b"PlayerID", m_value=9)]:
            continue
        title = row["m_stringData"][0]["m_value"]
        check(title not in chosen, "Repeated selection")
        chosen.add(title)
        for link, (_, i, identifier) in ORDERS.items():
            if title != identifier:
                continue
            r = game[i]
            key, = [k for k, unit in births.items() if unit["m_unitTypeName"] == link]
            check(r["_eventid"] == 110 and r["_userid"]["m_userId"] == 8 and
                  r["_gameloop"]+1 == row["_gameloop"] == births[key]["_gameloop"] and key not in deaths,
                  "Item birth and award mismatch")
            items[key] = link
            ordinals.add(j)
    check(len(chosen) == 7 and len(items) == 2 and b"AbathurCombatStyleBombardStrain" in chosen and
          not chosen.intersection({b"AbathurCombatStyleAssaultStrain", b"AbathurCombatStyleSurvivalInstincts"}),
          "Other strain or survival bonus")
    attempts = defaultdict(list)
    for i, r in enumerate(game):
        if r["_eventid"] != 27 or r["_userid"]["m_userId"] != 8:
            continue
        if (r["m_abil"] or {}).get("m_abilLink") != 365:
            check(r["m_otherUnit"] not in items, "Another order with this item")
            continue
        key = r["m_otherUnit"]
        check(key in items and r["m_abil"]["m_abilCmdIndex"] == 4 and r["m_cmdFlags"] == 256 and
              r["_gameloop"] > births[key]["_gameloop"] and "TargetPoint" in r["m_data"], "Other item use")
        attempts[items[key]].append(i)
    check(len(attempts[SWARM]) == 9 and len(attempts[PLACE]) == 4, "Other issue count")
    return attempts


def schedules(game, attempts, births, deaths, end):
    groups = defaultdict(list)
    nests = {}
    for key, r in births.items():
        if r["m_unitTypeName"] == SIEGE:
            groups[r["_gameloop"]].append(cell(r))
        if r["m_unitTypeName"] == NEST:
            check(r["_gameloop"] not in nests, "Multiple nests")
            nests[r["_gameloop"]] = key
    check(Counter(map(len, groups.values())) == {1: 53, 3: 9}, "Other birth groups")
    batches = sorted(t for t, positions in groups.items() if len(positions) == 3)
    clocks = {k: [game[i]["_gameloop"] for i in attempts[k]] for k in (SWARM, PLACE)}
    for times in (batches, *clocks.values()):
        check(all(b-a >= 720 for a, b in zip(times, times[1:])), "Too short for the old cooldown")
    lag = [t-s for s, t in zip(clocks[SWARM], batches, strict=True)]
    check(lag == [5, 5, 5, 11, 24, 10, 5, 5, 5], "Different brood timing")
    for j, t in zip(attempts[SWARM], batches, strict=True):
        point = game[j]["m_data"]["TargetPoint"]
        check(all(max(abs(point[k]//4096-c) for k, c in zip("xy", loc)) <= 7 for loc in groups[t]),
              "Brood coordinates outside observed range")
    check(sorted(nests) == clocks[PLACE], "No nest on issue")
    series, ended = [], []
    for j, t in zip(attempts[PLACE], sorted(nests), strict=True):
        key = nests[t]
        point = game[j]["m_data"]["TargetPoint"]
        pos = cell(births[key])
        check(pos == (point["x"]//4096, point["y"]//4096), "Nest position")
        stop = deaths[key]["_gameloop"] if key in deaths else end
        nearby = [u for u in sorted(groups) if t <= u < stop and pos in groups[u]]
        check(nearby == list(range(t+17, stop, 240)), "Spawn timing mismatch")
        series.append(len(nearby))
        ended.append(stop)
    check(ended[:2] == [t+1 for t in clocks[PLACE][1:3]] and ended[2] == 18377 < clocks[PLACE][3]
          and nests[clocks[PLACE][3]] not in deaths, "Nest replacements")
    return dict(brood_orders=clocks[SWARM], triple_birth_loops=batches, delays=lag, nest_orders=clocks[PLACE],
                nest_counts=series, first_nest_delay=17, subsequent_interval=240, replacement_delay=1,
                order_intervals_under_75s=sum(b-a < 1200 for a, b in zip(clocks[SWARM], clocks[SWARM][1:])),
                attribution_proven=False)


def recorder_rows(path, game, attempts):
    with ZipFile(BytesIO(pinned(path, *RECORDER))) as z:
        mapping = json.loads(z.read("source-to-output.json"))
        wire = z.read("game-inputs.bin")
    wanted = {mapping[n]: (n, ORDERS[link][0]) for link, nums in attempts.items() for n in nums}
    wanted[mapping[50189]] = (50189, 196)
    check(None not in wanted and len(wanted) == 14, "Missing current ability translation")
    p, prior, matches = target_protocol(), 0, 0
    for i, (row, frame) in enumerate(zip(p.decode_replay_game_events(wire), iter_game_events(wire), strict=True)):
        if i in wanted:
            n, label = wanted[i]
            original = game[n]
            data = original["m_data"]
            if n == 50189:
                target = data["TargetUnit"]
                slot, generation = divmod(target["m_tag"], 262144)
                check(target["m_snapshotUnitLink"] == 32, "Other source locust")
                data = {"TargetUnit": dict(target, m_tag=slot*4194304+generation, m_snapshotUnitLink=487)}
            check(native_row(row, prior, p) == frame.event and row["_eventid"] == 27 and row["m_otherUnit"] is None
                  and row["m_abil"] == dict(m_abilLink=label, m_abilCmdIndex=0, m_abilCmdData=None)
                  and row["m_data"] == data and all(row[k] == original[k] for k in
                  ("_userid", "_gameloop", "m_sequence", "m_cmdFlags")), "Different current order")
            matches += 1
        prior = row["_gameloop"]
    check(matches == 14 and i+1 == 80863, "Unverified destination")
    return matches


def study(source, recorder):
    pinned(source, 635140, SOURCE)
    with closing(MPQArchive(source)) as arc:
        raw = read_member(arc, "replay.game.events")
        events = read_member(arc, "replay.tracker.events")
    check(digest(raw) == SOURCE_GAME_SHA256 and (len(events), digest(events)) == TRACKER, "Other members")
    p = load_protocol(41810)
    tracker = list(p.decode_replay_tracker_events(events))
    game = list(p.decode_replay_game_events(raw))
    actor, = [i for i, row in enumerate(tracker) if row["_eventid"] == 1 and
              row["m_unitTypeName"] == b"HeroAbathur"]
    setup, = [i for i, row in enumerate(tracker) if row["_eventid"] == 9 and row["m_playerId"] == 9]
    check(tracker[actor]["m_controlPlayerId"] == 9 and tracker[setup]["m_userId"] == 8,
          "Different source character")
    births, deaths, ordinals = timeline(tracker)
    ordinals.update((actor, setup))
    evolved = evolutions(game, tracker, ordinals)
    end = core_loss(tracker, ordinals)
    life = lifetimes(game, tracker, births, deaths, ordinals, end)
    attempts = buttons(game, tracker, births, deaths, ordinals)
    timings = schedules(game, attempts, births, deaths, end)
    indices = set(attempts[SWARM]+attempts[PLACE]+[50077, 67599, 85330]) | evolved.keys()
    return dict(format="ten-locust-trace-v1", source=SOURCE, recorder=RECORDER[1], lifetimes=life, schedules=timings,
                core_loss=end, tracker_end=tracker[-1]["_gameloop"], evolution_handoffs=len(evolved),
                game_frames_checked=verify_frame_series(raw, game, p, indices),
                tracker_frames_checked=verify_frame_series(events, tracker, p, ordinals, True),
                recorder_frames_checked=recorder_rows(recorder, game, attempts),
                target_sync_values=0, simulation_verified=False, native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("recorder", type=Path)
    print(json.dumps(study(**vars(cli.parse_args())), indent=2, sort_keys=True))
