"""Audit Kael'thas talent awards and inventory casts in TEN, including a compressed repeat."""
from argparse import ArgumentParser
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
from ten_hero_effects_98858 import OLD
from ten_locust_trace_98858 import tag

RECORDER = (19538419, "f81ca4921fa9c0c876bc0594ef9b283ff0ec2d130c9cc842e9fc246679cd571e")
LEVELS = (1, 4, 7, 10, 13, 16, 20)
ORDERS = (90155, 90171, 99589, 103405)
CELLS = {4: (2, 3, 7, 10, 13, 15, 20), 7: (2, 3, 6, 9, 13, 15, 19)}


def purchases(game, tracker, roster):
    setup = {}
    heroes, awards, indices = {}, {}, set()
    for j, r in enumerate(tracker):
        if r["_eventid"] == 9 and r["m_playerId"] in CELLS:
            check(r["m_userId"] not in setup, "Duplicate user")
            setup[r["m_userId"]] = r["m_playerId"]
        elif r["_eventid"] == 1 and r["m_unitTypeName"] == b"HeroKaelthas":
            check(r["m_controlPlayerId"] not in heroes, "Duplicate Kael'thas")
            heroes[r["m_controlPlayerId"]] = r["_gameloop"]
        elif r.get("m_eventName") == b"TalentChosen" and r["m_intData"][0]["m_value"] in CELLS:
            who = r["m_intData"][0]["m_value"]
            check(r["m_intData"] == [dict(m_key=b"PlayerID", m_value=who)] and
                  (who, r["_gameloop"]) not in awards, "Duplicate award")
            title, = r["m_stringData"]
            check(title["m_key"] == b"PurchaseName", "Other award field")
            awards[who, r["_gameloop"]] = title["m_value"].decode()
        else:
            continue
        indices.add(j)
    check(setup == {3: 4, 6: 7} and heroes.keys() == CELLS.keys() and len(awards) == 14, "Wrong players")
    rows = {who: [] for who in CELLS}
    tiers = roster["talents"]
    ordered = [(level, c, t["id"]) for level in LEVELS for c, t in enumerate(tiers[str(level)], 1)]
    for n, cmd in enumerate(game):
        if cmd["_eventid"] != 110 or cmd["_userid"]["m_userId"] not in setup:
            continue
        who = setup[cmd["_userid"]["m_userId"]]
        index, tick = cmd["m_index"], cmd["_gameloop"]
        check(0 <= index < len(ordered) and heroes[who] <= tick, "Missing hero or ability")
        level, column, name = ordered[index]
        check(level == LEVELS[len(rows[who])] and awards.pop((who, tick+1), None) == name,
              "Wrong award timing, name or level")
        rows[who].append(dict(player=who, ordinal=n, loop=tick, index=index, level=level, column=column, talent=name))
    check(not awards and {k: tuple(x["index"] for x in v) for k, v in rows.items()} == CELLS,
          "Other selection order")
    return rows, indices


def item_attempts(game, tracker, last, indices):
    birth, = [j for j, r in enumerate(tracker) if r.get("m_unitTypeName") == b"TalentArcanePower"
              and r["_eventid"] == 1]
    unit = tracker[birth]
    key = tag(unit)
    check(unit["m_controlPlayerId"] == last["player"] == 4 and last["talent"] == "GenericArcanePower" and
          last["loop"]+1 == unit["_gameloop"] and not any(
              r["_eventid"] == 2 and tag(r) == key for r in tracker), "Unrelated or expired item")
    indices.add(birth)
    rows = {}
    active = None
    for i, r in enumerate(game):
        if r["_eventid"] == 27 and r.get("m_otherUnit") == key:
            check(r["_userid"]["m_userId"] == 3 and r["_gameloop"] > unit["_gameloop"] and
                  r["m_abil"] == dict(m_abilLink=365, m_abilCmdIndex=3, m_abilCmdData=None) and
                  r["m_cmdFlags"] == 1048832 and r["m_data"] == {"None": None}, "Other command")
        if r["_userid"]["m_userId"] != 3:
            continue
        if r["_eventid"] == 27:
            active = i if r["m_otherUnit"] == key else None
        elif r["_eventid"] != 103 or r["m_state"] != 2:
            continue
        if active is not None:
            rows[i] = active
    check(tuple(rows) == ORDERS and list(rows.values()) == [90155, 90155, 99589, 103405] and
          game[90171]["m_sequence"] == game[90155]["m_sequence"]+1, "Other issue sequence")
    ticks = [game[i]["_gameloop"] for i in rows]
    check(ticks == [16849, 16851, 18384, 19352], "Other issue times")
    return rows, dict(birth_loop=unit["_gameloop"], issue_loops=ticks, direct=3, repeated=1,
                      intervals=[b-a for a, b in zip(ticks, ticks[1:])], cooldown_loops=960,
                      successful_casts=None, inferred_ability=49)


def translated(recorder, game, selected):
    with ZipFile(BytesIO(pinned(recorder, *RECORDER))) as archive:
        mapping = json.loads(archive.read("source-to-output.json"))
        wire = archive.read("game-inputs.bin")
    wanted = {mapping[n]: n for n in selected}
    check(len(wanted) == 4 and None not in wanted, "Missing current ability command")
    p, before, seen = target_protocol(), 0, 0
    for i, (row, frame) in enumerate(zip(p.decode_replay_game_events(wire), iter_game_events(wire), strict=True)):
        if i in wanted:
            n = wanted[i]
            check(native_row(row, before, p) == frame.event and row["_eventid"] == 27 and
                  row["m_abil"] == dict(m_abilLink=49, m_abilCmdIndex=0, m_abilCmdData=None) and
                  row["m_cmdFlags"] == 524544 and row["m_otherUnit"] is None and row["m_data"] == {"None": None}
                  and all(row[k] == game[n][k] for k in ("_gameloop", "_userid", "m_sequence")),
                  "Other Arcane Power action")
            seen += 1
        before = row["_gameloop"]
    check(seen == 4 and i+1 == 80865, "Different recorder")
    return seen


def study(source, roster, recorder):
    pinned(source, 635140, SOURCE)
    old, = [r for r in json.loads(pinned(roster, *OLD)) if r["id"] == "Kaelthas"]
    with closing(MPQArchive(source)) as arc:
        raw = read_member(arc, "replay.game.events")
        events = read_member(arc, "replay.tracker.events")
    check(digest(raw) == SOURCE_GAME_SHA256 and (len(events), digest(events)) == TRACKER, "Other members")
    p = load_protocol(41810)
    tracker = list(p.decode_replay_tracker_events(events))
    game = list(p.decode_replay_game_events(raw))
    both, indices = purchases(game, tracker, old)
    rows, evidence = item_attempts(game, tracker, both[4][-1], indices)
    picks = sorted(both[4]+both[7], key=lambda r: r["ordinal"])
    selected = set(rows) | {r["ordinal"] for r in picks}
    return dict(format="ten-kael-trace-v1", source=SOURCE, original=OLD[1], recorder=RECORDER[1],
                choices=picks, arcane_power=evidence, tracker_frames_checked=verify_frame_series(
                    events, tracker, p, indices, True), game_frames_checked=verify_frame_series(raw, game, p, selected),
                recorder_frames_checked=translated(recorder, game, rows), target_sync_values=0,
                ability_link_physically_observed=False, native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "roster", "recorder"):
        cli.add_argument(name, type=Path)
    print(json.dumps(study(**vars(cli.parse_args())), indent=2, sort_keys=True))
