"""Extend TEN's private input projection after five bounded gaps in the Abathur selection bank."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
import json
from pathlib import Path

import role_controls_98858 as roles
from audit_fire_records_98858 import position_conflicts, unit_of
from fire_records_98858 import NEW_HOLD, SHAPE_PIN, shape, source_descriptor
from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned
from match_selections import at, remove_items
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode
from offline_checkpoint_98858 import record
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from repair_r8_command_sequences import encode_physical
from role_controls_98858 import ABA, ALTERAC, MON, SYM, next_generation, owner_at
from role_inputs_98858 import EVIDENCE, plane_ok, translate_pick, widen
from sparse_extension_98858 import baseline, extend
from terrain_floor_98858 import HISTORICAL_GRID, WELLS, grid

BASE = (6660258, "f57080658958bf0ae7bb79c7495a8ff2c49ae9912fbd7994f614f51c21e7afca")
ATTACH = (2008, "dfc56dd74cab55c67baed69cc18256d5369e093b70557c16440b1e0980ec744b")
FLOOR_ORDERS = (8912, 40457, 77522, 78043)
ACTOR, OWNER = 8, 9
PARTIAL = "abathur-closed-selections-v1"


def witnessed_stab(control, reference):
    """Match one independently recorded Stab on the selected Symbiote's death loop."""
    pinned(control, 1319576, ALTERAC)
    view = roles.collect(control, ALTERAC)
    check(reference == roles.observations(ALTERAC, view), "Wrong current reference")
    proto = target_protocol()
    with closing(MPQArchive(control)) as arc:
        game = read_member(arc, "replay.game.events")
    bank = []
    prev = pos = 0
    opened = None
    proof = None
    for i, row in enumerate(proto.decode_replay_game_events(game)):
        t, kind = row["_gameloop"], row["_eventid"]
        n, b = divmod(row["_bits"], 8)
        check(n and not b and t < roles.HIVE, "Reference boundary")
        if row["_userid"]["m_userId"] == 7:
            if kind == 28:
                d = row["m_delta"]
                bank = sorted(remove_items(bank, d["m_removeMask"])+d["m_addUnitTags"])
                if proof:
                    check(i == 32503 and t == 3552 and len(bank) == 1 and
                          view["states"][divmod(bank[0], 1 << 22)][0][1] == ABA, "Reference release")
                    return dict(proof, release=i)
                opened = i
            if i == 32482:
                selected = [view["states"][divmod(x, 1 << 22)] for x in bank]
                check(opened == 32144 and t == 3550 and len(selected) == 2 and
                      {s[0][1] for s in selected} == {ABA, SYM} and
                      any(s[-1] == (t, SYM, 8, False) for s in selected) and
                      view["players"][7] == 8 and kind == 27 and shape(row) == "0x100/202/0/TargetPoint",
                      "Unmatched Stab at removal")
                frame = game[pos:pos+n]
                check(native_encode([native_row(strip(row), prev, proto)]) == frame ==
                      encode_physical(proto, row, prev), "Stab bytes")
                proof = dict(recording=ALTERAC, selection=opened, order=i, loop=t, frame=digest(frame))
        prev, pos = t, pos+n
    raise ValueError("Current Stab control missing")


def projected(old, i):
    return old["rows"][old["mapping"][i]]


