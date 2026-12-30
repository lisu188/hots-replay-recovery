"""Verify the scope of TEN's single Verdant Spheres activation per Kael'thas.

This checks the recorded orders, not successful casts. The model describes a
particular path through the data. It never advances the original simulation.
"""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from io import BytesIO
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned

RECORDING = (14165209, "c02f2201bb2519c0d8ca1eec686671d120bb6c4e73f0053642c2c17a238eb77b")
MEASURED = (2053, "353044ff20303dd532564648fd03f563ad4c5efd4c890c853049ec08d961684b")
CATALOG = (276044, "39cf6954288e32edd73dfed13f82e45ab5f944a54f9f3fa9adaf2aacc7ffc13b")
TRACKER = (328838, "1a9a556f9f1fde466d17c4a3a3fbb31cbec8d8086bef97efeb796f1f5175245f")
ABILITY = "KaelthasLivingBomb"
TRAIT = "KaelthasVerdantSpheres"
RESET = TRAIT + "DeactivateLivingBombModifyPlayer"
ENERGY = "Abil,KaelthasLivingBomb,Cost[0].Vital[Energy]"
COOLDOWN = "Abil,KaelthasLivingBomb,Cost[0].Cooldown.TimeUse"
LINKS = {572: 387, 577: 393}
FLAGS = {256: 256, 2097408: 1048832, 1048832: 524544}


def item(tree, kind, name):
    hits = tree.findall(f"{kind}[@id='{name}']")
    check(len(hits) == 1, "Missing or duplicate " + name)
    return hits[0]


def references(root, text):
    return [(v.tag, v.get("id"), node.tag) for v in root for node in v.iter()
            if node is not v and text in node.attrib.values()]


def cost_flow(tree):
    """Trace both player writes from the current ability declarations."""
    bomb = item(tree, "CAbilEffectTarget", ABILITY)
    cost, = bomb.findall("Cost")
    check(cost.find("Cooldown").attrib == {"TimeUse": "10"} and
          cost.find("Vital").attrib == {"index": "Energy", "value": "50"}, "Unexpected original costs")
    cast = item(tree, "CAbilEffectInstant", TRAIT)
    begin = item(tree, "CEffectSet", cast.find("Effect").get("value"))
    apply = item(tree, "CEffectApplyBehavior", TRAIT+"ApplyActiveBehavior")
    active = item(tree, "CBehaviorBuff", apply.find("Behavior").get("value"))
    check(active.get("id") == TRAIT+"Active" and apply.find("WhichUnit").get("Value") == "Caster",
          "Unexpected active behavior")
    finish = item(tree, "CEffectSet", active.find("FinalEffect").get("value"))
    prep = item(tree, "CEffectSet", bomb.find("PrepEffect").get("value"))
    start = TRAIT+"ActivateLivingBombModifyPlayer"
    valid = "KaelthasCasterVerdantSpheresActive"
    start_chain = [v.get("value") for v in begin.findall("EffectArray")]
    check(begin.get("id") == TRAIT+"CastSet" and
          start_chain.index(apply.get("id")) < start_chain.index(start) and
          prep.get("id") == ABILITY+"PrepSet" and
          [n.get("value") for n in prep.findall("EffectArray")] == ["DismountDecloakCasterSet", start+"Cast"],
          "Unexpected activation chain")
    check(finish.get("id") == TRAIT+"DeactivateSet" and
          [v.get("value") for v in finish.findall("EffectArray")] ==
          [TRAIT+"DeactivateFlamestrikeModifyPlayer", RESET] and
          references(tree, RESET) == [("CEffectSet", finish.get("id"), "EffectArray")] and
          references(tree, finish.get("id")) == [("CBehaviorBuff", active.get("id"), "FinalEffect")],
          "Unscoped reset")
    test = item(tree, "CValidatorUnitCompareBehaviorCount", valid)
    check([n.attrib for n in test] == [{"Value": "Caster"}, {"value": "GE"}, {"value": "1"},
                                     {"value": active.get("id")}], "Different caster test")
    expected = {start: [(ENERGY, "0")], start+"Cast": [(COOLDOWN, "0.000")],
                RESET: [(ENERGY, "50"), (COOLDOWN, "10")]}
    for name, changes in expected.items():
        effect = item(tree, "CEffectModifyPlayer", name)
        check(effect.find("WhichPlayer").attrib == {"Value": "Caster"} and
              [v.get("value") for v in effect.findall("ValidatorArray")] == ([] if name == RESET else [valid])
              and [v.attrib for v in effect.findall("EffectArray")] ==
              [dict(Operation="Set", Reference=k, Value=v) for k, v in changes], "Different player effect")
    check(Counter(v.get("Reference") for v in tree.iter() if
                  v.get("Reference", "").startswith("Abil,"+ABILITY+",Cost")) == {ENERGY: 2, COOLDOWN: 2},
          "Other cost references in hero catalog")
    return dict(activation=begin.get("id"), active=active.get("id"), prep=prep.get("id"),
                final=finish.get("id"), caster_effect=RESET, selector="Caster",
                old_fields=[dict(index=i, field=r, value=v) for i, (r,v) in enumerate(expected[RESET])])


