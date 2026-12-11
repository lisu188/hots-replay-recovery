"""Reconstruct selected final score values under the recorded Dragon Shire match timeline."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
import json
from pathlib import Path

from clocked_objective_stats import teams
from literal_inputs_98785 import SOURCE, check, digest
from match_objectives_98858 import HELD_OUT, LEVEL, inspect_recording, number, scripts, town_state
from native_controls_98858 import EXPECTED, ROOT
from click_controls_98858 import STOCK
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from verify_signed_tracker import frames
from well_resources_98785 import WELLS


FIELDS = (b"TeamLevel", b"LessThan3TownStructuresLost", b"RegenGlobes")


def compute(path, build, expected, package):
    p,details,raw = inspect_recording(path,build,expected)
    rows = [r for r,*_ in frames(raw,p)]
    last_score = max(i for i,r in enumerate(rows) if r["_eventid"] == 11)
    rows = rows[:last_score+1]
    roster = teams(path,p,rows)
    with closing(MPQArchive(path)) as arc:
        lobby = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    score_slots = {r["m_playerId"]:lobby[r["m_slotId"]]["m_workingSetSlotId"] for r in rows if r["_eventid"] == 9}
    detail_slots = {r["m_workingSetSlotId"]:r["m_teamId"]+1 for r in details["m_playerList"]}
    check(len(detail_slots) == len(set(score_slots.values())) == 10 and
          all(detail_slots[slot] == roster[n] for n,slot in score_slots.items()), "Different working-set roster")
    final = rows[-1]
    scores = {v["m_name"]:v["m_values"] for v in final["m_instanceList"]}
    check(len(scores) == len(final["m_instanceList"]), "Duplicate score column")
    globes = Counter(number(r,"m_intData",b"PlayerID") for r in rows if r.get("m_eventName") == b"RegenGlobePickedUp")
    player_levels = {n:[] for n in roster}
    for r in rows:
        if r.get("m_eventName") == LEVEL:
            player_levels[number(r,"m_intData",b"PlayerID")].append(number(r,"m_intData",b"Level"))
    lost = Counter(team for _,team,_ in town_state(rows,package).values())
    values = {}
    for n,team in sorted(roster.items()):
        levels = player_levels[n]
        check(levels == list(range(1,levels[-1]+1)), "Incomplete level progression")
        level_entry, = scores[b"Level"][score_slots[n]]
        check(level_entry["m_value"] == levels[-1], "Score/level disagreement")
        values[n] = (levels[-1], int(lost[team] <= 2), globes[n])
    summary = dict(build=build,replay=expected,globe_events=sum(globes.values()),town_losses=sum(lost.values()),
                   conditional_fields=len(FIELDS)*len(roster),nonidentity_score_slots=sum(i != p-1 for p,i in score_slots.items()))
    for index,name in enumerate(FIELDS):
        if build == 41810:
            check(name not in scores,"Column already exists in the source scoreboard")
            continue
        physical = scores[name]
        check(len(physical) == 16 and {slot for slot,v in enumerate(physical) if v} == set(score_slots.values()),
              "Unexpected score slots")
        for n in roster:
            slot = physical[score_slots[n]]
            check(len(slot) == 1 and slot[0]["m_value"] == values[n][index],
                  f"Independent prediction differs in {name.decode()} for slot {n}")
    keyed = {k.decode():{score_slots[n]:values[n][i] for n in roster} for i,k in enumerate(FIELDS)}
    return keyed,summary


def generate(original, wells, stock, library, output, controls):
    check(not output.exists() and digest(wells.read_bytes()) == WELLS and digest(stock.read_bytes()) == STOCK,
          "Fresh destination and verified map packages required")
    lib = scripts(library)
    game = lib["gamelib.galaxy"]
    support = lib["supportlib.galaxy"]
    terms = ['"TeamLevel", UnitXPGetCurrentLevel(libGame_gv_players[lv_iterator].lv_heroUnit, null)',
             'libGame_gv_teams[libGame_gf_EnemyTeamNumberOfPlayer(lp_player)].lv_townKills <= 2',
             '"LessThan3TownStructuresLost", 1','"LessThan3TownStructuresLost", 0',
             '"RegenGlobes", libGame_gv_scoreValues[lp_player].lv_regenGlobes',
             'libGame_gt_PlayerRegenGlobeImpactScoreTracking, c_playerAny, "RegenGlobeImpactSet"',
             'lv_globePickupPlayer = UnitGetOwner(lv_globePickupUnit)',
             'lv_globePickupUnit = EventPlayerEffectUsedUnit(c_effectUnitTarget)']
    check(all(t in game for t in terms) and 'libSprt_gt_DataMiningListenForRegenGlobes, c_playerAny, "RegenGlobeImpactSet"' in support
          and 'lv_triggeringPlayer = EventPlayerEffectUsedUnitOwner(c_effectPlayerTarget)' in support,
          "Current score or statistics producer missing")
    by_hash = {digest(f.read_bytes()):f for f in controls}
    check(len(controls) == len(by_hash) and by_hash.keys() == EXPECTED.keys() | HELD_OUT, "Wrong cohort")
    native = [compute(f,98858,h,stock)[1] for h,f in sorted(by_hash.items())]
    values,source = compute(original,41810,SOURCE,wells)
    report = dict(build=98858,root=ROOT,original=SOURCE,map=WELLS,source=source,controls=native,score_values=values,
                  score_send_loop=None,score_sample_time=None,target_timeline_verified=False,complete_score_frames=0)
    raw = (json.dumps(report,indent=2,sort_keys=True)+"\n").encode()
    with output.open("xb") as dest:
        dest.write(raw)
    return len(raw),digest(raw)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("original","wells","stock","library","output"):
        cli.add_argument(key,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    print(generate(**vars(cli.parse_args())))
