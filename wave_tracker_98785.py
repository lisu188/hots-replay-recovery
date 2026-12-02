"""Rebuild the eleven TEN tracker frames between the gate and the first regular wave."""

import argparse
from collections import Counter
from contextlib import closing
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re

from dragon_loop_zero import upgrade
from encoders import encode_tracker_events
from initial_talent_tracker import stat
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from smartcam_tags import SRC_SCHEMA
from verify_historical_wave_clock import GAME, HOOK, PERIOD, START, TIMER, function
from verify_signed_tracker import frames


MAP = "0aecf5c80bce7b34581e0ba4665cd5cbfb76910d9f7bd3f546ef253efa1e4d35"
DRAGON = "5cb124138d8570dc016bb7d40bd8b9b7735b3e9e1e1526b1c37969fba3491436"
ROOT = "3df8639047d04a9cdb8b3afdae20a3d8"
AWARDS = "358190ed4bd72212265ecf94e8c266c4fd829942dfd2927497862063120f8c9c"
UNITS = {b"FootmanMinion": 3, b"WizardMinion": 1, b"RangedMinion": 3}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def pinned(path, digest, length=None):
    raw = path.read_bytes()
    check(sha256(raw).hexdigest() == digest and (length is None or len(raw) == length),
          "Unexpected input " + path.name)
    return raw


def tracker(path, digest, size, build, protocol):
    pinned(path, digest, size)
    with closing(MPQArchive(path)) as archive:
        header = protocol.decode_replay_header(archive.header["user_data_header"]["content"])
        version = header["m_version"]
        check((version["m_build"], version["m_baseBuild"], header["m_dataBuildNum"]) == (build,) * 3,
              "Build fields disagree")
        if build == 98785:
            check(header["m_ngdpRootKey"]["m_data"].hex() == ROOT, "Wrong data root")
        raw = archive.read_file("replay.tracker.events")
    return frames(raw, protocol), raw, header["m_elapsedGameLoops"]


def map_clock(package, library):
    pinned(package, MAP, 2206738)
    game = pinned(library, GAME).decode("utf-8-sig")
    with closing(MPQArchive(package)) as archive:
        script = read_member(archive, "MapScript.galaxy").decode("ascii").replace("\r\n", "\n")
    hook = function(script, HOOK)
    route = [f"TriggerEnable({START}, false);", f'{START} = TriggerCreate("{HOOK}");',
             f"TriggerAddEventTimer({START}, {TIMER});"]
    check("\n".join("    " + line for line in route) in script, "Timer hook registration differs")
    returns = re.findall(r"^\s*return (.*?);", hook, re.M)
    check(returns == [START + "_Func(testConds, runActions)"], "Wrong timer dispatch")
    delay, = re.findall(r"if \(runActions\) \{\s+Wait\(([\d.]+), c_timeGame\);", hook)
    period, = re.findall(re.escape(PERIOD) + r" = ([\d.]+);", hook)
    callback = function(game, START + "_Func")
    check('libNtve_gf_SetUpgradeLevelForPlayer(lv_itPlayer, "MinionsAreSpawning", 1);' in callback
          and "lv_itPlayer = 1;" in callback and "libCore_gv_bALMaxPlayers" in callback,
          "Upgrade emitter differs")
    ticks = [Decimal(x) * 16 for x in (delay, period)]
    check(ticks == [79, 481], "Unexpected candidate game-clock parameters")
    return tuple(map(int, ticks))


def verify_frame(entry, raw, expected, protocol):
    row, previous, offset, length = entry
    check(row == expected, "Field mismatch in physical tracker")
    physical = encode_tracker_events([{**expected, "_gameloop": expected["_gameloop"] - previous}], protocol)
    check(raw[offset:offset + length] == physical, "Tracker frame differs at its enclosing delta")