def limits(attempts, cooldown_loops):
    """Count earliest eligible starts under the cooldown ALONE, assuming every such attempt succeeds."""
    check(type(cooldown_loops) is int and cooldown_loops >= 0 and
          all(type(t) is int and t >= 0 for t in attempts) and sorted(attempts) == attempts, "Invalid times")
    ready = n = 0
    for t in attempts:
        if t >= ready:
            n += 1
            ready = t+cooldown_loops
    return n


def single_activation(born, died, revived, uses, attempts, explicit_through_revival):
    check(len(uses) == 1 and attempts and born < uses[0] < died < revived < min(attempts) and
          explicit_through_revival == [(uses[0], 577)], "Requires a single activation before the first death")
    return dict(born=born, activated_order=uses[0], first_death=died, first_revival=revived,
                first_bomb_order=attempts[0], attempts=len(attempts),
                opportunities_under_cooldown_only={"stock_160": limits(attempts, 160), "adapted_0": limits(attempts, 0)})


def verify_frame_series(data, events, proto, selected, tracker=False):
    from encoders import encode_tracker_events
    from repair_r8_command_sequences import encode_physical

    pos = prior = seen = 0
    for i, row in enumerate(events):
        n, b = divmod(row["_bits"], 8)
        t = row["_gameloop"]
        check(n and not b and t >= prior, "Bad frame layout")
        if i in selected:
            image = (encode_tracker_events([dict(row, _gameloop=t-prior)], proto) if tracker
                     else encode_physical(proto, row, prior))
            check(image == data[pos:pos+n], "Changed frame")
            seen += 1
        pos, prior = pos+n, t
    check(pos == len(data) and seen == len(selected), "Incomplete frame walk")
    return seen


def projected(order, actor, old, mapping, current):
    """Match an order and every compressed operand through the final recorder mapping."""
    i, j, dest = order.issue, order.template, mapping[order.issue]
    desc, issue = old[j], old[i]
    link = desc["m_abil"]["m_abilLink"]
    check(desc["m_abil"] == dict(m_abilLink=link, m_abilCmdIndex=0, m_abilCmdData=None) and
          issue["_userid"]["m_userId"] == actor and order.key is not None, "Ambiguous command")
    if i == j:
        check(order.target is None and issue["_eventid"] == 27, "Broken original command")
        value = issue["m_data"].get("TargetUnit")
    else:
        check(link == 572 and order.target == i-1 and old[i-1]["_eventid"] == 105 and
              old[i-1]["_userid"] == issue["_userid"] and old[i-1]["m_sequence"] == order.key and
              mapping[i-1] == dest and issue["_eventid"] == 103 and issue["m_state"] == 1, "Broken repeated cast")
        value = old[i-1]["m_target"]
    check((link == 577 and desc["m_data"] == {"None": None} and not value) or
          (link == 572 and value and value["m_tag"]), "Wrong target class")
    if dest is None:
        check(link == 572, "Missing activation")
        return divmod(value["m_tag"], 1 << 18)
    row = current[dest]
    check(row["_eventid"] == 27 and row["_userid"] == issue["_userid"] and
          row["_gameloop"] == issue["_gameloop"] and row["m_sequence"] == order.key and
          row["m_abil"] == dict(desc["m_abil"], m_abilLink=LINKS[link]) and
          row["m_cmdFlags"] == FLAGS[desc["m_cmdFlags"]] and row["m_vector"] is None and
          all(row[k] is None and desc[k] is None for k in ("m_unitGroup", "m_otherUnit")),
          "Changed caster, time or command")
    if link == 577:
        check(row["m_data"] == desc["m_data"], "Unexpected activation operand")
    else:
        target = row["m_data"]["TargetUnit"]
        check(divmod(target["m_tag"], 1 << 22) == divmod(value["m_tag"], 1 << 18) and
              target["m_snapshotPoint"] == value["m_snapshotPoint"], "Different recorded unit or position")
    return None


