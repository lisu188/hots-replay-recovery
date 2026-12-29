"""Audit new TEN entity references by reversing physical fields and checking their source identities."""
from argparse import ArgumentParser
from bisect import bisect_right
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path

import role_controls_98858 as roles
from audit_fire_records_98858 import position_conflicts, unit_of
from audit_role_inputs_98858 import move_word, on_floor
from audit_sparse_extension_98858 import read_checked
from entity_inputs_98858 import BASE, BRANCH, ENTITIES, evidence, selected_frames
from fire_records_98858 import shape
from input_revive_windows_98858 import inside, windows
from literal_inputs_98785 import SOURCE, check
from match_selections import at
from offline_checkpoint_98858 import record
from ping_cue_controls_98785 import shape as ping_form
from sparse_extension_98858 import baseline
from terrain_floor_98858 import HISTORICAL_GRID, WELLS, grid

TARGET_LINKS = {"HeroNova": (75, 112, "HeroNova"), "NovaHoloClone": (89, 743, "HeroNova"),
                "AnubarakBeetleSpitBeetle": (737, 500, "HeroAnubarak")}
TAG_ONLY = {"RegenGlobe", "NovaHoloClone", "AnubarakBeetleSpitBeetle"}
PING = {41025: "FootmanMinion", 48400: "RangedMinion", 91838: "MercLanerMeleeKnight",
        **dict.fromkeys((48125, 80384, 94622, 94731, 94950), "VehicleDragon")}


def identify(view, word, loop):
    index, generation = word >> 18, word & 0x3ffff
    owner = view["owners"]
    n = bisect_right(owner.times[index], loop)
    check(n > 0, "Missing owner")
    entry = owner.states[index][n-1]
    t, name, p, alive = at(view["states"][index, generation], loop)
    previous = [(a, g) for a, g in view["gen"][index] if a <= loop]
    check(t < loop and alive and entry.alive and p == entry.pair[0] and
          previous[-1][1] == generation == entry.recycle, "Wrong lifetime, role or generation")
    return name, entry.pair


def check_pings(old, extra, proof, view):
    source, mapping = old["source"], old["mapping"]
    tags = {}
    for i, index in enumerate(mapping):
        if index is None:
            continue
        r = source[i]
        if r["_eventid"] == 39:
            tags[r["m_unitTag"]] = old["rows"][index]["m_unitTag"]
        elif unit_of(r):
            tags[unit_of(r)["m_tag"]] = unit_of(old["rows"][index])["m_tag"]
    confirmed, counts = [], Counter()
    check({i for i in extra if source[i]["_eventid"] == 36} == PING.keys(), "Ping set")
    for i in sorted(PING):
        old_row = source[i]
        word = old_row["m_unit"]
        name, owners = identify(view, word, old_row["_gameloop"])
        changed = move_word(word)
        check(name == PING[i] and owners[0] == owners[1] and proof["ping_counts"][ping_form(old_row)] >= 2,
              "Reference mismatch")
        if i == 91838:
            check(owners == (12, 12) and proof["knights"]["tracker"] == view["tracker"] and
                  view["states"][214, 132][0] == (16096, name, 12, True) and word == (214 << 18) + 132,
                  "Wrong knight generation")
        else:
            check(tags[word] == changed, "Other projection of the same unit")
            confirmed.append(i)
        check(extra[i] == dict(old_row, m_unit=changed), "Changed ping")
        role = ("neutral" if owners[0] == 0 else "player") if name == "VehicleDragon" else str(owners[0])
        counts[f"{name}/{role}/{ping_form(old_row)}"] += 1
    return confirmed, counts


def check_unit(old, i, out, view, plane, conflicts, history, proof):
    row = old["source"][i]
    t = row["_gameloop"]
    original = unit_of(row)
    word = original["m_tag"]
    name, owners = identify(view, word, t)
    target = unit_of(out)
    origin, link, hero = TARGET_LINKS[name]
    player = owners[0]
    primary, spans = history
    base = primary[player]
    check(i not in conflicts and original["m_snapshotUnitLink"] == origin and
          on_floor(plane, original["m_snapshotPoint"]) and
          owners == (original["m_snapshotControlPlayerId"], original["m_snapshotUpkeepPlayerId"]) and
          owners == (player, player) and view["states"][base][0][1] == hero and
          (original["m_targetUnitFlags"], original["m_timer"]) == (111, 0), "Unit or terrain mismatch")
    if name == "HeroNova":
        check(divmod(word, 262144) == base and not inside(spans.get(base, ()), t), "Wrong primary or revive timing")
    kind = out["_eventid"]
    check(target == dict(original, m_tag=move_word(word), m_snapshotUnitLink=link) and
          proof["entities"]["roles"].get(f"{name}/hero/live/{kind}/{link}"), "Changed snapshot")
    return name, player, target


