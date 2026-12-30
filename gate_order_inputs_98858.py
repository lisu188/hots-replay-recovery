"""Translate TEN's held order at loop 798 using the last recorded unseen target."""
from argparse import ArgumentParser
from contextlib import closing
import json
from pathlib import Path

from fire_records_98858 import commands
from gate_order_controls_98858 import hidden, ordinary
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from offline_checkpoint_98858 import record
from protocol_loader import load_protocol
from recorder_form_98858 import PROJECTIONS
from role_controls_98858 import unit
from sparse_extension_98858 import baseline, extend
from stored_targets_98858 import stored_targets
from ten_bomb_cost_98858 import TRACKER, verify_frame_series

CONTROLS = (3757, "b8d85e13811407bc9627666cfc7e7997c3458c4f8d0b1701958857f87b439318")
BRANCH = "retained-hidden-gate-v1"
ORDINAL = 3653
GATE = b"TownGateL215BLUR"


def gate(events, tracker, previous, mapping):
    """Use sighted views to check the identity, never to fill an unseen tag."""
    old = events[3634]["m_target"]
    check(hidden(("TargetUnit", old)) and old["m_snapshotControlPlayerId"] == old["m_snapshotUpkeepPlayerId"] == 12
          and old["m_snapshotUnitLink"] == 499, "Different unseen operand")
    x, y = [old["m_snapshotPoint"][k] for k in "xy"]
    born, = [e for e in tracker if e["_eventid"] == 1 and
             (e["m_x"]*4096, e["m_y"]*4096) == (x, y)]
    tag = born["m_unitTagIndex"], born["m_unitTagRecycle"]
    states = {j for j, e in enumerate(tracker) if (e.get("m_unitTagIndex"), e.get("m_unitTagRecycle")) == tag}
    check(born["m_unitTypeName"] == GATE and born["m_controlPlayerId"] == born["m_upkeepPlayerId"] == 12 and
          [(tracker[j]["_eventid"], tracker[j]["_gameloop"]) for j in sorted(states)] == [(1, 0), (2, 7988)],
          "Not the recorded gate")
    indices, at_death = set(), 0
    for i, e in enumerate(events):
        q = unit(e)
        if not q or q["m_snapshotPoint"] != old["m_snapshotPoint"]:
            continue
        check(mapping[i] is not None, "Gate operand has no parent")
        current = unit(previous[mapping[i]])
        if i == 3634:
            check(current == dict(old, m_snapshotUnitLink=264), "Hidden operand changed")
        else:
            at_death += e["_gameloop"] == 7988
            check(798 < e["_gameloop"] <= 7988 and q == dict(old, m_targetUnitFlags=111,
                  m_tag=tag[0]*262144+tag[1]) and current == dict(q, m_snapshotUnitLink=264,
                  m_tag=tag[0]*4194304+tag[1]), "Conflicting visible operand")
        indices.add(i)
    check(len(indices) == 41 and 3634 in indices and at_death == 1, "Changed observations at this position")
    return indices, states


def issue(events, old):
    """Only a fresh number after a closed, identical descriptor with no intervening target."""
    e = events[ORDINAL]
    q = e["_userid"]
    users = [(j, rec) for j, rec in enumerate(events) if rec["_userid"] == q]
    recent = [(j, r["_gameloop"], r["_eventid"], r.get("m_sequence"), r.get("m_state"))
              for j, r in users if 3634 <= j <= 3658 and r["_eventid"] in (25, 27, 28, 29, 101, 102, 103, 104, 105)]
    check(recent == [(3634, 795, 105, 27, None), (3635, 795, 103, 27, 2), (3649, 797, 103, None, 0),
                     (3653, 798, 103, 28, 2), (3658, 799, 27, 29, None)], "Different local order")
    check([i for i, r in users if r.get("m_sequence") == 28 and r["_eventid"] in (27, 103, 104, 105)] ==
          [ORDINAL] and [i for i, r in users if i <= ORDINAL and r["_eventid"] in (25, 28, 29, 101, 102)] ==
          [396], "Ambiguous number or selection")
    bindings = [c for c in commands(events) if c.user == q["m_userId"] and c.issue in (3635, ORDINAL)]
    check([(c.template, c.hold, c.target, c.followers) for c in bindings] ==
          [(426, True, 3634, [3649]), (426, True, None, [])], "Not the same held order")
    kept = stored_targets(events)[ORDINAL]
    check(ordinary(events[426], True) and kept == ("TargetUnit", events[3634]["m_target"]) and hidden(kept),
          "Stored target changed")
    m, rows = old["mapping"], old["rows"]
    check(m[ORDINAL] is None and old["labels"][ORDINAL] == "target_omitted" and m[3634] == m[3635] and
          all(m[j] is not None for j in (396, 426, 3634, 3649, 3658)), "Missing prior translation")
    prior = rows[m[3635]]
    check(ordinary(prior, False) and prior["_userid"] == q and prior["m_sequence"] == 27 and
          prior["_gameloop"] == 795 and prior["m_data"] == {"TargetUnit": dict(kept[1], m_snapshotUnitLink=264)}
          and (rows[m[3649]]["m_sequence"], rows[m[3649]]["m_state"]) == (27, 0) and
          (rows[m[3658]]["m_sequence"], rows[m[3658]]["m_abil"]["m_abilLink"]) == (29, 393),
          "Different boundary records")
    check(not any(r["_userid"] == q and r["_eventid"] in (27, 103, 104, 105) and r["m_sequence"] == 28
                  for r in rows), "Number already used")
    return dict(prior, _gameloop=e["_gameloop"], m_sequence=e["m_sequence"])


