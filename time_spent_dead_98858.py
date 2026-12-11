"""Rebuild terminal time-spent-dead frames from primary hero deaths and level history."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
import re

from build_gate_order_map import definition
from clocked_objective_stats import item, stat
from encoders import encode_tracker_events
from literal_inputs_98785 import SOURCE, check, digest
from match_end_score_98858 import DEAD, GROUPS, XP
from match_objectives_98858 import inspect_recording, number
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from sound_live_globals_98858 import load_sources
from verify_signed_tracker import frames


TEN_ROSTER = ("FaerieDragon", "Anubarak", "Greymane", "Kaelthas", "Nova", "Greymane",
              "Kaelthas", "Tyrande", "Abathur", "Barbarian")


def timer_table(root, index, wells):
    mapscript, libs = load_sources(root, index, wells)
    core, game = libs["heroeslib.galaxy"], libs["gamelib.galaxy"]
    sources = "\n".join([mapscript, *libs.values()])
    table = definition(core, "bool", "libCore_gt_DataDeathTimes_Func")
    values = re.findall(r"libCore_gv_bALDeathTimes\[(\d+)\] = (\d+)\.0;", table)
    check([int(level) for level, _ in values] == list(range(1, 31)), "Unexpected standard timer table")
    check("TriggerExecute(libCore_gt_DataDeathTimes, true, true);" in core and
          re.findall(r"libCore_gv_bALDeathTimeScaler\s*=(?!=)\s*([^;]+);", sources) == ["1.0"] and
          not re.search(r"libCore_gv_bALDeathTimeOverride\s*=(?!=)", sources) and
          not re.search(r"libGame_gf_TurnDeathTimerCapOnOff\(", sources), "Changed standard timer configuration")
    brett = definition(core, "bool", "libCore_gt_BrettTimersSetVariables_Func")
    check("GameCheatsEnabled(c_gameCheatCategoryDevelopment)" in brett and
          sources.count("libCore_gv_brettTimersEnabled = true;") == brett.count("libCore_gv_brettTimersEnabled = true;") == 1,
          "Alternate table has a different activation condition")
    lookup = definition(core, "fixed", "libCore_gf_HeroDeathTime")
    check("lv_deathTime = (libCore_gv_bALDeathTimes[lp_level] * libCore_gv_bALDeathTimeScaler);" in lookup,
          "Changed level-based timer")
    death = definition(game, "bool", "libGame_gt_HeroDeathHeroDies_Func")
    guards = ["libGame_gv_gameOver == false", "lv_deadUnit == libGame_gv_players[lv_deadPlayer].lv_heroUnit",
              "c_unitStateHallucination", '"AbnormalDeath"', '"UltimateEvolutionBuff"', '"BlackSoulstoneCarryBehavior"']
    check(all(g in death for g in guards) and
          "libGame_gf_HeroDeathStartRespawnTimer(lv_deadPlayer, libCore_gf_HeroDeathTime(lv_deadPlayer, UnitLevel(libGame_gv_players[lv_deadPlayer].lv_heroUnit)))" in death,
          "Changed principal death handler")
    start = definition(game, "void", "libGame_gf_HeroDeathStartRespawnTimer")
    check("libGame_gv_players[lp_player].lv_timeSpentDead += lp_initialRespawnTime;" in start and
          "TimerStart(libGame_gv_players[lp_player].lv_respawnTimer, lp_initialRespawnTime, false, c_timeGame);" in start and
          'libGame_gf_ScoreValuesReportRealValueAndLog(lp_player, "TimeSpentDead", libGame_gv_players[lp_player].lv_timeSpentDead);' in start,
          "Changed accumulation or score reporting")
    expire = definition(game, "bool", "libGame_gt_HeroDeathHeroRespawnTimerExpires_Func")
    revive = definition(game, "void", "libGame_gf_HeroDeathRespawnHeroforPlayer")
    check("libGame_gv_gameOver == false" in expire and "lv_heroRequiresCustomRespawn == false" in expire and
          "libGame_gf_HeroDeathRespawnHeroforPlayer(" in expire and "UnitRevive(lv_heroUnit);" in revive and
          "libGame_gv_gameOver = true;" in definition(game, "bool", "libGame_gt_CoreDiesGameOver_Func"),
          "Unexpected core or ordinary revival handlers")
    check("PlayerScoreValueSetFromFixed(lp_player, lp_score, lp_value);" in
          definition(game, "void", "libGame_gf_ScoreValuesReportRealValueAndLog"),
          "Different score value producer")
    publish = definition(libs["supportlib.galaxy"], "void", "libSprt_gf_DataMiningSendEndOfGameDigests")
    packet = publish.split('StatEventCreate("EndOfGameTimeSpentDead");', 1)[1].split("StatEventSend(", 1)[0]
    check('StatEventAddDataInt(StatEventLastCreated(), "PlayerID", lv_player);' in packet and
          'StatEventAddDataFixed(StatEventLastCreated(), "Time", libGame_gv_players[lv_player].lv_timeSpentDead);' in packet,
          "Unexpected terminal death digest")
    return [0] + [int(value) for _, value in values]


def make_wire(player, seconds):
    event = stat(0, DEAD, [item(b"PlayerID", player)], [item(b"Time", seconds * 4096)])
    return encode_tracker_events([event], target_protocol())


def measure(arg):
    h, path, table = arg
    build = 41810 if h == SOURCE else 98858
    protocol, _, raw = inspect_recording(path, build, h)
    with closing(MPQArchive(path)) as arc:
        lobby = protocol.decode_replay_initdata(read_member(arc, "replay.initData"))["m_syncLobbyState"]["m_lobbyState"]
    roster = {i+1:s["m_hero"].decode() for i,s in enumerate(lobby["m_slots"]) if s.get("m_hero")}
    relevant = {p for p,hero in roster.items() if hero in TEN_ROSTER}
    if build == 41810:
        check(tuple(roster.values()) == TEN_ROSTER, "Original hero order changed")
    tags, core_tags, core_deaths = {}, set(), []
    levels, dead, totals, all_totals = {}, {}, Counter(), Counter()
    deaths, notices, level_ticks, closed = defaultdict(list), defaultdict(list), defaultdict(list), []
    previous_name = previous_player = None
    intervals = []
    physical, score = {}, {}
    batch = None
    for r, prev, off, length in frames(raw, protocol):
        k,t = r["_eventid"],r["_gameloop"]
        tag = r.get("m_unitTagIndex"),r.get("m_unitTagRecycle")
        name = r.get("m_eventName")
        p = None
        if k == 1:
            p,typ = r["m_controlPlayerId"],r["m_unitTypeName"]
            if typ == b"KingsCore":
                core_tags.add(tag)
            if t < 150 and p in relevant and typ == ("Hero" + roster[p]).encode():
                check(tag not in tags and p not in tags.values(), "Ambiguous main hero")
                tags[tag] = p
        if k == 2 and tag in core_tags:
            core_deaths.append(t)
        if k == 2 and tag in tags:
            p = tags[tag]
            check(p not in dead and p in levels and not core_deaths, "Death outside tracked life")
            sec = table[levels[p]]
            totals[p] += sec
            earliest = t + 16 * sec
            dead[p] = dict(player_id=p,hero=roster[p],tag_index=tag[0],tag_recycle=tag[1],
                           death_loop=t,recorded_revive_loop=None,death_level=levels[p],timer_seconds_98858=sec,
                           nominal_earliest_normal_revive_loop=earliest,empirical_latest_normal_revive_loop=earliest+1)
            intervals.append(dead[p])
            deaths[p].append((t, levels[p]))
        if k == 12 and tag in tags:
            p = tags[tag]
            interval = dead.pop(p)
            interval["recorded_revive_loop"] = t
            closed.append(t - interval["nominal_earliest_normal_revive_loop"])
        if name in (b"PlayerDeath", b"LevelUp", DEAD, XP):
            p = number(r, "m_intData", b"PlayerID")
            if name == b"LevelUp":
                levels[p] = number(r, "m_intData", b"Level")
                level_ticks[p].append(t)
            if name == b"PlayerDeath":
                notices[p].append(t)
                all_totals[p] += table[levels[p]]
            if name == DEAD:
                check(prev == t and previous_name == XP and previous_player == p and p not in physical,
                      "Unrecognized predecessor for the physical digest")
                check(batch in (None, t), "Split player digest")
                batch = t
                physical[p] = number(r, "m_fixedData", b"Time"), raw[off:off+length]
        if k == 11 and batch is not None and not score:
            col, = (c for c in r["m_instanceList"] if c["m_name"] == b"TimeSpentDead")
            for p in relevant:
                cell, = col["m_values"][p-1]
                score[p] = cell["m_value"]
        previous_name, previous_player = name, p
    check(set(tags.values()) == relevant and set(physical) == set(roster), "Missing players")
    for p in sorted(relevant):
        check([t+1 for t,_ in deaths[p]] == notices[p] and
              all(abs(t-l) > 1 for t,_ in deaths[p] for l in level_ticks[p]),
              "Primary deaths and level clock do not uniquely identify the timer")
    base = dict(players=len(relevant), deaths=sum(len(deaths[p]) for p in relevant),
                open_deaths=len(dead), revive_offset_histogram=dict(sorted(Counter(closed).items())),
                roles=dict(Counter(roster[p] for p in relevant)))
    if build == 98858:
        check(all(offset in (0,1) for offset in closed), "Different observed revival offset")
        for p in relevant:
            value, wire = physical[p]
            check(value == 4096 * totals[p] and make_wire(p, totals[p]) == wire and
                  score[p] == totals[p], "Different current digest, score value, or wire")
        other = [roster[p] for p in roster if all_totals[p] * 4096 != physical[p][0]]
        return {**base, "physical_wire_matches": len(relevant), "default_model_exceptions_all_roles": other}
    check(core_deaths == [19521] and batch == core_deaths[0]+113, "Unexpected TEN end clock")
    payloads = [make_wire(p, totals[p]) for p in sorted(relevant)]
    check(all(totals[p]*4096 != physical[p][0] for p in relevant), "Historical terminal values unexpectedly coincide")
    return {**base, "source_core":core_deaths[0], "conditional_batch_loop":batch,
            "death_levels_by_player":[[level for _, level in deaths[p]] for p in sorted(relevant)],
            "nominal_expiry_of_unpaired_deaths":{p:entry["nominal_earliest_normal_revive_loop"] for p,entry in dead.items()},
            "seconds":[totals[p] for p in sorted(relevant)], "digest_frame_bytes":[len(v) for v in payloads],
            "digest_frame_sha256":[digest(v) for v in payloads], "detached_sha256":digest(b"".join(payloads)),
            "detached_bytes":sum(map(len,payloads)), "bytes":b"".join(payloads),"intervals":intervals}


def main(args):
    table = timer_table(args.root, args.index, args.wells)
    check(digest(args.cohort.read_bytes()) == GROUPS, "Unexpected native cohort")
    groups = json.loads(args.cohort.read_bytes())["rule_groups"][1:]
    native = set().union(*groups)
    paths = {h:Path(v) for h,v in json.loads(args.paths.read_bytes()).items()}
    check(len(native)==24 and set(paths)==native|{SOURCE}, "Different input set")
    with ProcessPoolExecutor(max_workers=3) as pool:
        results = dict(zip(sorted(paths), pool.map(measure, [(h,paths[h],table) for h in sorted(paths)])))
    original = results.pop(SOURCE)
    binary = original.pop("bytes")
    timeline = dict(source_sha256=SOURCE, source_core_death_loop=original["source_core"],
                    window_condition="Uninterrupted normal 98858 timer on original hero death and team-level timeline. Closed native examples have offsets 0 or +1. The empirical latest value is not a hard engine upper bound. Core death may suppress pending revives.",
                    intervals=original.pop("intervals"))
    ledger = (json.dumps(timeline,indent=2,sort_keys=True)+"\n").encode()
    original["intervals_sha256"] = digest(ledger)
    report = dict(source=SOURCE, target_root=ROOT, level_seconds=table[1:], original=original,
                  controls=results, verified_full_match=False)
    if args.intervals:
        with args.intervals.open("xb") as out:
            out.write(ledger)
    with args.output.open("xb") as out:
        out.write(binary)
    data = json.dumps(report,indent=2,sort_keys=True)
    if args.report:
        with args.report.open("xb") as out:
            out.write((data+"\n").encode())
    else:
        print(data)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("root", "index", "wells", "cohort", "paths", "output"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("--intervals",type=Path)
    cli.add_argument("--report",type=Path)
    main(cli.parse_args())
