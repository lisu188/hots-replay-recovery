"""Rebuild Sonya's explicit Ancient Spear point inputs from 41810 into the 98785 wire grammar."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_extended_spikes_map import HISTORICAL
from encoders import encode_game_events, encode_tracker_events
from initial_talent_tracker import history
from literal_inputs_98785 import CURRENT, ROOT_KEY, check, digest, native_row, pinned
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol

COHORT = "e0531fcda8f4995d69ffd546f260e82106ea646c6991cc659bd66b4e5a0295ab"
NATIVE = "0ef4a186b74a127ad278612773af6abde0de018942d02d86f096bd69b9f321c1"
CATALOG = "1e4bc827d905d70772f6e3cd06707b147fa2e8349e94ae9c659b6aa91a79444f"
MAP = "7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79"
LEDGER = "26a4a05f20258e071ed58ac25ba4378011584744dd702d041bea18aa65ed9f2c"
SPEAR, SLAM, LEAP = "BarbarianAncientSpear", "BarbarianSeismicSlam", "BarbarianLeap"
WRATH = "BarbarianWrathoftheBerserker"
LEAP_AWARD, WRATH_AWARD = "BarbarianHeroicAbilityLeap", "BarbarianHeroicAbilityWrathoftheBerserker"
PROFILE = {
    41810: (148, None, 31, 0x200100),
    98348: (260, 257, 26, 0x100100),
    98785: (258, 255, 26, 0x100100),
    98858: (258, 255, 26, 0x100100),
}
WELL_98858 = "3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e"
ROOT_98858 = "38e51a5494abb1b49d61d36343cf9ec3"


def catalog(historical, stock, package, target_build=CURRENT):
    roster = json.loads(pinned(historical, 417280, HISTORICAL))
    (hero,) = (r for r in roster if r["id"] == "Barbarian")
    abilities = {r["id"]: r for r in hero["abilities"]["Barbarian"]}
    check(
        set(abilities) == {SPEAR, SLAM, LEAP, WRATH, "BarbarianFury", "BarbarianWhirlwind"}
        and abilities[SPEAR]["shortcut"] == "Q"
        and abilities[SPEAR]["cooldown"] == 13
        and "first enemy hit" in abilities[SPEAR]["description"]
        and "target enemy" in abilities[SLAM]["description"],
        "Unexpected historical card",
    )
    root = ET.fromstring(pinned(stock, 157999, CATALOG))
    actor = root.find("CUnit[@id='HeroBarbarian']")
    links = {a.get("Link") for a in actor.findall("AbilArray")}
    typed = {a.get("id") for a in root.findall("CAbilEffectTarget")}
    check(typed == links & typed == {SPEAR, SLAM, LEAP}, "Unknown hero-specific target ability")
    for link in links - typed:
        check(root.find(f"CAbilEffectInstant[@id='{link}']") is not None, "Unknown instant command")
    for link, slot in ((SPEAR, "Ability1"), (SLAM, "Ability2"), (LEAP, "Heroic")):
        check(
            actor.find(f"CardLayouts/LayoutButtons[@AbilCmd='{link},Execute'][@Slot='{slot}']") is not None,
            "Unexpected command card",
        )
    first = SPEAR + "InitialPersistent"
    missile = SPEAR + "LaunchMissile"
    check(
        root.find(f"CAbilEffectTarget[@id='{SPEAR}']/Effect").get("value") == first
        and root.find(f"CAbilEffectTarget[@id='{SPEAR}']/Cost/Cooldown").get("TimeUse") == "13"
        and root.find(f"CEffectCreatePersistent[@id='{first}']/PeriodicEffectArray").get("value") == missile
        and root.find(f"CEffectLaunchMissile[@id='{missile}']/ImpactLocation").get("Value") == "TargetPoint"
        and root.find(f"CAbilEffectTarget[@id='{SLAM}']/Effect").get("value") == SLAM + "Set"
        and root.find(f"CEffectSet[@id='{SLAM}Set']/EffectArray").get("value") == SLAM + "Damage"
        and root.find(f"CEffectDamage[@id='{SLAM}Damage']/ImpactLocation").get("Value") == "TargetUnit"
        and root.find("CEffectSwitch[@id='BarbarianLeapDistanceSwitch']/TargetLocationType").get("value")
        == "Point"
        and root.find(f"CAbilEffectTarget[@id='{LEAP}']/CmdButtonArray").get("Requirements")
        == "Ultimate1Unlocked"
        and root.find(f"CAbilEffectInstant[@id='{WRATH}']/CmdButtonArray").get("Requirements")
        == "Ultimate2Unlocked",
        "Different projectile, primary target or heroic gate",
    )
    map_size, map_digest = {CURRENT:(2226033, MAP), 98858:(2240899, WELL_98858)}[target_build]
    pinned(package, map_size, map_digest)
    examined = links | {"HeroBarbarian", first, missile, SLAM + "Set", SLAM + "Damage"}
    geom = {
        "MapInfo": "ce391782dbafe292da064b6c33963f43e99d479551d14a67bf1a4ade12953d1b",
        "t3SyncHeightMap": "1e40648f6489f131dfac23717ae530fa32ca6858975e401c9f480df28b166c5f",
    }
    with closing(MPQArchive(package)) as archive:
        check(all(digest(read_member(archive, k)) == h for k, h in geom.items()), "Different landscape")
        for name in read_member(archive, "(listfile)").decode("ascii").splitlines():
            if name.lower().startswith("base.stormdata\\gamedata\\") and name.lower().endswith(".xml"):
                check(
                    not any(r.get("id") in examined for r in ET.fromstring(read_member(archive, name))),
                    "Map overrides a checked ability or unit",
                )
        check(SPEAR.encode() not in read_member(archive, "MapScript.galaxy"), "Map script modifies spear")
    return dict(
        historical_catalog=HISTORICAL,
        native_catalog=CATALOG,
        terrain=geom,
        targeting_abilities=sorted(typed),
        spear_cooldown_seconds=13,
    )


def normalize(row):
    return {k: v for k, v in row.items() if k != "_bits"}


def verify_frame(protocol, encoder, row, previous, frame):
    check(
        encoder([dict(normalize(row), _gameloop=row["_gameloop"] - previous)], protocol) == frame,
        "A physical frame differs",
    )


def scan(case):
    path, build, size, fingerprint = case
    pinned(path, size, fingerprint)
    p = load_protocol(41810) if build == 41810 else target_protocol()
    link, alternate, generic, flags = PROFILE[build]
    with closing(MPQArchive(path)) as arc:
        h = p.decode_replay_header(arc.header["user_data_header"]["content"])
        check(
            (h["m_version"]["m_build"], h["m_version"]["m_baseBuild"], h["m_dataBuildNum"]) == (build,) * 3
            and (build not in (CURRENT, 98858) or h["m_ngdpRootKey"]["m_data"].hex() ==
                 {CURRENT:ROOT_KEY, 98858:ROOT_98858}[build]),
            "Build/root differs",
        )
        lobby = p.decode_replay_initdata(read_member(arc, "replay.initData"))["m_syncLobbyState"][
            "m_lobbyState"
        ]["m_slots"]
        track, game = (read_member(arc, k) for k in ("replay.tracker.events", "replay.game.events"))
    events = list(p.decode_replay_tracker_events(track))
    setup, heroes, _ = history(events)
    actors = {u: pl for u, (_, pl) in setup.items() if heroes.get(pl, (0, None))[1] == "HeroBarbarian"}
    changes = timeline(events)
    hero_owners = {state[2] for seq in changes.values() for state in seq if state[1] == "HeroBarbarian"}
    focus = {u: pl for u, (_, pl) in setup.items() if pl in hero_owners}
    held = {u: set() for u in focus}
    awards = {}
    offset = previous = 0
    for r in events:
        n, rest = divmod(r["_bits"], 8)
        check(n > 0 and not rest, "Bad tracker boundary")
        k = r["_eventid"]
        if k == 9 and r["m_userId"] in actors:
            s = lobby[r["m_slotId"]]
            check(
                (s["m_hero"], s["m_userId"], s["m_control"], s["m_observe"])
                == (b"Barbarian", r["m_userId"], 2, 0),
                "Different primary controlled hero",
            )
        if r.get("m_eventName") == b"TalentChosen":
            vals = {
                v["m_key"]: v["m_value"] for name in ("m_stringData", "m_intData") for v in r[name] or []
            }
            award = vals[b"PurchaseName"].decode()
            if vals[b"PlayerID"] in actors.values() and award in (LEAP_AWARD, WRATH_AWARD):
                check(vals[b"PlayerID"] not in awards, "Two heroics")
                awards[vals[b"PlayerID"]] = r["_gameloop"], award
                verify_frame(p, encode_tracker_events, r, previous, track[offset : offset + n])
        if (
            "m_unitTagIndex" in r
            and changes.get((r["m_unitTagIndex"], r["m_unitTagRecycle"]), [(0, None)])[0][1]
            == "HeroBarbarian"
        ):
            verify_frame(p, encode_tracker_events, r, previous, track[offset : offset + n])
        offset += n
        previous = r["_gameloop"]
    check(
        offset == len(track) and set(awards) == set(actors.values()), "Incomplete tracker or heroic choice"
    )
    offset = previous = 0
    returned = []
    primary = Counter()
    point_links = set()
    other_users_generic = set()
    unit_links = Counter()
    clone_issues = Counter()
    times = []
    for i, r in enumerate(p.decode_replay_game_events(game)):
        n, rest = divmod(r["_bits"], 8)
        check(n > 0 and not rest, "Bad game boundary")
        user = r["_userid"]["m_userId"]
        tick = r["_gameloop"]
        k = r["_eventid"]
        frame = game[offset : offset + n]
        if user in focus and k == 29:
            raise ValueError("Unmodeled control-group action")
        if user in focus and k == 28:
            check(r["m_controlGroupId"] == 10, "Unexpected selection bank")
            delta = r["m_delta"]
            held[user] = set(remove_items(sorted(held[user]), delta["m_removeMask"])) | set(
                delta["m_addUnitTags"]
            )
            verify_frame(p, encode_game_events, r, previous, frame)
        if k == 27 and r["m_abil"] is not None:
            code = r["m_abil"]["m_abilLink"]
            (shape,) = r["m_data"]
            if user in actors and shape == "TargetUnit":
                unit_links[code] += 1
            if user in actors and shape == "TargetPoint":
                point_links.add(code)
            if user not in focus and code == generic and shape == "TargetPoint":
                other_users_generic.add(user)
            if code == link or (alternate is not None and code == alternate):
                check(
                    user in focus
                    and shape == "TargetPoint"
                    and r["m_abil"]["m_abilCmdIndex"] == 0
                    and r["m_abil"]["m_abilCmdData"] is None
                    and all(r.get(key) is None for key in ("m_vector", "m_otherUnit", "m_unitGroup"))
                    and r["m_sequence"] is not None,
                    "Unexpected owner, target variant, flags or sidecar",
                )
                check(len(held[user]) == 1, "Ambiguous selected issuer")
                (tag,) = held[user]
                state = at(changes.get(divmod(tag, 1 << (18 if build == 41810 else 22)), []), tick)
                check(
                    state and state[0] < tick and state[1:] == ("HeroBarbarian", focus[user], True),
                    "Selected actor differs or is outside its live generation",
                )
                verify_frame(p, encode_game_events, r, previous, frame)
                if build != 41810:
                    check(
                        native_encode([native_row(normalize(r), previous, p)]) == frame,
                        "Native frame differs",
                    )
                if user in actors:
                    gate, heroic = awards[actors[user]]
                    check(r["m_cmdFlags"] == flags, "Different primary actor issue flags")
                    check(
                        tick != gate and (code == link or (tick > gate and heroic == LEAP_AWARD)),
                        "Point link crosses heroic gate",
                    )
                    primary[
                        ("spear" if code == link else "leap") + ("_pre" if tick < gate else "_post")
                    ] += 1
                    if code == link:
                        times.append(tick)
                        if fingerprint == SOURCE:
                            returned.append((i, normalize(r)))
                else:
                    check(
                        heroes[focus[user]][1] == "HeroAbathur"
                        and code == link
                        and build == 98348
                        and r["m_cmdFlags"] == 0x2100100,
                        "Unexpected clone ability or control flags",
                    )
                    clone_issues[tag] += 1
        offset += n
        previous = tick
    check(
        offset == len(game) and point_links <= {link, alternate, generic},
        "Game framing or owned point scope differs",
    )
    if actors:
        check(primary["spear_pre"] > 0 and primary["spear_post"] > 0, "No before/after basic-skill anchor")
    info = dict(
        sha256=fingerprint,
        bytes=size,
        build=build,
        primary_sonyas=len(actors),
        heroic_choices=sorted(awards.values()),
        primary_point_issues=dict(sorted(primary.items())),
        primary_typed_unit_links=dict(sorted(unit_links.items())),
        clone_basic_issues=sum(clone_issues.values()),
        clone_sonya_generations=len(clone_issues),
        different_users_with_common_point_order=len(other_users_generic),
        minimum_basic_issue_spacing=min((y - x for x, y in zip(times, times[1:])), default=None),
    )
    return info, returned


def run(cases, historical, stock, package, parent, output, workers):
    check(not output.exists() and workers >= 1, "Choose fresh output and positive worker count")
    route = catalog(historical, stock, package)
    identity = sorted((build, size, h) for _, build, size, h in cases)
    check(
        len(set(identity)) == len(identity) == 44
        and digest(json.dumps(identity, separators=(",", ":")).encode()) == COHORT,
        "Physical cohort differs",
    )
    with ProcessPoolExecutor(workers) as pool:
        results = list(pool.map(scan, cases))
    reports = sorted((r for r, _ in results), key=lambda r: (r["build"], r["sha256"]))
    source, native = (next(r for r in reports if r["sha256"] == h) for h in (SOURCE, NATIVE))
    check(
        source["primary_point_issues"] == {"spear_pre": 16, "spear_post": 42}
        and native["primary_point_issues"] == {"spear_pre": 11, "spear_post": 21, "leap_post": 7}
        and source["primary_typed_unit_links"] == native["primary_typed_unit_links"] == {261: 182}
        and sum(r["clone_basic_issues"] for r in reports) == 4
        and sum(r["clone_sonya_generations"] for r in reports) == 2,
        "Different card or clone control",
    )
    for build in PROFILE:
        check(
            sum(r["different_users_with_common_point_order"] for r in reports if r["build"] == build) > 0,
            "Shared ordinary point command not independently witnessed",
        )
    parent_data = pinned(parent, 349123, LEDGER)
    reserved = {v[0] for v in json.loads(parent_data)}
    original = sorted(pair for _, rows in results for pair in rows)
    check(
        len(reserved) == 21237 and len(original) == 58 and all(i not in reserved for i, _ in original),
        "Parent overlap",
    )
    target = target_protocol()
    projected = [
        dict(r, m_abil={**r["m_abil"], "m_abilLink": 258}, m_cmdFlags=0x100100, m_vector=None)
        for _, r in original
    ]
    raw = encode_game_events(projected, target)
    index = json.dumps([[i, r["_gameloop"], 27] for i, r in original], separators=(",", ":")).encode()
    frames = [
        native_row(r, projected[j - 1]["_gameloop"] if j else 0, target) for j, r in enumerate(projected)
    ]
    check(
        native_encode(frames) == raw
        and [x.event for x in iter_game_events(raw)] == frames
        and [normalize(r) for r in target.decode_replay_game_events(raw)] == projected,
        "Output wire differs",
    )
    with TemporaryDirectory(dir=output.parent) as tmp:
        d = Path(tmp) / "sparse"
        d.mkdir()
        (d / "game-inputs.private.bin").write_bytes(raw)
        (d / "ordinals.private.json").write_bytes(index)
        d.rename(output)
    return dict(
        target_build=CURRENT,
        root_key=ROOT_KEY,
        map_sha256=MAP,
        source_sha256=SOURCE,
        route=route,
        cohort_sha256=COHORT,
        physical_archives=reports,
        parent_ledger_sha256=LEDGER,
        sparse_rows=len(projected),
        game_bytes=len(raw),
        game_sha256=digest(raw),
        ledger_bytes=len(index),
        ledger_sha256=digest(index),
        verified_target_sync_records=0,
        live_target_simulation_verified=False,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cases", "historical", "stock", "package", "parent", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--workers", type=int, default=3)
    args = vars(parser.parse_args())
    args["cases"] = [(Path(f), b, n, h) for f, b, n, h in json.loads(args["cases"].read_bytes())]
    print(json.dumps(run(**args), indent=2))