def check_command(old, q, extra, view, plane, conflicts, history, proof, accepted):
    i, template, witness, target, pick, seq, followers, why = q
    src = old["source"]
    first = i if target is None else target
    new = extra[first]
    name, victim, unit = check_unit(old, first, new, view, plane, conflicts, history, proof)
    t = src[i]["_gameloop"]
    user = src[i]["_userid"]
    p = view["players"][user["m_userId"]]
    actor = history[0][p]
    selected = src[pick]["m_delta"]["m_addUnitTags"]
    check(old["labels"][pick] == "parent" and selected == [(actor[0] << 18) | actor[1]] and
          at(view["states"][actor], t)[3] and not inside(history[1].get(actor, ()), t) and
          (p <= 5) != (victim <= 5), "Unsupported actor")
    check(witness < i and old["labels"][witness] == "parent" and
          all(src[witness][k] == src[template][k] for k in
              ("_userid", "m_abil", "m_cmdFlags", "m_otherUnit", "m_unitGroup")), "Witness replaced")
    prior = old["rows"][old["mapping"][witness]]
    check(new == dict(prior, _userid=user, _gameloop=t, m_sequence=seq, m_data={"TargetUnit": unit}) and
          proof["forms"][shape(new)]["recordings"] > 0, "Different order")
    check(proof["entities"]["forms"].get(f"{name}/hero/{shape(new)}") or
          (unit["m_snapshotUnitLink"], shape(new)) in accepted, "No matching combination")
    if i != template:
        check(first == i-1 and src[first]["_eventid"] == 105 and src[first]["m_sequence"] == seq and
              src[i]["m_state"] == 1+((new["m_cmdFlags"] >> 19) & 1), "Incorrect merged issue")
    else:
        check(first == i and src[i]["_eventid"] == 27 and why == "original_order", "Unexpected full order")
    return name


def check_changes(old, extra, proof, view, history, plane):
    confirmed, pings = check_pings(old, extra, proof, view)
    src = old["source"]
    admitted = set(PING)
    roles_used, counts, clicks, kinds = Counter(), Counter(), Counter(), Counter()
    pairs = []
    accepted = {(unit_of(r)["m_snapshotUnitLink"], shape(r)) for r in old["rows"] if r["_eventid"] == 27 and unit_of(r)}
    conflicts = position_conflicts(src)
    for i, actual in extra.items():
        original = src[i]
        if original["_eventid"] != 39:
            continue
        tag = original["m_unitTag"]
        name, owners = identify(view, tag, original["_gameloop"])
        a, b = owners
        key = f"{a}.{b}" if name == "RegenGlobe" else "hero"
        check(name in TAG_ONLY and a == b and proof["entities"]["roles"].get(f"{name}/{key}/live/39") and
              actual == dict(original, m_unitTag=move_word(tag)), "Wrong click")
        if key == "hero":
            expected = "HeroNova" if name == "NovaHoloClone" else "HeroAnubarak"
            check(view["states"][history[0][a]][0][1] == expected, "No owning hero")
        clicks[name] += 1
        admitted.add(i)
    keys = set()
    for q in old["ledger"]["commands"]:
        i, template, witness, target, pick, seq, followers, why = q
        where = i if target is None else target
        key = src[i]["_userid"]["m_userId"], seq
        if where in extra:
            check(key not in keys and seq is not None, "Reused issue key")
            name = check_command(old, q, extra, view, plane, conflicts, history, proof, accepted)
            dest = extra[where]
            counts[f"{name}/{shape(dest)}"] += 1
            roles_used[f"{name}/27"] += 1
            admitted.add(where)
            kinds["full" if i == template else "short"] += 1
            if i != template:
                pairs.append([i, where])
        elif old["mapping"][i] is not None:
            dest = old["rows"][old["mapping"][i]]
        else:
            dest = None
        keys.add(key)
        for j in followers:
            if j not in extra:
                continue
            check(dest is not None and (dest["m_cmdFlags"] >> 19) & 1 and dest["m_sequence"] == seq and
                  src[j]["m_sequence"] is None and src[j]["_userid"] == src[i]["_userid"], "Inactive update")
            expected = dict(src[j], m_sequence=seq)
            kind = src[j]["_eventid"]
            if kind == 105:
                name, _, value = check_unit(old, j, extra[j], view, plane, conflicts, history, proof)
                roles_used[f"{name}/105"] += 1
                expected["m_target"] = value
            else:
                check(kind == 104 or (kind == 103 and src[j]["m_state"] == 0), "Other follower")
            check(extra[j] == expected, "Follower fields")
            kinds[f"follower_{kind}"] += 1
            admitted.add(j)
    check(admitted == set(extra), "Unverified source input")
    return pairs, dict(uses=roles_used, orders=counts, additions=kinds, pings=pings,
                       tag_cross_checks=confirmed, clicks=clicks, reference=ENTITIES[1],
                       historical_slot_and_generation=True, target_effects_proved=False)


