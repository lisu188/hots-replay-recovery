"""Rebuild TEN event-27 unit commands on independently identified fixed placements or primary heroes."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_gate_order_map import definition
from command_authored_xy import fixed, get_target
from command_snapshot_owners import OWNER_FIELDS, OwnerHistory
from encoders import encode_game_events, encode_tracker_events
from first_tier_inputs_98785 import ABATHUR
from hero_revive_wire import GATE_MAP, source_curve
from implicit_building_issues import geometry as building_geometry, town_lifetimes
from implicit_hero_issues import HEROES, geometry as hero_geometry
from initial_talent_tracker import history
from literal_inputs_98785 import (
    CONTROLS,
    CURRENT,
    DRAGON,
    DRAGON_PACKAGE,
    ROOT_KEY,
    check,
    digest,
    native_row,
    pinned,
    read_case,
)
from map_startup_identity import parse_objects
from match_selections import at, groups, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from opening_inputs_98785 import MORE
from point_sessions_98785 import HEAD65, strip
from predict_camp_captures import SOURCE
from project_rank_targets import lifetime_ends
from protocol_loader import load_protocol
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical, iter_frames
from repair_unit_tags import components, pack
from signed_game_input_map import MODEL_ROUTINES
from snapshot_wire import terrain
from verify_signed_tracker import frames

FINAL_MAP = "377ea28789362dc80c1a03023927321cc72934909170a1992a1d7c02111674d1"
NINTH = "b00e19355789b907882858a13b8fcf980f859088e5a07ed6f84c9ce0051def18"
PARENT = "ce43e67536d87c50e6d57834ad414288cc8706b2acbb7d49970bdb766f34a678"
LEDGER = "119ef92ce17e1858181ba9cbdf65d4fd87b91b4d9129b31f26ac10acd87cea17"
IMPLICIT = (0x100108, 0x80108)
SYMBIOTE = (166, 199)
SPELL_FLAGS = (0x100, 0x2100100)
STATIC_PREFIX = ("TownCannonTower", "TownTownHall", "TownGate", "TownWall", "TownMoonwell")


def allowed(name):
    return name in HEROES or name == "KingsCore" or name.startswith(STATIC_PREFIX)


def identity(tick, tag, states, owners, shift):
    key = components(tag, shift)
    state = at(states.get(key, ()), tick)
    if not state or not state[3] or state[0] >= tick:
        return None
    pair, reason = owners.lookup(tag, tick, shift)
    if reason not in ("alive", "revived") or not pair or None in pair:
        return None
    return key, state[1], pair


def stock_anchors(stock, events):
    pinned(stock, 2228175, DRAGON_PACKAGE)
    with closing(MPQArchive(stock)) as arc:
        objects = read_member(arc, "Objects")
    plane = terrain(stock)
    initial = {
        (r["m_unitTagIndex"], r["m_unitTagRecycle"]): r
        for r in events
        if r["_eventid"] == 1 and r["_gameloop"] == 0
    }
    out = {}
    z = {
        int(u.get("Id")): u.get("Position").split(",")[2]
        for u in ET.fromstring(objects).findall("ObjectUnit")
    }
    for i, pl in enumerate(parse_objects(objects)):
        if not allowed(pl.unit_type) or pl.unit_type in HEROES or float(z[pl.object_id]) != 0:
            continue
        x, y = fixed(pl.x), fixed(pl.y)
        if x is None or y is None:
            continue
        unit = initial[i, 1]
        check(
            (unit["m_unitTypeName"].decode(), unit["m_x"], unit["m_y"])
            == (pl.unit_type, x // 4096, y // 4096),
            "Stock Dragon authored rank differs from tracker",
        )
        height, remainder = plane.sample(x, y)
        if not remainder:
            out[i, 1] = ((x, y, height), pl.unit_type)
    return out


def gather(path, h, size, build, stock=None, target_build=CURRENT, dragon_controls=(DRAGON,)):
    modern = build == target_build
    p = target_protocol() if modern else load_protocol(41810)
    raw, _, _, _ = read_case(path, h, size, build, p)
    with closing(MPQArchive(path)) as arc:
        tracker_raw = arc.read_file("replay.tracker.events")
    tr = frames(tracker_raw, p)
    events = [e for e, _, _, _ in tr]
    states, owners = timeline(events), OwnerHistory(events)
    setup, heroes, _ = history(events)
    symbirth = {}
    for r, previous, offset, length in tr:
        if r["_eventid"] == 1 and r["m_unitTypeName"] == b"AbathurSymbiote":
            check(
                encode_tracker_events([{**r, "_gameloop": r["_gameloop"] - previous}], p)
                == tracker_raw[offset : offset + length],
                "Physical symbiote birth differs",
            )
            symbirth.setdefault((r["_gameloop"], r["m_controlPlayerId"]), []).append(r)
    shift = 22 if modern else 18
    issue_rows = []
    links = defaultdict(set)
    reverse = defaultdict(set)
    selections = defaultdict(set)
    signatures = Counter()
    geometry_hits = Counter()
    static = stock_anchors(stock, events) if h in dragon_controls else {}
    boundaries = lifetime_ends(events, static)
    peer = defaultdict(lambda: defaultdict(set))
    spell = Counter()
    spell_roles = Counter()
    shot_counts = Counter()
    candidates = {}
    for i, (r, prev, physical) in enumerate(iter_frames(p, raw)):
        tick = r["_gameloop"]
        user = r["_userid"]["m_userId"]
        if r["_eventid"] == 27:
            shot_counts[tick, user] += 1
        if r["_eventid"] == 28:
            for group, word in groups(r["m_delta"]):
                iid = identity(tick, word, states, owners, shift)
                if iid:
                    selections[iid[1]].add(group["m_unitLink"])
        target = get_target(r)
        if not target:
            continue
        is_issue = r["_eventid"] == 27
        key = components(target["m_tag"], shift)
        if not modern:
            peer[key, tick][user].add(tuple(target["m_snapshotPoint"][k] for k in "xyz"))
        iid = identity(tick, target["m_tag"], states, owners, shift)
        if iid and iid[2] == tuple(target[k] for k in OWNER_FIELDS):
            _, name, pair = iid
            lbl = target["m_snapshotUnitLink"]
            reverse[lbl].add(name)
            if not is_issue:
                links[name].add(lbl)
            if (
                allowed(name)
                and is_issue
                and r["m_abil"] is None
                and r["m_otherUnit"] is None
                and r["m_unitGroup"] is None
            ):
                if modern:
                    check(
                        native_encode([native_row(r, prev, p)]) == physical,
                        "Physical current target issue differs",
                    )
                signatures[
                    name,
                    lbl,
                    r["m_cmdFlags"],
                    target["m_targetUnitFlags"],
                    target["m_timer"],
                    r.get("m_vector") is None,
                ] += 1
                if (
                    key in static
                    and tick < boundaries.get(key, tick + 1)
                    and static[key] == (tuple(target["m_snapshotPoint"][k] for k in "xyz"), name)
                ):
                    geometry_hits[
                        name, lbl, r["m_cmdFlags"], target["m_targetUnitFlags"], target["m_timer"]
                    ] += 1
        if not is_issue:
            continue
        hero = heroes.get(setup.get(user, (None, None))[1], (None, None))[1]
        player = setup.get(user, (None, None))[1]
        if hero == "HeroAbathur" and r["m_abil"]:
            near = symbirth.get((tick + 1, player), [])
            close = [
                s
                for s in near
                if s["m_upkeepPlayerId"] == player
                and (s["m_x"], s["m_y"]) == tuple(target["m_snapshotPoint"][axis] // 4096 for axis in "xy")
            ]
            if len(close) == len(near) == 1:
                ab = r["m_abil"]
                word = (
                    ab["m_abilLink"],
                    ab["m_abilCmdIndex"],
                    ab["m_abilCmdData"],
                    r["m_cmdFlags"],
                    r.get("m_vector") is None,
                    r["m_otherUnit"] is None,
                    r["m_unitGroup"] is None,
                )
                check(encode_physical(p, r, prev) == physical, "Physical symbiote issue differs")
                if modern:
                    check(
                        native_encode([native_row(r, prev, p)]) == physical, "Native symbiote issue differs"
                    )
                witness = None
                if iid and iid[2] == tuple(target[k] for k in OWNER_FIELDS):
                    name = iid[1]
                    is_player_hero = heroes.get(iid[2][0], (None, None))[1] == name
                    role = (
                        "hero"
                        if is_player_hero
                        else (
                            "structure"
                            if name == "KingsCore" or name.startswith(STATIC_PREFIX)
                            else "other"
                        )
                    )
                    witness = (role, target["m_targetUnitFlags"], target["m_timer"])
                candidates[i] = (tick, user, word, witness)
        if not modern:
            issue_rows.append((i, r, prev, physical))
    accepted = set()
    for i, (tick, user, word, witness) in candidates.items():
        if shot_counts[tick, user] != 1:
            continue
        accepted.add(i)
        spell[word] += 1
        if witness:
            spell_roles[witness] += 1
    if modern:
        return dict(
            sha=h,
            links=dict(links),
            reverse=dict(reverse),
            selections=dict(selections),
            signatures=signatures,
            spell=spell,
            spell_roles=spell_roles,
            geometry_hits=geometry_hits,
        )
    issue_rows = [(i, r, prev, physical, i in accepted) for i, r, prev, physical in issue_rows]
    return p, events, states, owners, issue_rows, peer, links, reverse, selections, spell


def target_case(args):
    path, h, size, stock = args
    return gather(path, h, size, CURRENT, stock)


def references(cases,heldout=NINTH,allow_missing_spell=False):
    distinct = defaultdict(set)
    for c in cases:
        for link, names in c["reverse"].items():
            distinct[link].update(names)
    names = {name for c in cases for name in c["links"] if allowed(name)}
    confirmed = {}
    witness = {}
    for name in sorted(names):
        labels = set().union(*(c["links"].get(name, set()) for c in cases))
        if len(labels) != 1:
            continue
        (label,) = labels
        aliases = distinct[label] - {name}
        if aliases and not (name.startswith("TownCannonTower") and aliases == {"TownCannonTowerDead"}):
            continue
        sig = name, label, IMPLICIT[1], 111, 0, True
        update = [c["sha"] for c in cases if label in c["links"].get(name, ())]
        selected = [c["sha"] for c in cases if label in c["selections"].get(name, ())]
        native = sum(c["signatures"][sig] for c in cases)
        positions = sum(c["geometry_hits"][sig[:5]] for c in cases)
        if not native or (len(update) < 2 and not positions and not (selected and name in HEROES)):
            continue
        confirmed[name] = label
        witness[name] = dict(
            link=label,
            update_recordings=len(update),
            selection_recordings=len(selected),
            native_issues=native,
            native_dragon_exact_structure_issues=positions,
            observed_aliases=sorted(aliases),
            heldout_native_issues=next(c["signatures"][sig] for c in cases if c["sha"] == heldout),
        )
    allsp = sum((c["spell"] for c in cases), Counter())
    check(
        (allow_missing_spell and not allsp) or set(allsp) == {(SYMBIOTE[1], 0, None, SPELL_FLAGS[1], True, True, True)},
        "Ambiguous current Symbiote issue",
    )
    return confirmed, witness, allsp.total()


def map_binding(gate, final, abathur_xml, package=(2220850,FINAL_MAP), identical_unit_data=True):
    check(digest(gate.read_bytes()) == GATE_MAP, "Unknown historical layout")
    pinned(final, *package)
    members = ("Objects", "MapInfo", "Regions", "t3SyncHeightMap")
    if identical_unit_data:
        members += (r"Base.StormData\GameData\UnitData.xml",)
    with closing(MPQArchive(gate)) as a, closing(MPQArchive(final)) as b:
        original = {n: read_member(a, n) for n in members}
        check(all(raw == read_member(b, n) for n, raw in original.items()), "Placement or terrain differs")
        scripts = [
            read_member(arc, "MapScript.galaxy").decode("utf-8-sig").replace("\r\n", "\n") for arc in (a, b)
        ]
        for kind, name in MODEL_ROUTINES:
            check(
                definition(scripts[0], kind, name) == definition(scripts[1], kind, name),
                "Startup or respawn differs",
            )
        for name in b.read_file("(listfile)").decode().splitlines():
            if name.lower().startswith("base.stormdata\\gamedata\\") and name.lower().endswith(".xml"):
                check(
                    not any(
                        n.get("id")
                        in {"AbathurSymbiote", "AbathurSymbioteInitialDelay", "SymbioteLinkPersistent"}
                        for n in ET.fromstring(read_member(b, name))
                    ),
                    "Custom map changes the Symbiote dispatch",
                )
    xml = ET.fromstring(
        pinned(abathur_xml, 309244, "757008e78542e0e291977695711a724b5811caba2a3328d66068f432dad2a9ea")
    )
    route = xml.find("CAbilEffectTarget[@id='AbathurSymbiote']")
    check(
        route.find("Effect").get("value") == "AbathurSymbioteInitialDelay"
        and xml.find("CEffectCreatePersistent[@id='AbathurSymbioteInitialDelay']/PeriodicEffectArray").get(
            "value"
        )
        == "SymbioteLinkPersistent"
        and xml.find("CEffectCreatePersistent[@id='SymbioteLinkPersistent']/WhichLocation").get("Value")
        == "TargetUnit"
        and xml.find("CUnit[@id='AbathurSymbiote']") is not None,
        "Unexpected ability effect or unit",
    )
    return {n: digest(r) for n, r in original.items()}


def project(source, gate, mechanics, curve, links, cases):
    p, tr, states, owners, all_rows, peers, old_links, old_reverse, selected, spells = gather(
        source, SOURCE, 635140, 41810
    )
    check(
        set(spells) == {(SYMBIOTE[0], 0, None, SPELL_FLAGS[0], True, True, True)},
        "Unexpected historical Symbiote signature",
    )
    with closing(MPQArchive(gate)) as a:
        static_names = {
            u.unit_type for u in parse_objects(read_member(a, "Objects")) if allowed(u.unit_type)
        }
    fixed_points = building_geometry(source, 41810, p, gate, mechanics, tr, static_names)
    ends = lifetime_ends(tr, fixed_points)
    heroes, cut = hero_geometry(source, 41810, p, gate, mechanics, tr, source_curve(curve))
    town_lifetimes(fixed_points, tr, ends, cut)
    plane = terrain(gate)
    rejects = Counter()
    detail = Counter()
    admitted = {}
    delta = []
    spell_scopes = {k for c in cases for k in c["spell_roles"]}
    check(
        {delete_zero_bit(IMPLICIT[0], bit) for bit in range(9, 15)} == {IMPLICIT[1]},
        "Implicit command flags differ",
    )
    class_counts = Counter(
        "implicit" if r["m_abil"] is None else "explicit" for i, r, prev, physical, sym in all_rows
    )
    check(class_counts == {"implicit": 740, "explicit": 874}, "Source unit-command populations differ")

    def reject(k, reason):
        rejects[k + "/" + reason] += 1

    for i, r, prev, physical, sym in all_rows:
        implicit = r["m_abil"] is None
        kind = "implicit" if implicit else "explicit"
        tick = r["_gameloop"]
        user = r["_userid"]["m_userId"]
        snap = r["m_data"]["TargetUnit"]
        key = components(snap["m_tag"], 18)
        if not implicit and not sym:
            reject(kind, "no_unique_matching_ability_effect")
            continue
        if (
            r["m_cmdFlags"] != (IMPLICIT[0] if implicit else SPELL_FLAGS[0])
            or r["m_otherUnit"] is not None
            or r["m_unitGroup"] is not None
        ):
            reject(kind, "unsupported_command_fields")
            continue
        if tick > cut:
            reject(kind, "after_core")
            continue
        if key in fixed_points and 0 < tick < ends.get(key, cut + 1):
            name, xyz, owner = fixed_points[key]
            group = "structure"
        elif key in heroes:
            name, owner, independent, original = heroes[key]
            life = at(independent, tick)
            if not life or life != at(original, tick) or life[0] >= tick or not life[1]:
                reject(kind, "hero_lifetime")
                continue
            other = {q for who, points in peers[key, tick].items() if who != user for q in points}
            if len(other) != 1:
                reject(kind, "missing_same_loop_peer_position")
                continue
            (xyz,) = other
            x, y, z = xyz
            if not (
                0 <= x < (plane.width - 1) * 4096 and 0 <= y < (plane.height - 1) * 4096
            ) or plane.sample(x, y) != (z, 0):
                reject(kind, "terrain_or_exact_elevation")
                continue
            group = "hero"
        else:
            reject(kind, "other_target_or_ended_placement")
            continue
        latest, reason = owners.lookup(snap["m_tag"], tick, 18)
        if latest != owner or reason not in ("alive", "revived"):
            reject(kind, "uncertain_owners")
            continue
        if name not in links:
            reject(kind, "current_type_link")
            continue
        source_links = old_links[name]
        if len(source_links) != 1 or (group == "hero" and selected[name] != source_links):
            reject(kind, "source_type_link")
            continue
        (old_link,) = source_links
        other_names = old_reverse[old_link] - {name}
        if other_names and not (
            name.startswith("TownCannonTower") and other_names == {"TownCannonTowerDead"}
        ):
            reject(kind, "source_type_alias")
            continue
        target = dict(
            m_targetUnitFlags=111,
            m_timer=0,
            m_tag=pack(*key, 22),
            m_snapshotUnitLink=links[name],
            **dict(zip(OWNER_FIELDS, owner)),
            m_snapshotPoint=dict(zip("xyz", xyz))
        )
        if snap != {**target, "m_tag": pack(*key, 18), "m_snapshotUnitLink": old_link}:
            reject(kind, "independent_snapshot_disagrees")
            continue
        if not implicit and (group, 111, 0) not in spell_scopes:
            reject(kind, "no_native_spell_target_scope")
            continue
        check(
            1 <= r["m_sequence"] <= 2**32 and encode_physical(p, r, prev) == physical,
            "Source issue bytes or sequence differ",
        )
        ability = (
            None if implicit else {"m_abilLink": SYMBIOTE[1], "m_abilCmdIndex": 0, "m_abilCmdData": None}
        )
        out = {
            **strip(r),
            "m_data": {"TargetUnit": target},
            "m_abil": ability,
            "m_vector": None,
            "m_cmdFlags": IMPLICIT[1] if implicit else SPELL_FLAGS[1],
        }
        admitted[i] = out
        detail[kind + "/" + group + "/" + name] += 1
        delta.append(
            dict(ordinal=i, event=out, kind=kind, unit=name, source_enclosing_sha256=digest(physical))
        )
    check(
        len(all_rows) == 1614 and len(admitted) + rejects.total() == len(all_rows),
        "Incomplete issue partition",
    )
    return (
        admitted,
        delta,
        dict(
            source_implicit=class_counts["implicit"],
            source_explicit=class_counts["explicit"],
            source_symbiote_exact_births=spells.total(),
            accepted=dict(sorted(detail.items())),
            withheld=dict(sorted(rejects.items())),
        ),
    )


def join(parent, added, delta, out):
    p = target_protocol()
    raw = pinned(parent / "game-inputs.private.bin", 178571, PARENT)
    ledger = json.loads(pinned(parent / "ordinals.private.json", 339236, LEDGER))
    before = {}
    for (i, t, k), r in zip(ledger, p.decode_replay_game_events(raw), strict=True):
        check(i not in before and (t, k) == (r["_gameloop"], r["_eventid"]), "Parent ordinal/wire mismatch")
        before[i] = strip(r)
    check(not before.keys() & added.keys(), "Existing source ordinal")
    combined = {**before, **added}
    indices = sorted(combined)
    rows = [combined[i] for i in indices]
    packed = encode_game_events(rows, p)
    native = [native_row(row, rows[j - 1]["_gameloop"] if j else 0, p) for j, row in enumerate(rows)]
    check(
        native_encode(native) == packed
        and [f.event for f in iter_game_events(packed)] == native
        and [strip(r) for r in p.decode_replay_game_events(packed)] == rows
        and encode_game_events([combined[i] for i in indices if i in before], p) == raw
        and digest(packed[:701]) == HEAD65,
        "Current readers, writers or parent recovery disagree",
    )
    wires = {
        "game-inputs.private.bin": packed,
        "ordinals.private.json": json.dumps(
            [[i, combined[i]["_gameloop"], combined[i]["_eventid"]] for i in indices], separators=(",", ":")
        ).encode(),
        "additions.private.json": json.dumps(delta, separators=(",", ":")).encode(),
    }
    with TemporaryDirectory(dir=out.parent) as tmp:
        staged = Path(tmp) / "inputs"
        staged.mkdir()
        for name, data in wires.items():
            (staged / name).write_bytes(data)
        staged.rename(out)
    return dict(
        parent_rows=len(before),
        parent_sha256=PARENT,
        new_issues=len(added),
        projected_inputs=len(indices),
        omitted_inputs=104257 - len(indices),
        continuous_rows=33,
        continuous_loop=65,
        overlap=0,
        files={name: dict(bytes=len(data), sha256=digest(data)) for name, data in wires.items()},
    )


def generate(
    source, gate, final, stock, mechanics, curve, abathur_xml, parent, controls, extra, ninth, out, jobs
):
    check(not out.exists(), "Choose a fresh output directory")
    bindings = map_binding(gate, final, abathur_xml)
    files = [(controls / (h + ".StormReplay"), h, n, stock) for h, n in sorted(CONTROLS.items())]
    files.extend(
        (extra / (h + ".private.StormReplay"), h, n, stock)
        for h, n in sorted({**MORE, ABATHUR: 971815}.items())
    )
    files.append((ninth, NINTH, 1191738, stock))
    if jobs == 1:
        cases = list(map(target_case, files))
    else:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            cases = list(pool.map(target_case, files))
    links, witness, spell = references(cases)
    admitted, delta, source_stats = project(source, gate, mechanics, curve, links, cases)
    return dict(
        target_build=CURRENT,
        root_key=ROOT_KEY,
        source_sha256=SOURCE,
        target_package_sha256=FINAL_MAP,
        bindings=bindings,
        controls=[c["sha"] for c in cases],
        references=witness,
        current_symbiote_same_owner_target_cell_next_loop=spell,
        current_symbiote_target_roles={
            "/".join(map(str, k)): v
            for k, v in sorted(sum((c["spell_roles"] for c in cases), Counter()).items())
        },
        source=source_stats,
        game=join(parent, admitted, delta, out),
        sync_records=0,
        actual_target_lifetimes_and_execution_verified=False,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in (
        "source",
        "gate",
        "final",
        "stock",
        "mechanics",
        "curve",
        "abathur_xml",
        "parent",
        "controls",
        "extra",
        "ninth",
        "out",
    ):
        cli.add_argument(k, type=Path)
    cli.add_argument("--jobs", type=int, choices=(1, 2, 3, 4), default=1)
    print(json.dumps(generate(**vars(cli.parse_args())), indent=2))
