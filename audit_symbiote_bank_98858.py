"""Cross-check TEN's expanded 98858 Symbiote bank from the recorded masks and raw orders."""
from argparse import ArgumentParser
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path

import role_controls_98858 as roles
from audit_fire_records_98858 import position_conflicts, unit_of
from audit_role_inputs_98858 import move_word, on_floor
from audit_sparse_extension_98858 import read_checked
from fire_records_98858 import SHAPE_PIN, shape
from literal_inputs_98785 import SOURCE, check, pinned
from match_selections import at
from offline_checkpoint_98858 import record
from role_inputs_98858 import EVIDENCE
from sparse_extension_98858 import baseline
from symbiote_bank_98858 import ACTOR, ATTACH, BASE, PARTIAL, birth_cells, witnessed_stab
from terrain_floor_98858 import HISTORICAL_GRID, WELLS, grid

ROLES = {807: (614, "HeroGreymane", 6), 827: (632, "HeroKaelthas", 7), 84: (850, "HeroTyrande", 8)}
FLAGS = {1048840: 524552, 1114376: 557320, 256: 256}
ABILITIES = {166: 199, 172: 202, 173: 154}
ATTACHMENTS = {8912, 40457, 77522, 78043}
MIXED = [[41394, 41470, 41478], [50550, 53890], [72290, 73139], [84187, 84571, 84578], [94864, 96329]]


def reduce_bank(bank, delta):
    mask = delta["m_removeMask"]
    if mask == {"None": None}:
        survivors = set(bank)
    else:
        width, value = mask["Mask"]
        check(value.bit_length() == width and width <= len(bank), "Non-canonical mask")
        survivors = {word for bit, word in enumerate(sorted(bank)) if value >> bit & 1 == 0}
    more = delta["m_addUnitTags"]
    check(not survivors.intersection(more) and len(set(more)) == len(more), "Duplicate")
    return survivors.union(more)


def recover_picks(old, extra, view):
    source, mapping = old["source"], old["mapping"]
    primary, = source[397]["m_delta"]["m_addUnitTags"]
    original, projected, pairs, selected, missed = set(), set(), [], {}, []
    active = None
    h = view["states"]
    gap_starts = {g[0]: g for g in MIXED}
    skip = {i for group in MIXED for i in group}
    for i, row in enumerate(source):
        if row["_userid"]["m_userId"] != ACTOR:
            continue
        check(row["_eventid"] not in (25, 29, 101, 102), "Bank interrupted")
        if row["_eventid"] != 28:
            continue
        d = row["m_delta"]
        if i in gap_starts:
            check(original == {primary} and active is None and d["m_subgroupIndex"] == 1 and
                  [h[divmod(x, 262144)][0][1] for x in d["m_addUnitTags"]] == [roles.MON, roles.SYM],
                  "Ambiguous start")
        original = reduce_bank(original, d)
        check(primary in original, "Missing Abathur")
        if i in skip:
            check(i not in extra and mapping[i] is None, "Claimed mixed selection")
            missed.append(i)
            if i not in {group[-1] for group in MIXED}:
                continue
            check(original == {primary} and d["m_subgroupIndex"] == 0, "No return to primary")
        else:
            converted = extra[i] if mapping[i] is None else old["rows"][mapping[i]]
            expected = deepcopy(row)
            target = expected["m_delta"]
            target["m_addUnitTags"] = list(map(move_word, d["m_addUnitTags"]))
            for entry in target["m_addSubgroups"]:
                entry["m_unitLink"] = {60: 493, 302: 438}[entry["m_unitLink"]]
            check(converted == expected and row["m_controlGroupId"] == 10 and d["m_subgroupIndex"] == 0,
                  "Selection changed")
            projected = reduce_bank(projected, converted["m_delta"])
            if i != 397:
                if d["m_addUnitTags"]:
                    check(active is None and len(original) == 2, "Open on a nonempty pair")
                    active = i
                else:
                    check(active is not None and len(original) == 1, "Unpaired removal")
                    begin = source[active]
                    child, = begin["m_delta"]["m_addUnitTags"]
                    key = divmod(child, 262144)
                    history = h[key]
                    lag = row["_gameloop"]-history[-1][0]
                    start = begin["_gameloop"]-history[0][0]
                    width, value = d["m_removeMask"]["Mask"]
                    check(start in (1, 2) and lag in (1, 2) and value in (1, 2) and
                          history[0][1:] == (roles.SYM, 9, True) and history[-1][1:] == (roles.SYM, 9, False),
                          "Unqualified lifetime")
                    pairs.append([active, i, start, width, lag,
                                  roles.next_generation(view["gen"], key, row["_gameloop"])])
                    active = None
        check(projected == set(map(move_word, original)), "Different effective bank")
        selected[i] = divmod(next(iter(original-{primary}), primary), 262144)
    check(active is None and len(pairs) == 64 and missed == sorted(skip) and projected == {move_word(primary)},
          "Bank count or terminal state")
    return pairs, selected


