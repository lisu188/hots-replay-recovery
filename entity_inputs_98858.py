"""Translate physically witnessed late pings, clicks and new target roles for TEN."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

import role_controls_98858 as roles
from audit_fire_records_98858 import position_conflicts, unit_of
from entity_controls_98858 import BEETLE, CLONE, GLOBE, NOVA, owner_form, phase
from fire_records_98858 import NEW_HOLD, SHAPE_PIN, shape, source_descriptor
from game_pings_98858 import fill
from input_revive_windows_98858 import inside, windows
from literal_inputs_98785 import SOURCE, check, digest, pinned
from match_selections import at
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from offline_checkpoint_98858 import record
from opening_birth_wire import target_protocol
from ping_cue_controls_98785 import shape as ping_form
from repair_r8_command_sequences import encode_physical
from role_inputs_98858 import EVIDENCE, plane_ok, widen
from sparse_extension_98858 import baseline, extend
from terrain_floor_98858 import HISTORICAL_GRID, WELLS, grid

BASE = (7989018, "d53e1d033821cd507ecc581c6fbe310f880e32098709269c0129cf54495f6209")
ENTITIES = (64400, "32e202e0616b82b9935a14c64857d532573422daac03fcf5475bd89fccdf7088")
PINGS = (9815, "127f43c515f720f53e905a2fba9c433dd7235df0bfd4ba3142621b1458eaa99a")
KNIGHTS = (16126, "1c07e4330a7025d99e47e6ff1e288eab75e36dc8c74b3af54b58fb113f3fc1a3")
NOVA_PRIMARY = (1299, "beaf2ba5bed38494997e3086304aea3da74c03d53730c4711a77f8a33f4361de")
SOURCE_TYPES = {BEETLE: (737, "HeroAnubarak"), NOVA: (75, NOVA), CLONE: (89, NOVA)}
PING_TYPES = {"FootmanMinion", "RangedMinion", "MercLanerMeleeKnight", "VehicleDragon"}
BRANCH = "witnessed-entities-v1"


def evidence(folder, measurement):
    def read(name, pin):
        return json.loads(pinned(folder/name, *pin))
    report = json.loads(pinned(measurement, *ENTITIES))
    ping_cases = [case for case in read("ping-controls-98858.json", PINGS) if case["build"] == 98858]
    knights = read("laner-births-98858.json", KNIGHTS)["cases"][SOURCE]
    pilots = read("role-controls-98858.json", EVIDENCE)
    nova = read("nova-selection-98858.json", NOVA_PRIMARY)
    forms = read("fire-record-evidence-98858.json", SHAPE_PIN)["order_shapes"]
    check(report["build"] == 98858 and report["root"] == ROOT and report["scanned"] == 83 and
          len(ping_cases) == 9 and nova["source"] == SOURCE and nova["unit_links"] == [75, 112] and
          knights["predicted"] == dict(matched=38, missing=0, extra=0), "Evidence cohort")
    return dict(entities=report, knights=knights, pilots=pilots, forms=forms,
                ping_counts=Counter(key for case in ping_cases for key in case["shape_counts"]))


def current_links(control):
    """Use only owner-confirmed current target snapshots, never a donor tag."""
    found = defaultdict(set)
    for code, (hits, games) in control["roles"].items():
        fields = code.split("/")
        if len(fields) == 5 and fields[0] in SOURCE_TYPES and fields[1:3] == ["hero", "live"]:
            check(0 < games <= hits, "Invalid physical reference")
            found[fields[0]].add(int(fields[4]))
    check(found[NOVA] == {112} and all(len(v) == 1 for v in found.values()), "Missing or ambiguous target link")
    return {name: next(iter(values)) for name, values in found.items()}


def ping_rows(old, view, proof):
    selected, existing, summary = {}, defaultdict(set), Counter()
    for i, index in enumerate(old["mapping"]):
        if index is None:
            continue
        row, target = old["source"][i], old["rows"][index]
        if row["_eventid"] in (27, 105, 39):
            src = unit_of(row)
            dest = unit_of(target)
            if src or row["_eventid"] == 39:
                word = src["m_tag"] if src else row["m_unitTag"]
                new = dest["m_tag"] if dest else target["m_unitTag"]
                existing[word].add(new)
    check(view["tracker"] == proof["knights"]["tracker"] and
          roles.observations(SOURCE, view) == proof["pilots"]["cases"][SOURCE], "Other tracker")
    prev, confirmed, codec = 0, [], target_protocol()
    for i, row in enumerate(old["source"]):
        if row["_eventid"] != 36:
            continue
        t = row["_gameloop"]
        delta, prev = t-prev, t
        if old["mapping"][i] is not None:
            continue
        word = row["m_unit"]
        name, pair, state = phase(view, word, t, 18)
        if name not in PING_TYPES:
            continue
        tag = divmod(word, 1 << 18)
        check(state == "live" and proof["ping_counts"][ping_form(row)] >= 2, "Unobserved ping")
        if name == "VehicleDragon":
            _, role, owner, alive, _ = roles.classify(view, tag, t)
            check(alive and owner == pair and role in ("player", "neutral"), "Other Dragon role")
        else:
            check(pair[0] == pair[1] and pair[0] in (11, 12), "Changed lane owner")
            role = str(pair[0])
        converted = widen(word)
        if word in existing:
            check(existing[word] == {converted}, "Ping tag differs from accepted action")
            confirmed.append(i)
        else:
            check(name == "MercLanerMeleeKnight" and view["states"][tag][0] == (16096, name, 12, True) and
                  proof["entities"]["roles"].get(f"{name}/12.12/live/39"), "No matched capture")
        fill(row, converted, delta, codec)
        selected[i] = dict(row, m_unit=converted)
        summary[f"{name}/{role}/{ping_form(row)}"] += 1
    check(len(selected) == 8 and len(confirmed) == 7, "Unexpected ping set")
    return selected, summary, confirmed


def actor(row, pick, old, view, primary, spans):
    if pick is None or old["mapping"][pick] is None:
        return None
    t = row["_gameloop"]
    u = row["_userid"]["m_userId"]
    p = view["players"][u]
    d = old["source"][pick]["m_delta"]
    if len(d["m_addUnitTags"]) != 1:
        return None
    tag = divmod(d["m_addUnitTags"][0], 1 << 18)
    state = at(view["states"][tag], t)
    if (not state or state[0] >= t or not state[3] or state[2] != p or not state[1].startswith("Hero")
            or tag != primary.get(p) or inside(spans.get(tag, ()), t)):
        return None
    check(roles.owner_at(view, tag, t) == ((p, p), True) and
          old["rows"][old["mapping"][pick]]["m_delta"]["m_addUnitTags"] == [widen(d["m_addUnitTags"][0])],
          "Unmatched actor selection")
    return p


def fields(old, view, plane, history, control):
    links = current_links(control)
    primary, spans = history
    conflicts = position_conflicts(old["source"])
    clicks, targets, skipped = {}, {}, Counter()
    for i, row in enumerate(old["source"]):
        if old["mapping"][i] is not None:
            continue
        t, k = row["_gameloop"], row["_eventid"]
        target = unit_of(row)
        if k != 39 and target is None:
            continue
        word = target["m_tag"] if target else row["m_unitTag"]
        tag = divmod(word, 1 << 18)
        state = phase(view, word, t, 18) if word else None
        if not state or state[0] not in SOURCE_TYPES.keys() | {GLOBE} or state[2] != "live":
            continue
        name, owners, _ = state
        owner = owners[0]
        form = owner_form(owners, set(view["players"].values()))
        if name != GLOBE:
            hero = primary[owner]
            check(form == "hero" and view["states"][hero][0][1] == SOURCE_TYPES[name][1] and
                  (name != NOVA or hero == tag), "Unknown summon owner")
        if k == 39:
            if control["roles"].get(f"{name}/{form}/live/39"):
                clicks[i] = dict(row, m_unitTag=widen(word))
            else:
                skipped[f"{name}/unseen_click"] += 1
            continue
        if name not in links or (name == NOVA and inside(spans.get(tag, ()), t)):
            skipped[f"{name}/link_or_timer"] += 1
            continue
        if i in conflicts or not plane_ok(plane, target):
            skipped[f"{name}/coordinates"] += 1
            continue
        check((target["m_snapshotControlPlayerId"], target["m_snapshotUpkeepPlayerId"]) == owners and
              (target["m_snapshotUnitLink"], target["m_targetUnitFlags"], target["m_timer"]) ==
              (SOURCE_TYPES[name][0], 111, 0), "Unverified snapshot")
        targets[i] = name, dict(target, m_tag=widen(word), m_snapshotUnitLink=links[name])
    return clicks, targets, skipped


def add_orders(old, view, history, proof, targets, records, updates):
    src = old["source"]
    controls = proof["entities"]
    reasons, forms, used, merged, source_kinds = Counter(), Counter(), Counter(), {}, Counter()
    qualified = {(unit_of(r)["m_snapshotUnitLink"], shape(r)) for r in old["rows"]
                 if r["_eventid"] == 27 and unit_of(r) is not None}
    seen = set()
    for i, template, witness, target, pick, seq, followers, why in old["ledger"]["commands"]:
        event, before = src[i], src[template]
        sender = event["_userid"]["m_userId"]
        prev = (sender, seq) in seen
        seen.add((sender, seq))
        where = i if target is None else target
        if why is None:
            output = old["rows"][old["mapping"][i]]
        elif where in targets and why in ("original_order", "unit_target"):
            name, unit = targets[where]
            actor_id = actor(event, pick, old, view, *history)
            if actor_id is None or (actor_id <= 5) == (unit["m_snapshotControlPlayerId"] <= 5):
                reasons["no_selected_opponent"] += 1
                continue
            if seq is None or prev or witness is None or witness >= i:
                reasons["sequence_or_no_witness"] += 1
                continue
            check(old["labels"][witness] == "parent" and source_descriptor(before) ==
                  source_descriptor(src[witness]) and src[witness]["_userid"] == before["_userid"] ==
                  event["_userid"] and event["m_sequence"] == seq, "Different command descriptor")
            prior = old["rows"][old["mapping"][witness]]
            output = dict(prior, _gameloop=event["_gameloop"], _userid=event["_userid"],
                          m_sequence=seq, m_data={"TargetUnit": unit})
            form = shape(output)
            if not (proof["forms"].get(form, {}).get("recordings") and
                    controls["roles"].get(f"{name}/hero/live/27/{unit['m_snapshotUnitLink']}")):
                reasons["missing_current_witness"] += 1
                continue
            if not (controls["forms"].get(f"{name}/hero/{form}") or
                    (unit["m_snapshotUnitLink"], form) in qualified):
                reasons[f"unmatched_combination/{name}/{form}"] += 1
                continue
            if i == template:
                check(target is None and event["_eventid"] == 27 and why == "original_order", "Source form")
                updates[i] = "parent"
                source_kinds["full"] += 1
            else:
                check(target+1 == i and why == "unit_target" and src[target]["_eventid"] == 105 and
                      event["_eventid"] == 103 and src[target]["m_sequence"] == seq and
                      event["m_state"] == 1+bool(output["m_cmdFlags"] & NEW_HOLD), "Unpaired compressed order")
                updates[i], updates[where], merged[i] = "merged", "order", where
                source_kinds["short"] += 1
            forms[f"{name}/{form}"] += 1
            records[where] = output
            used[f"{name}/27"] += 1
        else:
            continue
        for j in followers:
            if old["mapping"][j] is not None or old["labels"][j] == "no_target_object":
                continue
            follow = src[j]
            check(follow["m_sequence"] is None and follow["_userid"] == event["_userid"] and
                  seq == output["m_sequence"] and bool(output["m_cmdFlags"] & NEW_HOLD), "Inactive follower")
            new = dict(follow, m_sequence=seq)
            if follow["_eventid"] == 105:
                if j not in targets:
                    if why is not None:
                        updates[j] = "unit_target"
                    continue
                name, unit = targets[j]
                if not controls["roles"].get(f"{name}/hero/live/105/{unit['m_snapshotUnitLink']}"):
                    if why is not None:
                        updates[j] = "unit_target"
                    reasons[f"{name}/no_update_witness"] += 1
                    continue
                new["m_target"] = unit
                used[f"{name}/105"] += 1
            else:
                check(follow["_eventid"] == 104 or
                      (follow["_eventid"] == 103 and follow["m_state"] == 0), "Unsupported follower")
            updates[j], records[j] = "follower", new
            source_kinds[f"follower_{follow['_eventid']}"] += 1
    return merged, dict(uses=used, orders=forms, additions=source_kinds, excluded=reasons)


def selected_frames(source, events, records, merged):
    selected = records.keys() | merged.keys()
    p = roles.load_protocol(41810)
    with closing(MPQArchive(source)) as arc:
        raw = read_member(arc, "replay.game.events")
    check(digest(raw) == roles.SOURCE_GAME_SHA256, "Changed source")
    prior = pos = checked = size = 0
    for i, row in enumerate(p.decode_replay_game_events(raw)):
        n, b = divmod(row["_bits"], 8)
        check(n and not b, "Source framing")
        if i in selected:
            check(events[i] == roles.strip(row) and encode_physical(p, row, prior) == raw[pos:pos+n],
                  "Recorded input bytes")
            checked, size = checked+1, size+n
        prior, pos = row["_gameloop"], pos+n
    check(pos == len(raw) and checked == len(selected), "Source stream incomplete")
    return size


def additions(old, view, proof, plane, history):
    pings, shapes, confirmed = ping_rows(old, view, proof)
    clicks, targets, skipped = fields(old, view, plane, history, proof["entities"])
    rows = {**pings, **clicks}
    updates = {j: "parent" for j in rows}
    pairs, info = add_orders(old, view, history, proof, targets, rows, updates)
    by_name = Counter(at(view["states"][divmod(old["source"][i]["m_unitTag"], 1 << 18)],
                         old["source"][i]["_gameloop"])[1] for i in clicks)
    check(len(pings)+len(clicks)+len(pairs)*2+info["additions"]["full"]+
          sum(n for k, n in info["additions"].items() if k.startswith("follower_")) == len(rows)+len(pairs),
          "Inputs counted twice")
    return rows, updates, pairs, dict(info, pings=shapes, tag_cross_checks=confirmed, clicks=by_name,
            reference=ENTITIES[1], rejected_fields=skipped, links=current_links(proof["entities"]),
            historical_slot_and_generation=True, target_effects_proved=False)


def build(source, old, wells, intervals, observations, measurement):
    earlier = baseline(source, old, BASE)
    view = roles.collect(source, SOURCE)
    plane = grid(wells, 2240899, WELLS, HISTORICAL_GRID)
    history = windows(source, intervals)[3:]
    rows, updates, pairs, info = additions(earlier, view, evidence(observations, measurement), plane, history)
    info["original_bytes"] = selected_frames(source, earlier["source"], rows, pairs)
    return extend(earlier, rows, updates, pairs, BRANCH, info)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source", "old", "wells", "intervals", "observations", "measurement", "output"):
        cli.add_argument(key, type=Path)
    args = vars(cli.parse_args())
    dest = args.pop("output")
    check(not dest.exists(), "Use a fresh private destination")
    raw, receipt = build(**args)
    with dest.open("xb") as stream:
        stream.write(raw)
    print(json.dumps(dict(receipt, archive=record(raw)), sort_keys=True, indent=2))