def prove_bank(old, view, control):
    h = view["states"]
    hero, = [k for k, seq in h.items() if seq[0][1] == ABA]
    primary = (hero[0] << 18) | hero[1]
    check(h[hero][0][2] == view["players"][ACTOR] == OWNER and
          not any(u == ACTOR for _, _, u, _ in view["interrupt"]), "Interrupted Abathur bank")
    bank, translated = [], []
    gaps, added, active, pairs = [], {}, {}, []
    group = []
    for i, row, _, _ in view["selections"]:
        if row["_userid"]["m_userId"] != ACTOR:
            continue
        d = row["m_delta"]
        loop = row["_gameloop"]
        check(old["source"][i] == row and row["m_controlGroupId"] == 10, "Other bank")
        before = bank
        words = d["m_addUnitTags"]
        bank = sorted(remove_items(bank, d["m_removeMask"])+words)
        check(len(set(bank)) == len(bank) and primary in bank, "Lost or duplicated primary")
        if not before:
            check(i == 397 and bank == [primary] and old["labels"][i] == "parent", "Initial selection")
            translated = projected(old, i)["m_delta"]["m_addUnitTags"]
            check(translated == [widen(primary)], "Initial translated primary")
            active[i] = hero
            continue
        group.append(i)
        if bank != [primary]:
            continue
        check(d["m_subgroupIndex"] == 0 and not words and not d["m_addSubgroups"] and
              translated == [widen(primary)], "Unsupported return")
        begin = old["source"][group[0]]
        first = begin["m_delta"]
        tags = first["m_addUnitTags"]
        keys = [divmod(x, 1 << 18) for x in tags]
        if len(tags) == 2:
            check(len(group) in (2, 3) and [h[tag][0][1] for tag in keys] == [MON, SYM] and
                  [s["m_unitLink"] for s in first["m_addSubgroups"]] == [36, 302] and
                  first["m_subgroupIndex"] == 1 and all(old["mapping"][j] is None for j in group),
                  "Unknown mixed selection")
            gaps.append(group)
        else:
            check(len(group) == 2 and first["m_subgroupIndex"] == 0 and
                  first["m_removeMask"] == roles.NO_REMOVAL and first["m_addSubgroups"] == [
                      dict(m_unitLink=302, m_subgroupPriority=9, m_intraSubgroupPriority=1, m_count=1)],
                  "Unexpected single Symbiote")
            key, = keys
            start, name, who, live = h[key][0]
            end, name2, who2, dead = h[key][-1]
            t = begin["_gameloop"]
            width, bits = d["m_removeMask"]["Mask"]
            usage = next_generation(view["gen"], key, loop)
            check((name, who, live, name2, who2, dead) == (SYM, OWNER, True, SYM, OWNER, False) and
                  owner_at(view, key, t) == ((OWNER, OWNER), True) and t < end and
                  str(t-start) in control["symbiote_add_delays"] and width == bits in (1, 2) and
                  f"{width}/{loop-end}/current" in control["symbiote_removals"] and
                  any(k.endswith(f"/{loop-end}/{usage}") for k in control["symbiote_removals"]),
                  "Unsupported lifetime, mask or ownership")
            # Remove by saved index even when a new generation occupies the slot.
            for j in group:
                pick = translate_pick(old["source"][j])
                if old["mapping"][j] is None:
                    added[j] = pick
                else:
                    check(projected(old, j) == pick, "Changed earlier pick")
                delta = pick["m_delta"]
                translated = sorted(remove_items(translated, delta["m_removeMask"])+delta["m_addUnitTags"])
                check(translated == sorted(map(widen, before if j != i else bank)), "Reordered translated bank")
            pairs.append([*group, t-start, width, loop-end, usage])
            active[group[0]] = key
        active[i] = hero
        group = []
    check(not group and len(pairs) == 64 and len(added) == 68 and len(gaps) == 5,
          "Unexpected number of returns")
    return added, active, gaps, pairs