def wave_schedule(records, horizon, start, period):
    rows = [e for e, *_ in records]
    cores = {(r["m_unitTagIndex"], r["m_unitTagRecycle"]) for r in rows
             if r["_gameloop"] == 0 and r.get("m_unitTypeName") == b"KingsCore"}
    check(len(cores) == 2, "Wrong initial core set")
    cutoff = min([horizon] + [r["_gameloop"] for r in rows if r["_eventid"] == 2
                 and (r["m_unitTagIndex"], r["m_unitTagRecycle"]) in cores])
    observed = Counter((r["_gameloop"], r["m_unitTypeName"], r["m_controlPlayerId"], r["m_upkeepPlayerId"])
                       for r in rows if r["_eventid"] == 1 and r.get("m_unitTypeName") in UNITS
                       and r["_gameloop"] <= cutoff)
    expected = Counter()
    waves = range(start, cutoff + 1, period)
    for first in waves:
        for lane in range(3):
            for group, (unit, count) in enumerate(UNITS.items()):
                tick = first + 3 * lane + group
                if tick <= cutoff:
                    for side in (11, 12):
                        expected[tick, unit, side, side] += count
    check(expected == observed, "Regular births differ from schedule or ownership")
    return dict(waves=len(waves), births=sum(observed.values()), cutoff=cutoff, first_loop=start, period=period)


def clock_and_upgrades(records, raw, protocol, delay):
    gate, = [e["_gameloop"] for e, *_ in records if e.get("m_eventName") == b"GatesOpen"]
    observed = []
    for name, tick in ((b"GatesAreOpen", gate), (b"MinionsAreSpawning", gate + delay)):
        matches = [(i, f) for i, f in enumerate(records) if f[0].get("m_upgradeTypeName") == name]
        check(len(matches) == 10, "Incomplete roster upgrade")
        for player, (ordinal, frame) in enumerate(matches, 1):
            row = {**upgrade(player, name), "_gameloop": tick}
            verify_frame(frame, raw, row, protocol)
            if name == b"MinionsAreSpawning":
                observed.append((ordinal, row))
    return gate, observed


def generate(source, control, package, gamelib, awards, output=None):
    extra_delay, period = map_clock(package, gamelib)
    old, new = load_protocol(41810), target_protocol()
    check(old.recovery_schema_sha256 == SRC_SCHEMA, "Wrong historical decoder")
    ref, physical, end = tracker(control, DRAGON, 1454835, 98785, new)
    gate_ref, native_rows = clock_and_upgrades(ref, physical, new, 1)
    native_waves = wave_schedule(ref, end, gate_ref + 2, 480)
    original, raw, horizon = tracker(source, SOURCE, 635140, 41810, old)
    delay = native_rows[0][1]["_gameloop"] - gate_ref + extra_delay
    gate, upgrades = clock_and_upgrades(original, raw, old, delay)
    ten_waves = wave_schedule(original, horizon, gate + delay + 1, period)
    target_awards = frames(pinned(awards, AWARDS, 1067), new)
    award, = [r for r, *_ in target_awards if r == stat(682, 9, "AbathurMasteryEnvenomedNestsToxicNest")]
    first = upgrades[0][0] - 1
    verify_frame(original[first], raw, award, old)
    check(len(target_awards) == 10 and [i for i, _ in upgrades] == list(range(first + 1, first + 11))
          and original[first][1] == gate, "Unexpected intervening tracker frame")
    event = original[first + 11][0]
    check(event["_gameloop"] == ten_waves["first_loop"] and event["m_unitTypeName"] == b"FootmanMinion",
          "Different boundary after roster upgrade")
    segment = [award] + [r for _, r in upgrades]
    relative = [{**r, "_gameloop": r["_gameloop"] - gate} for r in segment]
    wire = encode_tracker_events(relative, new)
    check([r for r, *_ in frames(wire, new)] == relative, "Rebased segment does not decode")
    if output is not None:
        with output.open("xb") as file:
            file.write(wire)
    return dict(target=98785, map_sha256=MAP, native_control_sha256=DRAGON, source_sha256=SOURCE,
                projected_awards_sha256=AWARDS, anchor=gate, source_ordinals=[first, first + 10],
                event_loops=[r["_gameloop"] for r in segment], target_bytes=len(wire),
                target_sha256=sha256(wire).hexdigest(), native_regular_waves=native_waves,
                ten_regular_waves=ten_waves, next_source_ordinal=first + 11, next_loop=event["_gameloop"],
                target_unit_tags_verified=False, target_simulation_verified=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "control", "package", "gamelib", "awards"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--output", type=Path)
    print(json.dumps(generate(**vars(cli.parse_args())), indent=2))