def evidence(path):
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    check((len(raw), digest(raw)) == CONTROLS, "Different control study")
    table = json.loads(raw)
    old, new = table["historical"]["repeats"], table["current"]["repeats"]
    check(old["stored_unit"] == old["repeat_hidden"] == [81, 17] and
          new["repeat_hidden"] == [169, 53] and new["previous_is_264"] == [3, 3] and
          table["ten"]["repeats"]["previous_is_499"] == [1, 1], "Different repeat evidence")
    return table


def build(source, projection, observations):
    evidence(observations/"gate-order-controls-98858.json")
    pinned(source, 635140, SOURCE)
    old = baseline(source, projection, PROJECTIONS[101922])
    proto = load_protocol(41810)
    with closing(MPQArchive(source)) as arc:
        game = read_member(arc, "replay.game.events")
        tracker = read_member(arc, "replay.tracker.events")
    check(digest(game) == SOURCE_GAME_SHA256 and (len(tracker), digest(tracker)) == TRACKER, "Different inputs")
    events = list(proto.decode_replay_game_events(game))
    history = list(proto.decode_replay_tracker_events(tracker))
    indices, frames = gate(events, history, old["rows"], old["mapping"])
    indices.update((396, 426, 3635, 3649, ORDINAL, 3658))
    selected = events[396]["m_delta"]["m_addUnitTags"]
    tag, = selected
    hero, = [r for r in history if r["_eventid"] == 1 and
             (r["m_unitTagIndex"], r["m_unitTagRecycle"]) == divmod(tag, 262144)]
    check(hero["m_unitTypeName"] == b"HeroKaelthas" and hero["m_controlPlayerId"] == 4 and
          events[396]["m_controlGroupId"] == 10 and events[ORDINAL]["_userid"]["m_userId"] == 3 and
          old["rows"][old["mapping"][396]]["m_delta"]["m_addUnitTags"] ==
          [hero["m_unitTagIndex"]*4194304+hero["m_unitTagRecycle"]], "Selection changed")
    frames.update(i for i, t in enumerate(history) if t == hero or t["_eventid"] == 9 and t["m_playerId"] == 4)
    check([history[i]["m_userId"] for i in frames if history[i]["_eventid"] == 9] == [3], "Other sender")
    proof = dict(controls=CONTROLS[1], ordinal=ORDINAL, loop=798, number=28, seen_before_death=39, seen_on_death_tick=1,
                 original_game_frames=verify_frame_series(game, events, proto, indices),
                 original_tracker_frames=verify_frame_series(tracker, history, proto, frames, True),
                 kept_hidden_tag=True, type_translation=[499, 264])
    return extend(old, {ORDINAL: issue(events, old)}, {ORDINAL: "order"}, {}, BRANCH, proof)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "projection", "observations", "output"):
        cli.add_argument(name, type=Path)
    args = vars(cli.parse_args())
    out = args.pop("output")
    check(not out.exists(), "Use a fresh destination")
    raw, receipt = build(**args)
    with out.open("xb") as f:
        f.write(raw)
    print(json.dumps(dict(receipt, archive=record(raw)), indent=2, sort_keys=True))