def attachment(old, view, plane, conflicts, offsets, i):
    row = old["source"][i]
    target = unit_of(row)
    t = row["_gameloop"]
    key = divmod(target["m_tag"], 1 << 18)
    _, name, owner, live = at(view["states"][key], t)
    check(i not in conflicts and plane_ok(plane, target) and live and owner in (6, 7, 8) and
          name in ("HeroGreymane", "HeroKaelthas", "HeroTyrande") and
          owner_at(view, key, t) == ((owner, owner), True) and
          (target["m_snapshotControlPlayerId"], target["m_snapshotUpkeepPlayerId"]) == (owner, owner) and
          (target["m_targetUnitFlags"], target["m_timer"]) == (111, 0), "Unverified allied snapshot")
    initial, = [j for j, sel, _, _ in view["selections"] if j < 500 and
                sel["m_delta"]["m_addUnitTags"] == [target["m_tag"]] and
                view["players"][sel["_userid"]["m_userId"]] == owner]
    before = old["source"][initial]["m_delta"]
    after = projected(old, initial)["m_delta"]
    check(before["m_addSubgroups"][0]["m_unitLink"] == target["m_snapshotUnitLink"] and
          after["m_addUnitTags"] == [widen(target["m_tag"])], "Hero selection mismatch")
    if i == 77536:
        first = old["source"][77522]
        a = unit_of(first)
        check(t == first["_gameloop"]+2 and target["m_tag"] == a["m_tag"] and
              target["m_snapshotPoint"] != a["m_snapshotPoint"] and
              row["m_sequence"] == first["m_sequence"]+1, "Changed second attempt")
    else:
        child, = [tag for tag, seq in view["states"].items() if seq[0] == (t+1, SYM, OWNER, True)]
        _, selection = next((j, sel) for j, sel, _, _ in view["selections"]
                            if j > i and sel["_userid"]["m_userId"] == ACTOR)
        check(selection["_gameloop"]-t in (2, 3) and
              selection["m_delta"]["m_addUnitTags"] == [child[0] << 18 | child[1]], "Unmatched child")
        point = target["m_snapshotPoint"]
        x, y = view["birth_cells"][child]
        check(f"{x-point['x']//4096},{y-point['y']//4096}" in offsets, "Unseen attachment offset")
    return dict(target, m_tag=widen(target["m_tag"]), m_snapshotUnitLink=after["m_addSubgroups"][0]["m_unitLink"])


def birth_cells(path):
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc, "replay.tracker.events")
    tr = roles.load_protocol(41810).decode_replay_tracker_events(raw)
    return {(r["m_unitTagIndex"], r["m_unitTagRecycle"]): (r["m_x"], r["m_y"]) for r in tr
            if r["_eventid"] == 1 and r["m_unitTypeName"] == b"AbathurSymbiote"}