def restore_target(target, t, i, view, plane, conflicts, offsets, pairs, source):
    link, role, owner = ROLES[target["m_snapshotUnitLink"]]
    active = at(view["states"][divmod(target["m_tag"], 262144)], t)
    check(i not in conflicts and active[1:] == (role, owner, True) and
          (target["m_snapshotControlPlayerId"], target["m_snapshotUpkeepPlayerId"]) == (owner, owner) and
          on_floor(plane, target["m_snapshotPoint"]), "Wrong ally or ground")
    if i in ATTACHMENTS:
        begin = next(p[0] for p in pairs if p[0] > i)
        child, = source[begin]["m_delta"]["m_addUnitTags"]
        tag = divmod(child, 262144)
        x, y = view["birth_cells"][tag]
        pt = target["m_snapshotPoint"]
        check(view["states"][tag][0][0] == t+1 and f"{x-(pt['x'] >> 12)},{y-(pt['y'] >> 12)}" in offsets,
              "Attachment not supported by birth")
    else:
        first = unit_of(source[77522])
        check(i == 77536 and target["m_tag"] == first["m_tag"] and t-source[77522]["_gameloop"] == 2 and
              target["m_snapshotPoint"] != first["m_snapshotPoint"], "Repeated target lost")
    return dict(target, m_tag=move_word(target["m_tag"]), m_snapshotUnitLink=link)


def check_added(old, extra, proof, view, plane, offsets, shapes, boundary):
    src = old["source"]
    pairs, selected = recover_picks(old, extra, view)
    occupied = {i for segment in MIXED for i in range(segment[0], segment[-1]+1)}
    check(occupied.isdisjoint(extra) and all(src[i]["_userid"]["m_userId"] == 8 for i in extra),
          "Unsupported gap or user")
    seen = {i for i in selected if old["mapping"][i] is None and i not in occupied}
    conflicts = position_conflicts(src)
    counts, dead = Counter(), []
    affected = []
    for i, template, witness, target, pick, seq, followers, why in old["ledger"]["commands"]:
        entry = i if target is None else target
        if entry not in extra:
            continue
        direct = template == i
        check((direct and i in ATTACHMENTS and target is None and not followers) or
              (not direct and i == target+1 and why == "selection" and
               src[target]["m_sequence"] == seq and src[target]["_gameloop"] == src[i]["_gameloop"]),
              "Unexpected order or target")
        check(witness < i and old["labels"][witness] == "parent" and pick in selected, "No prior actor")
        old_form = src[template]
        t = src[i]["_gameloop"]
        choice = at(view["states"][selected[pick]], t)
        expected = deepcopy(old_form)
        flags = FLAGS[old_form["m_cmdFlags"]]
        expected["m_cmdFlags"] = flags
        expected["_gameloop"] = t
        expected["m_sequence"] = seq
        expected["m_vector"] = None
        link = None
        if expected["m_abil"] is not None:
            link = expected["m_abil"]["m_abilLink"]
            expected["m_abil"]["m_abilLink"] = ABILITIES[link]
        check(choice[1:3] == (roles.SYM if link == 172 else roles.ABA, 9), "Actor mismatch")
        if not choice[-1]:
            check(choice[0] == t and i == 81395 and link == 172, "Stale actor")
            dead.append(i)
        if link == 166:
            unit = unit_of(src[entry])
            fixed = restore_target(unit, t, entry, view, plane, conflicts, offsets, pairs, src)
            expected["m_data"] = {"TargetUnit": fixed}
        else:
            check(src[entry]["_eventid"] == 104, "Not a point")
            expected["m_data"] = {"TargetPoint": src[entry]["m_target"]}
        check(expected == extra[entry] and shapes[shape(expected)]["recordings"] > 0, "Different full order")
        witness_row = old["rows"][old["mapping"][witness]]
        for k in ("m_abil", "m_vector", "m_cmdFlags", "m_unitGroup", "m_otherUnit", "_userid"):
            check(witness_row[k] == expected[k], "No matching type in preceding orders")
        counts[shape(expected)] += 1
        seen.add(entry)
        if not direct:
            affected.append([i, entry])
            check(src[i]["m_state"] == 1+((flags >> 19) & 1), "Wrong state")
        for j in followers:
            check(flags & 524288 and src[j]["m_sequence"] is None and
                  (src[j]["_eventid"] == 104 or src[j].get("m_state") == 0) and
                  extra[j] == dict(src[j], m_sequence=seq), "Bad follower")
            seen.add(j)
    check(seen == set(extra) and len(affected) == 288 and dead == [81395] and
          sum(counts.values()) == 292 and len(extra) == 798, "Unaccounted change")
    conditional = [p[0] for p in pairs if p[3:] == [2, 2, "reused"]]
    check(proof == dict(mixed_intervals=MIXED, closed_pairs=pairs, current_pairs=75, mixed_inputs_added=0,
          conditional_masks=conditional, forms=counts, death_loop_issues=dead, control=boundary,
          original_attachments=sorted(ATTACHMENTS), subsequent_attempt=77537, target_effects_proved=False,
          historical_slot_and_generation=True), "Incorrect historical evidence")
    return affected


