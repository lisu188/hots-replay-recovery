"""Rebuild only recorded ordinary Brightwing targets exactly 4096 above terrain."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from pathlib import Path
import json

import audit_hero_snapshot_orders_98858 as hero
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row, pinned
from native_game_events import encode_game_events as native_encode, iter_game_events

BASE = (269768, "7bcd66596e4a88f6d696decb8c23ca65064cc8134b40273c0e28eb7bfdac12d1")
INDEX = (431226, "9fb1e0aaad6920a82c8ee325dd6a52234b2d0866259a2185edb0dd08674de725")
SLAM = "1ecf62d3407ccd1ec63fda03567f4efb5bd21e9b8ec3794d06599d3b9e0f9279"
NAME = "HeroFaerieDragon"
LINK = 470


def controls(slam, clicks):
    check(all((r["build"], r["root"]) == (98858, hero.ROOT) for r in (slam, clicks)), "Control build")
    witnesses = slam["targets"]
    check([n for n,entry in witnesses.items() if entry["link"] == LINK] == [NAME], "Current link")
    roles = witnesses[NAME]["roles"]
    by_id = {h:r[NAME] for h,r in slam["references"].items() if NAME in r}
    check(len(by_id) == 2 and all(r["implicit"] == r["implicit_flags111_timer0"] > 0
                                 for r in by_id.values()), "Ordinary issues")
    check(roles["implicit"] == roles["implicit_flags111_timer0"] ==
          sum(r["implicit"] for r in by_id.values()) == 111, "Target totals")
    observed = {}
    for entry in clicks["controls"]:
        check(not entry["different_ordinary_lives"].get(NAME), "Contradictory life")
        if entry["sha256"] in by_id:
            check(entry["exact_ordinary_lives"].get(NAME) == 1 and entry["tag_split"] == 22,
                  "Primary life")
            count = entry["strict_prior_live_clicks_by_type"].get(NAME)
            check(count and entry["sha256"] not in observed, "Click witness")
            observed[entry["sha256"]] = count
    check(observed.keys() == by_id.keys() and sum(observed.values()) == 79, "Control identity")
    return dict(control_recordings=len(observed), ordinary_targets=roles["implicit"],
                prior_live_clicks=sum(observed.values()))


def read_controls(directory):
    def load(name, sha):
        data = (directory / (name+"-98858.json")).read_bytes().replace(b"\r\n", b"\n")
        check(digest(data) == sha, "Different controls")
        return json.loads(data)
    return controls(load("slam-snapshots", SLAM), load("click-controls", hero.CONTROL_RECEIPT))


def selected(parent, primary):
    check(len(primary) == 1, "Single primary")
    tag, = primary
    word = (tag[0] << 22) | tag[1]
    matches = 0
    for r in parent.values():
        if r["_eventid"] != 28:
            continue
        d = r["m_delta"]
        groups = (g["m_unitLink"] for g in d["m_addSubgroups"] for _ in range(g["m_count"]))
        for unit, link in zip(d["m_addUnitTags"], groups, strict=True):
            check((unit == word) == (link == LINK), "Different selection binding")
            matches += int(unit == word)
    check(matches == 2, "Selection support")
    return word, matches


def reconstruct(source, wells, curve, intervals, observations, parent):
    evidence = read_controls(observations)
    pinned(source, 635140, SOURCE)
    pinned(wells, 2240899, hero.WELLS)
    old, new = hero.load_protocol(41810), hero.target_protocol()
    with closing(hero.MPQArchive(source)) as arc:
        game = hero.read_member(arc, "replay.game.events")
        tracker = list(old.decode_replay_tracker_events(hero.read_member(arc, "replay.tracker.events")))
    check(digest(game) == SOURCE_GAME_SHA256, "Game digest")
    with closing(hero.MPQArchive(wells)) as arc:
        grid = hero.read_member(arc, "t3SyncHeightMap")
    users = {r["m_userId"]:r["m_playerId"] for r in tracker if r["_eventid"] == 9}
    states = hero.timeline(tracker)
    predicted = hero.independent_histories(hero.lobby_predictions(source,41810), tracker,
                                           hero.source_curve(curve), 19521)
    live = hero.life_test(intervals, predicted, states, hero.OwnerHistory(tracker))
    baseline = {}
    rows = new.decode_replay_game_events(pinned(parent/"game-inputs.private.bin", *BASE))
    for (i,t,k),r in zip(json.loads(pinned(parent/"ordinals.private.json", *INDEX)), rows, strict=True):
        check(i not in baseline and (t,k) == (r["_gameloop"],r["_eventid"]), "Baseline ledger")
        baseline[i] = r
    check(len(baseline) == 26057, "Baseline count")
    word, count = selected(baseline, [tag for tag,(_,name,_) in predicted.items() if name == NAME.encode()])
    peers, offsets = set(), Counter()
    orders, ledger, targets, actors = hero.recover(old,game,states,users,baseline,live,{NAME:LINK},grid,
                                                  elevation=4096, peers=peers, offsets=offsets)
    check(offsets == {4096:30, 4114:1}, "Unexpected source heights")
    check(len(orders) == 30 and len(peers) == 2, "Coverage")
    check(all(r["m_data"]["TargetUnit"]["m_tag"] == word for r in orders), "Primary target")
    native = [native_row(r, orders[j-1]["_gameloop"] if j else 0, new) for j,r in enumerate(orders)]
    wire = native_encode(native)
    check(hero.encode_game_events(orders,new) == wire, "Independent encoding")
    check([f.event for f in iter_game_events(wire)] == native, "Native fields")
    index = json.dumps(ledger,separators=(",",":")).encode()
    report = dict(orders=len(orders), actors=actors, targets=targets, baseline=len(baseline),
                  selections=count, elevation=4096, eligible_offsets=dict(offsets), type_link=LINK, controls=evidence,
                  corruptions_rejected=hero.corruptions((wire,index), orders, ledger, new),
                  wire_sha256=digest(wire), index_sha256=digest(index), wire_bytes=len(wire),
                  index_bytes=len(index), source=SOURCE, map_sha256=hero.WELLS,
                  execution_verified=False, synchronization_verified=False,
                  world_positions_recomputed=False, same_tick_peer_confirmations=len(peers))
    return (wire,index), report


def audit(source, wells, curve, intervals, observations, parent, branch):
    expected, report = reconstruct(source,wells,curve,intervals,observations,parent)
    hero.verify(expected, (branch/"game-inputs.private.bin").read_bytes(),
                (branch/"ordinals.private.json").read_bytes())
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("source","wells","curve","intervals","observations","parent","branch"):
        cli.add_argument(arg, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