def scope(source, recorder, observations):
    from fire_records_98858 import commands
    from match_selections import at, timeline
    from mpq_mixed_sectors import read_member
    from mpq_reader import MPQArchive
    from opening_birth_wire import target_protocol
    from protocol_loader import load_protocol

    pinned(source, 635140, SOURCE)
    previous = json.loads(pinned(observations/"living-bomb-bug-41810.json", *MEASURED))
    earlier = {a["player"]: a for a in previous["players"]["41810"] if a["recording"] == "TEN"}
    with closing(MPQArchive(source)) as arc:
        game = read_member(arc, "replay.game.events")
        tracker = read_member(arc, "replay.tracker.events")
    check(digest(game) == SOURCE_GAME_SHA256 and (len(tracker), digest(tracker)) == TRACKER, "Wrong match")
    with ZipFile(BytesIO(pinned(recorder, *RECORDING))) as z:
        current = z.read("game-inputs.bin")
        mapping = json.loads(z.read("source-to-output.json"))
    old, new = load_protocol(41810), target_protocol()
    events = list(old.decode_replay_game_events(game))
    now = list(new.decode_replay_game_events(current))
    history = list(old.decode_replay_tracker_events(tracker))
    check(len(mapping) == len(events) == 104257 and len(now) == 80823, "Recording sizes")
    groups, lifetimes = commands(events), timeline(history)
    users = {e["m_playerId"]: e["m_userId"] for e in history if e["_eventid"] == 9}
    heroes = [(e["m_controlPlayerId"], (e["m_unitTagIndex"], e["m_unitTagRecycle"]))
              for e in history if e["_eventid"] == 1 and e["m_unitTypeName"] == b"HeroKaelthas"]
    check(len(heroes) == 2 and {p for p, tag in heroes} == earlier.keys() == {4, 7}
          and len(set(users.values())) == 10, "Other hero cohort")
    accepted, original, tracker_frames, summary = set(), set(), set(), []
    for player, tag in sorted(heroes):
        actor = users[player]
        life = lifetimes[tag]
        first, end, back = life[:3]
        check(all(s[1:3] == ("HeroKaelthas", player) for s in life[:3]) and
              [s[-1] for s in life[:3]] == [True, False, True], "Hero history")
        tracker_frames.update(i for i, e in enumerate(history)
                              if (e.get("m_unitTagIndex"), e.get("m_unitTagRecycle")) == tag
                              or (e["_eventid"] == 9 and e["m_playerId"] == player))
        used, attempts, opening = [], [], []
        missing, kinds = Counter(), Counter()
        for order in groups:
            if order.user != actor:
                continue
            i, j = order.issue, order.template
            link = (events[j]["m_abil"] or {}).get("m_abilLink")
            t = events[i]["_gameloop"]
            if link is not None and t <= back[0]:
                opening.append((t, link))
            if link not in LINKS:
                continue
            original.update((i, j))
            if order.target is not None:
                original.add(order.target)
            slot = projected(order, actor, events, mapping, now)
            if link == 577:
                used.append(t)
                anchors = [(k, e) for k, e in enumerate(events[:i]) if e["_userid"]["m_userId"] == actor
                           and e["_eventid"] in (25, 28, 29, 101, 102)]
                anchor, pick = anchors[-1]
                check(pick["_eventid"] == 28 and pick["m_controlGroupId"] == 10 and
                      pick["m_delta"]["m_addUnitTags"] == [tag[0] << 18 | tag[1]] and
                      now[mapping[anchor]]["m_delta"]["m_addUnitTags"] == [tag[0] << 22 | tag[1]],
                      "Unbound activation")
                original.add(anchor)
                accepted.add(mapping[anchor])
            else:
                attempts.append(t)
                kinds["repeated" if i != j else "full"] += 1
            if slot is None:
                accepted.add(mapping[i])
            else:
                missing[at(lifetimes[slot], t)[1]] += 1
        report = single_activation(first[0], end[0], back[0], used, attempts, opening)
        ref = earlier[player]
        check((used[0], end[0], len(attempts), limits(attempts, 160)) ==
              (ref["first_trait_order"], ref["next_death"], ref["living_bomb_orders"],
               ref["possible_with_cooldown"]), "Different earlier count")
        summary.append(dict(report, player=player, source_orders=kinds, omitted_targets=missing,
                            represented_bombs=len(attempts)-sum(missing.values())))
    target = {i for i, e in enumerate(now) if e["_eventid"] == 27 and
              (e["m_abil"] or {}).get("m_abilLink") in LINKS.values()}
    check(target == {i for i in accepted if now[i]["_eventid"] == 27} and len(target) == 887,
          "Partial reconciliation")
    return dict(source=SOURCE, recorder=RECORDING[1], spells=summary,
                historical_frames=verify_frame_series(game, events, old, original),
                tracker_frames=verify_frame_series(tracker, history, old, tracker_frames, tracker=True),
                projected_frames=verify_frame_series(current, now, new, accepted),
                represented_bomb_orders=sum(v["represented_bombs"] for v in summary),
                activation_orders=2, verified_successful_casts=None, target_sync_values=0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "recorder", "observations", "destination"):
        cli.add_argument(name, type=Path)
    a = cli.parse_args()
    report = scope(a.source, a.recorder, a.observations)
    with a.destination.open("xb") as f:
        f.write((json.dumps(report, indent=2, sort_keys=True)+"\n").encode("ascii"))