def audit_mutations(old, extra, context):
    first = lambda k: next(j for j, r in extra.items() if r["_eventid"] == k)
    ping, click, order, update = map(first, (36, 39, 27, 105))
    bad = []
    for i, fields in [
            (ping, ("m_unit",)), (ping, ("m_point", "x")), (ping, ("m_option",)),
            (click, ("m_unitTag",)), (click, ("_gameloop",)), (order, ("m_sequence",)),
            (order, ("m_cmdFlags",)), (order, ("m_data", "TargetUnit", "m_snapshotUnitLink")),
            (update, ("m_target", "m_tag")), (update, ("m_target", "m_snapshotControlPlayerId")),
            (update, ("m_target", "m_snapshotUpkeepPlayerId")), (update, ("m_target", "m_snapshotPoint", "z")),
            (update, ("m_sequence",))]:
        sample = dict(extra)
        sample[i] = deepcopy(extra[i])
        value = sample[i]
        for field in fields[:-1]:
            value = value[field]
        value[fields[-1]] ^= 1
        try:
            check_changes(old, sample, *context)
        except ValueError:
            bad.append([i, ".".join(fields)])
        else:
            raise ValueError(f"Undetected mutation {i} {fields}")
    return bad


def verify(source, old, raw, proof, view, history, plane):
    case = read_checked(raw, old, BRANCH)
    extra = case["extra"]
    args = proof, view, history, plane
    pairs, info = check_changes(old, extra, *args)
    expected = case["report"]["evidence"]
    check(pairs == case["pairs"] and all(expected[k] == value for k, value in info.items()), "Changed evidence")
    check(expected["original_bytes"] == selected_frames(source, old["source"], extra, dict(pairs)),
          "Wrong source frame count")
    for i, before, after in case["changes"]:
        if case["mapping"][i] is None:
            check(old["source"][i]["_eventid"] == 105 and after == "unit_target" and
                  before == "command_withheld", "Other unmapped change")
    return dict(archive=record(raw), source_frames=len(old["source"]), represented=case["report"]["represented"],
                extra_frames=len(extra), native_frames=case["native_frames"], original_bytes=expected["original_bytes"],
                restored_bytes=case["restored_bytes"], restored_frames=len(old["rows"]), joined=len(pairs),
                mutations=audit_mutations(old, extra, args), verified_allocation=False, native_playback_verified=False,
                target_sync_values=0, unresolved=case["report"]["unresolved"])


def audit(source, old, wells, intervals, observations, measurement, result):
    earlier = baseline(source, old, BASE)
    return verify(source, earlier, result.read_bytes(), evidence(observations, measurement), roles.collect(source, SOURCE),
                  windows(source, intervals)[3:], grid(wells, 2240899, WELLS, HISTORICAL_GRID))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source", "old", "wells", "intervals", "observations", "measurement", "result"):
        cli.add_argument(key, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
