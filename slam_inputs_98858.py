"""Rebuild explicit TEN Slam attempts with independently identified current targets."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from check_slam_targets_98858 import verify as check_ability
from click_controls_98858 import LIBS, catalog_files
from encoders import encode_game_events
from hero_camera_lifetimes import timers
from literal_inputs_98785 import check, digest, native_row
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from sonya_slam_98785 import observe
from sonya_spear_98785 import SLAM
from target_clicks_98858 import CONTROL_RECEIPT, map_binding
from unit_issues_98785 import (OWNER_FIELDS, SOURCE, allowed, at, building_geometry, components, gather,
                              hero_geometry, lifetime_ends, MPQArchive, pack, parse_objects, read_member,
                              source_curve, terrain, town_lifetimes)

SNAPSHOTS = "20c9e6668e8fcb350a925481a43de750065de2fc132354d72948c209d9b340c7"


def emit(rows, directory):
    p = target_protocol()
    events = [row for _, row in rows]
    ledger = [[i, r["_gameloop"], 27] for i, r in rows]
    body = encode_game_events(events, p)
    frames = [native_row(r, events[j-1]["_gameloop"] if j else 0, p) for j, r in enumerate(events)]
    check(native_encode(frames) == body and [f.event for f in iter_game_events(body)] == frames and
          [strip(r) for r in p.decode_replay_game_events(body)] == events, "Target bytes differ")
    index = json.dumps(ledger, separators=(",", ":")).encode()
    directory.mkdir()
    (directory/"ordinals.private.json").write_bytes(index)
    (directory/"game-inputs.private.bin").write_bytes(body)
    return dict(rows=len(rows), game_bytes=len(body), game_sha256=digest(body), ledger_sha256=digest(index))


def generate(source, control, historical, stock, package, gate, curve, catalogs, snapshots, clicks, output):
    check(not output.exists(), "Use a fresh destination")
    ability = check_ability(source, control, historical, stock, package)
    xml = ET.fromstring(stock.read_bytes())
    ab = xml.find(f"CAbilEffectTarget[@id='{SLAM}']")
    filters = ab.find("TargetFilters").get("value")
    check(set(filters.split(";")[1].split(",")) == {"Player","Ally","Missile","Item","Stasis","Dead",
                                                     "Hidden","Invulnerable"}, "Different target restrictions")
    files = catalog_files(catalogs)
    mechanics = files[LIBS+"/mapmechanicslib.galaxy"]
    stock_curve = timers(files[LIBS+"/heroeslib.galaxy"], files[LIBS+"/gamelib.galaxy"])
    binding = map_binding(gate, package, mechanics, curve, stock_curve)
    check(digest(snapshots.read_bytes()) == SNAPSHOTS and digest(clicks.read_bytes()) == CONTROL_RECEIPT,
          "Different physical control receipt")
    targets = json.loads(snapshots.read_bytes())["targets"]
    controls = json.loads(clicks.read_bytes())["controls"]
    good, conflicts = Counter(), Counter()
    for c in controls:
        good.update(c["exact_ordinary_lives"])
        conflicts.update(c["different_ordinary_lives"])
    check(sum(c.get("stock_dragon_placement_births", {}).get("ordered_exact_frames", 0) == 170 for c in controls) == 5,
          "Incomplete native placement cohort")
    with closing(MPQArchive(gate)) as original, closing(MPQArchive(package)) as target:
        check(read_member(original, "t3SyncHeightMap") == read_member(target, "t3SyncHeightMap"),
              "Different target terrain")
        names = {u.unit_type for u in parse_objects(read_member(target, "Objects")) if allowed(u.unit_type)}
    original_rows, original = observe(source, SOURCE, 635140, 41810)
    p, tr, _, owners, rows, peers, old_links, reverse, selected, _ = gather(source, SOURCE, 635140, 41810)
    fixed = building_geometry(source, 41810, p, gate, mechanics, tr, names)
    ends = lifetime_ends(tr, fixed)
    heroes, cutoff = hero_geometry(source, 41810, p, gate, mechanics, tr, source_curve(curve))
    town_lifetimes(fixed, tr, ends, cutoff)
    plane = terrain(gate)
    branches = {"anchored": [], "recorded": []}
    classes = defaultdict(Counter)
    withheld = defaultdict(Counter)
    for i, row, _, _, _ in rows:
        if i not in original_rows:
            continue
        name, _, _ = original_rows[i]
        tick = row["_gameloop"]
        snap = row["m_data"]["TargetUnit"]
        key = components(snap["m_tag"], 18)
        if not (0 < tick < cutoff):
            withheld["outside_model"][name] += 1
            continue
        if key in fixed:
            expected_name, xyz, own = fixed[key]
            check(tick < ends.get(key, cutoff+1) and expected_name == name, "Fixed target identity differs")
            branch, kind = "anchored", "authored_xyz"
        elif key in heroes:
            expected_name, own, predicted, observed = heroes[key]
            life = at(predicted, tick)
            if expected_name != name or not life or not life[1] or life[0] >= tick or life != at(observed, tick):
                withheld["unverified_primary_life"][name] += 1
                continue
            if not good[name] or conflicts[name]:
                withheld["no_current_life_model_witness"][name] += 1
                continue
            xyz = tuple(snap["m_snapshotPoint"][k] for k in "xyz")
            other = {v for user, coordinates in peers[key, tick].items() if user != row["_userid"]["m_userId"]
                     for v in coordinates}
            if other and other != {xyz}:
                withheld["conflicting_same_loop_position"][name] += 1
                continue
            x, y, z = xyz
            if not (0 <= x < (plane.width-1)*4096 and 0 <= y < (plane.height-1)*4096):
                withheld["outside_candidate_terrain"][name] += 1
                continue
            branch, kind = ("anchored", "same_loop_peer_xyz") if other else ("recorded", "source_snapshot_xyz")
            if plane.sample(x, y) != (z, 0):
                withheld["terrain_height_not_corroborated"][name] += 1
                continue
        else:
            withheld["target_instance_not_projected"][name] += 1
            continue
        ref = targets.get(name)
        if not ref or not ref["roles"].get("updates") or not ref["roles"].get("explicit_flags111_timer0"):
            withheld["current_typed_snapshot_not_witnessed"][name] += 1
            continue
        check(len(old_links[name]) == 1, "Nonunique source snapshot link")
        old, = old_links[name]
        check(reverse[old] == {name} and (key not in heroes or selected[name] == {old}), "Source type alias")
        owner, status = owners.lookup(snap["m_tag"], tick, 18)
        expected = dict(m_targetUnitFlags=111, m_timer=0, m_tag=pack(*key, 18), m_snapshotUnitLink=old,
                        **dict(zip(OWNER_FIELDS, own)), m_snapshotPoint=dict(zip("xyz", xyz)))
        check(owner == own and status in ("alive", "revived") and snap == expected, "Source snapshot differs")
        current = {**expected, "m_tag": pack(*key, 22), "m_snapshotUnitLink": ref["link"]}
        converted = {**strip(row), "m_cmdFlags": 1048832, "m_vector": None, "m_data": {"TargetUnit": current}}
        branches[branch].append((i, converted))
        classes[kind][name] += 1
    result = {}
    with TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp)/"slam"
        stage.mkdir()
        for name, items in branches.items():
            result[name] = emit(items, stage/name)
        classified = sum(len(v) for v in branches.values()) + sum(sum(c.values()) for c in withheld.values())
        check(classified == len(original_rows) == 164 and sum(original["rejected"].values()) == 18,
              "Incomplete attribution")
        stage.rename(output)
    return dict(build=98858, map=binding["map_sha256"], explicit_source_orders=182,
                original_target_lifetime_or_owner_unverified=18, source_target_classes=original["target_types"],
                files=result, projected_positions=dict(classes), withheld=dict(withheld), target_filter=filters,
                native_slam_target_classes=ability["current"]["target_types"], snapshot_witness_sha256=SNAPSHOTS,
                click_and_life_witness_sha256=CONTROL_RECEIPT, target_sync_records_derived=0,
                target_unit_actual_position_health_visibility_or_success_proven=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("source","control","historical","stock","package","gate","curve","catalogs","snapshots","clicks","output"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--report", type=Path, required=True)
    args = vars(cli.parse_args())
    report = args.pop("report")
    report.write_text(json.dumps(generate(**args), indent=2) + "\n", encoding="utf-8")
