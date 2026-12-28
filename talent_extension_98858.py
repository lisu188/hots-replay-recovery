"""Translate the isolated tier-two purchases and their dependent choices on the TEN well map."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from check_talent_selector_path_98858 import (READER, WELL, historical_choices, reconstruct, reproduce,
                                              trees_for)
from encoders import encode_game_events, encode_tracker_events
from initial_talent_tracker import stat
from literal_inputs_98785 import SOURCE, check, digest
from opening_birth_wire import target_protocol
from talent_fourth_98858 import CONTROL, WITNESS
from talent_inverse_98858 import PROJECTION, read_report

CORPUS = "29218564fa9e76f47c5ee78a413be431b5c5570016d82d20c95686e422eb4a07"
DIRECT = {14242, 14854, 14911}


def cell_coverage(corpus):
    check(corpus["build"] == 98858 and corpus["witness"] == CONTROL
          and tuple(corpus["choice"]) == WITNESS, "Wrong witness")
    cells = Counter()
    for label, amount in corpus["coordinates"].items():
        tier, column, index = map(int, label.split("/"))
        check(type(amount) is int and amount > 0 and 1 <= tier <= 7 and 0 <= index < 32
              and 1 <= column <= (5 if tier == 7 else 4),
              "Invalid stock cell")
        cells[tier, column] += amount
    check(cells[2, 4] == 1 and corpus["coordinates"].get("2/4/7") == 1 and cells.total() == 5267,
          "Unverified fourth column")
    return cells


def qualify(earlier, predicted, named, cells):
    prior = {r["source_ordinal"]:r for r in earlier["purchases"]}
    kept = {n for n, r in prior.items() if r["result"] == "projected"}
    check(len(kept) == 28 and len(prior) == len(earlier["purchases"]) == 70 and
          kept < predicted.keys() == named.keys() and len(predicted) == 41, "Changed historical coverage")
    added = predicted.keys() - kept
    direct = {n for n in added if named[n][2:4] == (2, 4)}
    check(direct == DIRECT and all(predicted[n] == 6 for n in direct), "Wrong map-specific selector")
    unlocked = {named[n][0]:named[n][1] for n in direct}
    check(len(unlocked) == 3, "Duplicate owner")
    for n in predicted:
        owner, tick, tier, column, title = named[n]
        r = prior[n]
        check((predicted[n], tier, column, title) ==
              (r["target_index"], r["target_tier"], r["target_column"], r["target_talent"]),
              "Different target tree entry")
        if n in kept:
            continue
        check(cells.get((tier, column), 0) > 0, "Absent stock coordinate")
        if n in direct:
            check(r["result"] == "no_physical_tier_column_reference", "Unexpected direct gap")
        else:
            check(r["result"] == "earlier_tier_unresolved" and tier > 2 and
                  owner in unlocked and unlocked[owner] < tick, "Unrelated or premature dependent choice")
    return kept, added


def rows_for(ids, predicted, named, selection):
    events, awards = {}, []
    for n in sorted(ids):
        who, tick, _, _, title = named[n]
        check(selection[n]["_gameloop"] == tick and selection[n]["_eventid"] == 110,
              "Different event or timing")
        events[n] = dict(selection[n], m_index=predicted[n])
        awards.append(stat(tick+1, who, title))
    return events, awards


def emit(folder, events, awards):
    folder.mkdir()
    p = target_protocol()
    ledger = [[n,r["_gameloop"],r["_eventid"]] for n,r in events.items()]
    (folder/"game-inputs.private.bin").write_bytes(encode_game_events(list(events.values()), p))
    (folder/"ordinals.private.json").write_bytes(json.dumps(ledger, separators=(",",":")).encode())
    (folder/"talent-awards.sparse.private.bin").write_bytes(encode_tracker_events(awards, p))
    return reproduce(events, awards, folder)


def run(a):
    earlier = read_report(a.projection, PROJECTION)
    cells = cell_coverage(read_report(a.controls, CORPUS))
    check(not a.output.exists() and earlier["map_sha256"] == WELL
          and json.loads(a.reader.read_bytes())["resolved_tree_sha256"] == READER, "Destination or map")
    trees, defined = trees_for(a.package, a.manifest, a.selected, a.reader, a.historical)
    history, decisions, selection = historical_choices(a.source, a.historical)
    predicted, named, checks = reconstruct(history, decisions, trees, defined)
    kept, added = qualify(earlier, predicted, named, cells)
    prior_files = reproduce(*rows_for(kept, predicted, named, selection), a.prior)
    check(prior_files == earlier["files"], "Different 28-choice input")
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        stage = Path(tmp)/"talents"
        files = emit(stage, *rows_for(predicted, predicted, named, selection))
        extension = emit(stage/"extension", *rows_for(added, predicted, named, selection))
        changes = []
        for n in sorted(added):
            _, _, tier, column, title = named[n]
            changes.append(dict(ordinal=n, before=selection[n]["m_index"], after=predicted[n], tier=tier,
                                column=column, talent=title, current_coordinate_witnesses=cells[tier,column]))
        report = dict(source=SOURCE, target_build=98858, map_sha256=WELL, current_controls=CORPUS,
                      baseline=PROJECTION, direct=sorted(DIRECT), dependent=sorted(added-DIRECT),
                      prior_files=prior_files, files=files, extension=extension, changes=changes,
                      original=70, admitted=len(predicted), missing=70-len(predicted), checks=checks,
                      same_hero_required_for_coordinate=False, selector_six_inferred_from_map=True,
                      historical_levels_and_timing_assumed=True, execution_verified=False,
                      synchronization_verified=False, playback_verified=False)
        (stage/"receipt.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
        stage.rename(a.output)
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","historical","package","manifest","selected","reader","projection","prior",
                 "controls","output"):
        cli.add_argument(name, type=Path)
    result = run(cli.parse_args())
    print(result["admitted"], result["direct"], result["extension"])
