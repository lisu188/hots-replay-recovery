"""Rebuild sparse terminal talent digests on an audited TEN map and restore the 41-choice baseline."""
from argparse import ArgumentParser
from collections import defaultdict
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from audit_terminal_talents_98858 import audit
from encoders import encode_tracker_events
from literal_inputs_98785 import SOURCE, check, digest, pinned
from match_end_score_98858 import TALENTS
from match_objectives_98858 import HELD_OUT, inspect_recording, number
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import EXPECTED, ROOT
from opening_birth_wire import target_protocol
from talent_inverse_98858 import read_report
from terminal_player_stats_98858 import EXTENDED_TALENTS_REPORT
from terminal_talents_98858 import (DISPATCH_REPORT, check_producer, json_bytes, match_context,
                                     physical_case, terminal_frame)
from verify_signed_tracker import frames


MAP = (2251375, "7550db3c8c88bf27a997228b561f3fdabe082c4889318f3d90186497793f25d0")
PROOF = "5677c763b8299921482ccd4b030f6698e16e627d8b16bd0dbf0a7c9267c8c3b2"
ADDED = {23457, 36521, 50051, 55188, 65350, 67563, 67599, 81111, 83327, 85330}


def anchor(package, expected):
    pinned(package, *expected)
    with closing(MPQArchive(package)) as arc:
        script = read_member(arc, "MapScript.galaxy").decode("utf-8-sig")
    assignments = [s.strip() for s in script.splitlines() if "libCore_gv_mAPMapStringID =" in s]
    check(assignments == ['libCore_gv_mAPMapStringID = "DragonShire";'], "Changed battle map")
    return b"DragonShire"


def choices(path, directory, pin):
    report = read_report(path, pin)
    check(report["source"] == SOURCE and report["map_sha256"] == MAP[1] and report["build"] == 98858,
          "Unverified choice report")
    files = report["paired_streams"]["files"]
    def load(name):
        return pinned(directory/name, files[name]["bytes"], files[name]["sha256"])
    codec = target_protocol()
    awards = codec.decode_replay_tracker_events(load("talent-awards.sparse.private.bin"))
    inputs = codec.decode_replay_game_events(load("game-inputs.private.bin"))
    ledger = json.loads(load("ordinals.private.json"))
    completed = [q for q in report["purchases"] if q["result"] == "projected"]
    grouped, original = defaultdict(list), defaultdict(list)
    for entry, award, command, index in zip(completed, awards, inputs, ledger, strict=True):
        player = number(award, "m_intData", b"PlayerID")
        value, = [v["m_value"].decode() for v in award["m_stringData"] if v["m_key"] == b"PurchaseName"]
        check(index == [entry["source_ordinal"], command["_gameloop"], 110] and
              command["_eventid"] == 110 and command["m_index"] == entry["target_index"] and
              award["_gameloop"] == command["_gameloop"]+1 and award["m_eventName"] == b"TalentChosen"
              and len(grouped[player])+1 == entry["target_tier"] and value == entry["target_talent"],
              "Inconsistent choice or award")
        grouped[player].append(value)
        if entry["source_ordinal"] not in ADDED:
            original[player].append(value)
    check(sum(map(len, original.values())) == 41 and sum(map(len, grouped.values())) == 41+len(ADDED) and
          all(v == grouped[n][:len(v)] for n, v in original.items()), "Prior award prefix changed")
    return grouped, original


def render(context, grouped, map_id, tick):
    full, partial = [], []
    for player, (hero, level, outcome) in sorted(context.items()):
        selected = grouped[player]
        check(level >= 20 and len(selected) <= 7, "Unexpected terminal level or count")
        if len(selected) == 7:
            full.append(terminal_frame(player, context, map_id, selected, tick))
        else:
            partial.append(dict(player=player, hero=hero, team_level=level, outcome=outcome,
                                map=map_id.decode(), assigned_tiers=selected,
                                unresolved_tiers=list(range(len(selected)+1, 8))))
    wire = encode_tracker_events(full, target_protocol())
    check([r for r, *_ in frames(wire, target_protocol())] == full, "Terminal wire mismatch")
    players = [number(r, "m_intData", b"PlayerID") for r in full]
    return wire, json_bytes(partial), players


def assemble(original, source_context, choices_report, group, prior_report, observed, map_id, tick, stage):
    reference = read_report(prior_report, EXTENDED_TALENTS_REPORT)
    check(reference["controls"] == observed and reference["conditional_loop"] == tick, "Changed control evidence")
    current, old = choices(choices_report, group, PROOF)
    before, earlier, keep = render(source_context, old, map_id, tick)
    check((len(before), digest(before)) == (reference["wire_bytes"], reference["wire_sha256"])
          and digest(earlier) == reference["partial_sha256"] and keep == reference["complete_players"],
          "Earlier terminal fields changed")
    data, partial, players = render(source_context, current, map_id, tick)
    check(players == [2, 3, 5, 6, 9, 10], "Other complete players")
    stage.mkdir()
    (stage/"terminal-talents.private.bin").write_bytes(data)
    (stage/"partial.private.json").write_bytes(partial)
    result = audit(original, choices_report, stage)
    check(result["complete_players"] == len(players) and
          result["confirmed_tier_fields"] == 41+len(ADDED), "Another scoreboard result")
    receipt = dict(build=98858, root=ROOT, original=SOURCE, map=MAP[1], conditional_loop=tick,
                   complete_players=players, partial_players=len(source_context)-len(players),
                   qualified_tier_fields=result["confirmed_tier_fields"],
                   unresolved_tier_fields=70-result["confirmed_tier_fields"], purchases=PROOF,
                   controls=observed, wire_bytes=len(data), wire_sha256=digest(data), partial_sha256=digest(partial),
                   inverse=dict(prior_wire_bytes=len(before), prior_wire_sha256=digest(before),
                                prior_partial_sha256=digest(earlier), retained_players=keep),
                   scoreboard_audit=result, target_timeline_verified=False, additional_verified_syncs=0,
                   native_playback_verified=False)
    (stage/"receipt.json").write_bytes(json_bytes(receipt))
    return receipt


def context(original, tick):
    proto, _, raw = inspect_recording(original, 41810, SOURCE)
    historical = [r for r, *_ in frames(raw, proto)]
    check(not any(r.get("m_eventName") == TALENTS for r in historical), "Already has terminal talent data")
    return match_context(original, proto, historical, tick)


def generate(original, package, library, observations, group, output, controls):
    check(not output.exists() and not output.is_symlink(), "Use a fresh destination")
    map_id = anchor(package, MAP)
    check_producer(library)
    dispatch = read_report(observations/"match-end-score-98858.json", DISPATCH_REPORT)
    tick = dispatch["conditional_terminal_dispatch_loop"]
    paths = {digest(f.read_bytes()): f for f in controls}
    check(len(paths) == len(controls) and paths.keys() == EXPECTED.keys() | HELD_OUT, "Different controls")
    observed = [physical_case(f, k, map_id) for k, f in sorted(paths.items())]
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"talents"
        report = assemble(original, context(original, tick), observations/"audit-ten-locust-talents-98858.json",
                          group, observations/"terminal-talents-41-98858.json", observed, map_id, tick, stage)
        check(not output.exists() and not output.is_symlink(), "Destination appeared")
        stage.rename(output)
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("original", "package", "library", "observations", "group", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("controls", nargs=7, type=Path)
    print(json.dumps(generate(**vars(cli.parse_args())), indent=2, sort_keys=True))