def verify(old, payload, view, plane, offsets, shapes, boundary):
    case = read_checked(payload, old, PARTIAL)
    report = case["report"]
    proof = report["evidence"]
    extra = case["extra"]
    args = (proof, view, plane, offsets, shapes, boundary)
    pairs = check_added(old, extra, *args)
    check(case["pairs"] == pairs and report["frames"] == 80034 and report["represented"] == 94479 and
          report["unresolved"] == 9520 and report["no_target_object"] == 258, "Change totals")
    removed = {i for i, _, _ in case["changes"] if case["mapping"][i] is None}
    missing_targets = {q[0] for q in old["ledger"]["commands"] if q[7] == "selection" and q[3] is None and
                       old["source"][q[0]]["_userid"]["m_userId"] == 8 and
                       not any(g[0] <= q[0] <= g[-1] for g in MIXED)}
    check(removed == missing_targets | {87862, 87863} and len(missing_targets) == 49 and
          all(case["labels"][i] == ("target_omitted" if i in missing_targets else "unit_target") for i in removed),
          "Unexpected omission change")
    bad = []
    begin, close = proof["closed_pairs"][30][:2]
    follower = next(i for i in extra if extra[i]["_eventid"] == 104)
    for i, fields in [
            (begin, ("m_delta", "m_addUnitTags", 0)),
            (begin, ("m_delta", "m_addSubgroups", 0, "m_unitLink")),
            (close, ("m_delta", "m_subgroupIndex")),
            (8912, ("m_data", "TargetUnit", "m_tag")),
            (40457, ("m_data", "TargetUnit", "m_snapshotUnitLink")),
            (77522, ("m_data", "TargetUnit", "m_snapshotControlPlayerId")),
            (77536, ("m_data", "TargetUnit", "m_snapshotPoint", "x")),
            (78043, ("m_data", "TargetUnit", "m_snapshotPoint", "z")),
            (81394, ("m_abil", "m_abilLink")),
            (81394, ("_gameloop",)),
            (81394, ("m_sequence",)),
            (follower, ("m_sequence",)),
            (follower, ("m_target", "y"))]:
        sample = dict(extra)
        sample[i] = deepcopy(extra[i])
        value = sample[i]
        for field in fields[:-1]:
            value = value[field]
        value[fields[-1]] ^= 1
        try:
            check_added(old, sample, *args)
        except ValueError:
            bad.append([i, ".".join(map(str, fields))])
        else:
            raise ValueError(f"Undetected change at {i} {fields}")
    return dict(archive=record(payload), rejections=bad, current_stab=boundary, original_pairs=64,
                rows=case["native_frames"], restored_frames=len(old["rows"]), restored_bytes=case["restored_bytes"],
                source_inputs=len(old["source"]), represented=report["represented"], new_frames=len(extra),
                paired_fires=len(pairs), unresolved=report["unresolved"], original_values=308,
                target_sync_values=0, target_allocation_verified=False, native_playback_verified=False)


def audit(source, old, wells, control, evidence, result):
    previous = baseline(source, old, BASE)
    data = json.loads(pinned(evidence/"role-controls-98858.json", *EVIDENCE))
    shapes = json.loads(pinned(evidence/"fire-record-evidence-98858.json", *SHAPE_PIN))["order_shapes"]
    offsets = json.loads(pinned(evidence/"abathur-attach-98858.json", *ATTACH))["control"]["signed_cell_offsets"]
    boundary = witnessed_stab(control, data["cases"][roles.ALTERAC])
    view = roles.collect(source, SOURCE)
    view["birth_cells"] = birth_cells(source)
    plane = grid(wells, 2240899, WELLS, HISTORICAL_GRID)
    return verify(previous, result.read_bytes(), view, plane, offsets, shapes, boundary)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source", "old", "wells", "control", "evidence", "result"):
        cli.add_argument(key, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