def additions(old, view, control, plane, offsets, shapes, boundary):
    records, active, gaps, pairs = prove_bank(old, view, control)
    updates = {j: "parent" for j in records}
    merged = {}
    counts = Counter()
    source = old["source"]
    blocked = {i for segment in gaps for i in range(segment[0], segment[-1]+1)}
    conflicts = position_conflicts(source)
    chosen = []
    for i, template, witness, target, pick, seq, followers, why in old["ledger"]["commands"]:
        event = source[i]
        direct = i in FLOOR_ORDERS
        if not direct and not (event["_userid"]["m_userId"] == ACTOR and why == "selection" and i not in blocked):
            continue
        check(pick in active and pick < i and old["mapping"][i] is None and
              all(n not in blocked for n in [i, *followers]), "Inside unsupported interval")
        if direct:
            check(template == i and target is None and not followers and event["_eventid"] == 27 and
                  event["_userid"]["m_userId"] == ACTOR and why == "original_order", "Unsupported full order")
            where = i
        elif target is None:
            check("None" not in source[template]["m_data"], "Unexpected targetless order")
            updates[i] = "target_omitted"
            continue
        elif source[target]["_eventid"] == 105 and target != 77536:
            updates[i] = updates[target] = "unit_target"
            continue
        else:
            where = target
            check(where+1 == i and where not in blocked and source[where]["_eventid"] in (104, 105) and
                  source[where]["m_sequence"] == seq and event["_eventid"] == 103, "Unpaired issue")
        descriptor = source[template]
        check(witness < i and source[witness]["_userid"] == descriptor["_userid"] == event["_userid"] and
              old["labels"][witness] == "parent" and source_descriptor(source[witness]) ==
              source_descriptor(descriptor) and seq == event["m_sequence"] and seq is not None, "No prior form")
        row = projected(old, witness)
        link = (descriptor["m_abil"] or {}).get("m_abilLink")
        check(link in (None, 166, 172, 173), "Unsupported action")
        t = event["_gameloop"]
        unit = active[pick]
        last, name, player, live = at(view["states"][unit], t)
        check(player == OWNER and name == (SYM if link == 172 else ABA), "Actor disagrees")
        if not live:
            check(link == 172 and last == t and i == 81395 and boundary["order"] == 32482,
                  "Non-current request outside death-loop control")
            chosen.append(i)
        else:
            check(owner_at(view, unit, t) == ((OWNER, OWNER), True), "Wrong active owner")
        if link == 166:
            check(direct or (template, where) == (77522, 77536), "Unqualified repeated attachment")
            operand = attachment(old, view, plane, conflicts, offsets, where)
            data = {"TargetUnit": operand}
        else:
            check(not direct and source[where]["_eventid"] == 104, "Missing point")
            data = {"TargetPoint": source[where]["m_target"]}
        candidate = dict(row, _gameloop=t, _userid=event["_userid"], m_sequence=seq, m_data=data)
        form = shape(candidate)
        check(shapes[form]["recordings"] > 0 and not (row["m_vector"] or row["m_otherUnit"] or row["m_unitGroup"]),
              "No current form")
        counts[form] += 1
        records[where] = candidate
        if direct:
            updates[i] = "parent"
        else:
            check(event["m_state"] == 1+bool(row["m_cmdFlags"] & NEW_HOLD), "Changed hold state")
            updates[i], updates[where], merged[i] = "merged", "order", where
        for j in followers:
            follower = source[j]
            check(row["m_cmdFlags"] & NEW_HOLD and follower["_userid"] == event["_userid"] and
                  follower["m_sequence"] is None and (follower["_eventid"] == 104 or
                  (follower["_eventid"] == 103 and follower["m_state"] == 0)), "Unsupported follower")
            records[j] = dict(follower, m_sequence=seq)
            updates[j] = "follower"
    check(len(records) == 798 and len(merged) == 288 and chosen == [81395] and
          {i for i in records if i in blocked} == set(), "Coverage changed")
    return records, updates, merged, dict(mixed_intervals=gaps, closed_pairs=pairs, current_pairs=75,
            mixed_inputs_added=0, conditional_masks=[a for a, b, _, width, lag, state in pairs if
            f"{width}/{lag}/{state}" not in control["symbiote_removals"]], forms=counts, death_loop_issues=chosen,
            control=boundary, original_attachments=list(FLOOR_ORDERS), subsequent_attempt=77537,
            target_effects_proved=False, historical_slot_and_generation=True)


def build(source, old, wells, control, evidence):
    previous = baseline(source, old, BASE)
    data = json.loads(pinned(evidence/"role-controls-98858.json", *EVIDENCE))["cases"]
    shapes = json.loads(pinned(evidence/"fire-record-evidence-98858.json", *SHAPE_PIN))["order_shapes"]
    offsets = json.loads(pinned(evidence/"abathur-attach-98858.json", *ATTACH))["control"]["signed_cell_offsets"]
    boundary = witnessed_stab(control, data[ALTERAC])
    view = roles.collect(source, SOURCE)
    check(roles.observations(SOURCE, view) == data[SOURCE], "Source selection evidence")
    view["birth_cells"] = birth_cells(source)
    plane = grid(wells, 2240899, WELLS, HISTORICAL_GRID)
    rows, updates, paired, proof = additions(previous, view, data[ALTERAC], plane, offsets, shapes, boundary)
    return extend(previous, rows, updates, paired, PARTIAL, proof)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source", "old", "wells", "control", "evidence", "output"):
        cli.add_argument(key, type=Path)
    args = vars(cli.parse_args())
    dest = args.pop("output")
    check(not dest.exists(), "Use a fresh private destination")
    raw, receipt = build(**args)
    with dest.open("xb") as stream:
        stream.write(raw)
    print(json.dumps(dict(receipt, archive=record(raw)), sort_keys=True, indent=2))
