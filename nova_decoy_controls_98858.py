"""Identify the unit created by Nova's Holo Decoy in TEN and two 98858 recordings."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from ability_orders_98858 import ABILITIES, abilities
from click_lifetimes_98858 import births
from command_snapshot_owners import OwnerHistory
from entity_controls_98858 import phase
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row, pinned
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical
from role_controls_98858 import unit
from ten_bomb_cost_98858 import TRACKER, item, verify_frame_series

NOVA = (185225, "721086138a01ff65659616556ea617c85f968d8bd28ec888fa6397bde0ce113a")
VALIDATORS = (330385, "6b489a399b643e3f3a5f622edacd6838a09f5e6e53bc8db8e4709404f3ae2b14")
MAP = (2242323, "5ef348208cd767b73954e5881e722ecd7e60f6f36a5b6477fce4ed9eeca9584e")
CONTROLS = ((675454, "95e82736b508c35a9eaa9c379b02b2274d94182ddfb3211b2310023c14436cf5"),
            (1212878, "badd21389865c44a6cad07cca13d4c7d91885079bd9568949b46aaf60b302b2c"))
PLAIN, CLOAKED = "NovaHoloClone", "NovaHoloCloneCloaked"
SKILL, INITIAL = "NovaHoloDecoy", "NovaHoloDecoyInitialSet"
CREATE, SET = "NovaHoloCloneCreateUnit", "HoloCloneSpawnSet"
REMOVE, CLOAK = "NovaHoloCloneRemovePersistentCloak", "NovaPermanentCloak"
APPLY, LIFE = "HoloCloneTimedLifeApplyBehavior", "NovaHoloDecoyTimedLife"
FILTER = "SourceIsNotCloaked"


def catalog(nova, validators):
    def values(node, tag, attr="value"):
        return [v.get(attr) for v in node.findall(tag)]
    init = item(nova, "CEffectSet", INITIAL)
    check(values(item(nova, "CAbilEffectTarget", SKILL), "Effect") == [INITIAL] and
          values(init, "EffectArray") == ["DestroyPingUnit", CREATE, "NovaOneintheChamberApplyBehavior"] and
          values(init, "TargetLocationType") == ["Point"], "Different decoy path")
    check(values(item(nova, "CAbilEffectInstant", "NovaGhostProtocol"), "Effect") == ["NovaGhostProtocolSet"]
          and INITIAL in values(item(nova, "CEffectSet", "NovaGhostProtocolSet"), "EffectArray"),
          "Alternative source of a decoy")
    create = item(nova, "CEffectCreateUnit", CREATE)
    check(values(create, "WhichLocation", "Value") == ["TargetPoint"] and
          values(create, "SpawnUnit") == [PLAIN] and values(create, "SpawnEffect") == [SET] and
          not any(CLOAKED in node.attrib.values() for node in nova.iter()), "Not a single decoy type")
    spawn = values(item(nova, "CEffectSet", SET), "EffectArray")
    check(spawn == ["NovaCloneVitalAliasAddTrackedUnit", APPLY, REMOVE,
                    "HoloDecoyApplyActiveBehavior", "HoloCloneNormalSoundController"], "Different spawn effects")
    life = item(nova, "CBehaviorBuff", LIFE)
    check(values(item(nova, "CEffectApplyBehavior", APPLY), "Behavior") == [LIFE] and
          values(life, "Duration") == ["5"] and values(life, "FinalEffect") == ["HoloCloneExpireSet"],
          "Changed nominal duration")
    clone = item(nova, "CUnit", PLAIN)
    remove = item(nova, "CEffectRemoveBehavior", REMOVE)
    test = item(validators, "CValidatorUnitFilters", FILTER)
    check(values(clone, "BehaviorArray", "Link").count(CLOAK) == 1 and
          values(remove, "BehaviorLink") == [CLOAK] and values(remove, "ValidatorArray") == [FILTER] and
          values(test, "WhichUnit", "Value") == ["Source"] and values(test, "Filters") == ["-;Cloaked"],
          "Cannot separate cloak from type")
    changes = item(nova, "CTalent", "NovaNewRemoteDelivery").findall("AbilityModificationArray/Modifications")
    check([(v.find("Entry").get("value"), v.find("Field").get("value")) for v in changes] ==
          [(SKILL, "Range[0]"), ("NovaHoloDecoyRangeSplat", "Scale"), (PLAIN, "Sight")], "Remote Delivery")
    return dict(ability=SKILL, created=PLAIN, base_seconds=5, conditional_removal=[REMOVE, CLOAK, FILTER],
                shared_with="NovaGhostProtocol", actual_cloak_verified=False)


def overrides(path):
    pinned(path, *MAP)
    affected = {SKILL, INITIAL, CREATE, SET, APPLY, LIFE, REMOVE, FILTER, PLAIN, CLOAKED}
    checks = Counter()
    with closing(MPQArchive(path)) as arc:
        for name in read_member(arc, "(listfile)").decode("utf-8-sig").splitlines():
            if name.lower().endswith(".xml"):
                for node in ET.fromstring(read_member(arc, name)):
                    check(node.get("id") not in affected, "Decoy override")
                    if node.get("id") == CLOAK:
                        check([(s.tag, s.attrib) for s in node] ==
                              [("PeriodicEffect", {"value": "TEN41810NovaCovertOpsCloakPoll"})], "Cloak overlay")
                        checks["cloak"] += 1
                    if node.get("id") == "NovaNewRemoteDelivery":
                        group, = node
                        check(group.tag == "AbilityModificationArray" and group.attrib == {"index": "0"} and
                              [(s.get("index"), s[0].tag, s[0].get("value"), len(s)) for s in group] ==
                              [(str(i), "Value", v, 1) for i, v in enumerate(("8.500000", "8.500000", "6.000000"))],
                              "Unexpected decoy talent overlay")
                        checks["remote"] += 1
    check(checks == {"cloak": 1, "remote": 1}, "Expected the two existing Nova modifications")
    return dict(map_sha256=MAP[1], modifies_cloak=True, modifies_spawn_type=False)

def correlate(points, starts, alternatives):
    """Use a bijection on exact (owner, loop, tile X, tile Y) keys only."""
    a, b = defaultdict(list), defaultdict(list)
    for i, key in points.items():
        a[key].append(i)
    for tag, key in starts.items():
        b[key].append(tag)
    return {tags[0]: a[key][0] for key, tags in b.items() if len(tags) == len(a[key]) == 1
            and key[:2] not in alternatives}


def measure(path, size, key):
    pinned(path, size, key)
    old = key == SOURCE
    proto = load_protocol(41810) if old else target_protocol()
    build, bits, link = (41810, 18, 244) if old else (98858, 22, 521)
    with closing(MPQArchive(path)) as arc:
        head = proto.decode_replay_header(arc.header["user_data_header"]["content"])
        v = head["m_version"]
        check((v["m_build"], v["m_baseBuild"], head["m_dataBuildNum"]) == (build,)*3 and
              (old or head["m_ngdpRootKey"]["m_data"].hex() == ROOT), "Incorrect build")
        game = read_member(arc, "replay.game.events")
        tracker = read_member(arc, "replay.tracker.events")
    check(not old or ((len(tracker), digest(tracker)) == TRACKER and digest(game) == SOURCE_GAME_SHA256),
          "Wrong source streams")
    events = list(proto.decode_replay_tracker_events(tracker))
    view = dict(states=timeline(events), gen=births(events), owners=OwnerHistory(events))
    users = {e["m_userId"]: e["m_playerId"] for e in events if e["_eventid"] == 9 and e["m_userId"] is not None}
    check(len(users) == len(set(users.values())) == 10, "Incomplete roster")
    hero, = [k for k, seq in view["states"].items() if seq[0][1] == "HeroNova"]
    owner = view["states"][hero][0][2]
    starts, types, chosen = {}, {}, set()
    for i, e in enumerate(events):
        tag = e.get("m_unitTagIndex"), e.get("m_unitTagRecycle")
        if e["_eventid"] == 1 and e["m_unitTypeName"].startswith(b"NovaHoloClone"):
            kind = e["m_unitTypeName"].decode("ascii")
            check(tag not in starts and e["m_controlPlayerId"] == owner == e["m_upkeepPlayerId"] and
                  (kind == PLAIN or old and kind == CLOAKED), "Unrecognized summon")
            starts[tag] = owner, e["_gameloop"], e["m_x"], e["m_y"]
            types[tag] = kind
        if e["_eventid"] == 9 or tag in starts or tag == hero:
            chosen.add(i)
    verified = verify_frame_series(tracker, events, proto, chosen, True)
    points, alternatives, selections, shots = {}, set(), [], []
    prior = pos = checked = 0
    for i, e in enumerate(proto.decode_replay_game_events(game)):
        t, k, sender = e["_gameloop"], e["_eventid"], users.get(e["_userid"]["m_userId"])
        n, b = divmod(e["_bits"], 8)
        check(n and not b and t >= prior, "Bad frame")
        target = unit(e)
        tag = divmod(target["m_tag"], 1 << bits) if target else None
        ability = (e.get("m_abil") or {}).get("m_abilLink")
        relevant = False
        if k == 28 and sender == owner:
            selections.append((i, [divmod(q, 1 << bits) for q in e["m_delta"]["m_addUnitTags"]]))
            relevant = True
        if ability == link:
            check(sender == owner and e["m_abil"] == dict(m_abilLink=link, m_abilCmdIndex=0, m_abilCmdData=None)
                  and set(e["m_data"]) == {"TargetPoint"} and e["m_otherUnit"] is None and
                  e["m_unitGroup"] is None and e.get("m_vector") is None, "Decoy descriptor")
            q = e["m_data"]["TargetPoint"]
            points[i] = owner, t, q["x"] >> 12, q["y"] >> 12
            relevant = True
        elif ability is not None and sender == owner:
            alternatives.add((owner, t))
        if tag in starts:
            shots.append((i, tag, t, sender, k, target))
            relevant = True
        if relevant:
            frame = game[pos:pos+n]
            check(encode_physical(proto, e, prior) == frame and
                  (old or native_encode([native_row(strip(e), prior, proto)]) == frame), "Physical operand")
            checked += 1
        prior, pos = t, pos+n
    check(pos == len(game) and len(selections) == 1 and selections[0][1] == [hero] and
          selections[0][0] < min(points), "Selection or stream changed")
    joins = correlate(points, starts, alternatives)
    live, same, exact, timed, unseen = Counter(), Counter(), Counter(), Counter(), Counter()
    targets = {}
    for i, tag, t, sender, k, target in shots:
        name, tick, kind = types[tag], starts[tag][1], str(k)
        life = view["states"][tag]
        case = phase(view, target["m_tag"], t, bits)
        check(sender in users.values() and sender != owner and (target["m_targetUnitFlags"], target["m_timer"],
              target["m_snapshotControlPlayerId"], target["m_snapshotUpkeepPlayerId"]) == (111, 0, owner, owner),
              "Wrong target owner or flags")
        if case != (name, (owner, owner), "live"):
            unseen[kind] += 1
            continue
        number = target["m_snapshotUnitLink"]
        live[f"{name}/{number}"] += 1
        if tag not in joins:
            continue
        at_issue = at(view["states"][hero], tick)
        check(at_issue and at_issue[1:] == ("HeroNova", owner, True) and
              life[0] == (tick, name, owner, True), "Ambiguous actor")
        same[kind] += 1
        if len(life) == 2 and life[1] == (tick+81, name, owner, False) and tick < t < tick+81:
            timed[kind] += 1
            targets[i] = (tag, number, joins[tag])
            exact[f"{name}/{number}"] += 1
    check(not old or len(targets) == len(shots), "Unmatched TEN operand")
    return dict(build=build, sha256=key, game=digest(game), tracker=digest(tracker), orders=len(points),
                births=Counter(types.values()), same_tick_point=len(joins), live=live, linked=same,
                linked_81=timed, linked_81_types=exact, outside_life=unseen, verified_tracker=verified,
                verified_game=checked, targeted_81_generations=len({tag for tag, _, _ in targets.values()})), targets

def prove(source, control_a, control_b, nova, validators, map_file, observations):
    model = catalog(ET.fromstring(pinned(nova, *NOVA)), ET.fromstring(pinned(validators, *VALIDATORS)))
    overlay = overrides(map_file)
    skill = abilities(observations)[0]["244/0"]
    check((skill["ability"], skill["number"], skill["recorded"]) == (SKILL, 521, True), "Skill mapping")
    ten, targets = measure(source, 635140, SOURCE)
    controls = [measure(path, *pin)[0] for path, pin in zip((control_a, control_b), CONTROLS, strict=True)]
    check(ten["live"] == {CLOAKED+"/207": 31, PLAIN+"/89": 1} == ten["linked_81_types"] and
          ten["targeted_81_generations"] == 3, "Changed historical operands")
    check(len({c["game"] for c in controls}) == 2 and all(
          set(c["live"]) == set(c["linked_81_types"]) == {PLAIN+"/743"} and c["linked_81"]["27"] and
          c["linked_81"]["105"] for c in controls), "Missing independent physical operands")
    return dict(catalog=model, map=overlay, nova_sha256=NOVA[1], validators_sha256=VALIDATORS[1],
                abilities=ABILITIES[1][1], source=ten, controls=controls, root=ROOT, old_links=[89, 207],
                new_link=743, allocation_verified=False, simulated=False), targets


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "control_a", "control_b", "nova", "validators", "map_file", "observations"):
        cli.add_argument(name, type=Path)
    print(json.dumps(prove(**vars(cli.parse_args()))[0], sort_keys=True, indent=2))
