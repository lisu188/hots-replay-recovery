"""Separate physical Mount, Dismount and Hearthstone attempts, including the continuous-mode split."""
from argparse import ArgumentParser
from bisect import bisect_right
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from math import dist
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical, iter_frames
from well_resources_98785 import WELLS

BASE = (251024, "b1757a08bd81ddc9ac0b1e882a328be940bc69a7061bcc4213950f22019aa098")
LEDGER = (410652, "bff0f9290776b4e29adfeebbbfbbfff8d9aac35aec9d4edf4a81e8163ae6c978")
CASES = {
    SOURCE: 41810,
    "a6c7c6232f19b9b264ef39bf36b4ce7dfcad56e59c470731b53c28700b9d2603": 41810,
    "68b02ec053e9507adc74d79d80a93303cacdc18c35185db4f0023dfc7f92d67f": 42178,
    "1b23baea5a8297ec0c477af7fa11273aff2c98d0587b778a8d5d7d52c4a0e483": 65006,
    "dbf6a4586c36ec0f2d123a0cb77e5e8e715371314740fe8353e6c4b8ef3ef92e": 66488,
    "f74d52fbb13044b006c6d523972d4ef1129c3ba9725373a90b6b35db3a51f7b1": 68509,
    "24227a6540853e7b2ec21a1b5bcf22708fb4d8aeeb0f0d5ed87ef2a03454e27a": 98858,
    "61eb4dbe95e4593a77f722e479c6bc015f6d0ec625b2329c088e1f559e4e996a": 98858,
    "ad75b0a30e029c9b3c25a9bb3f89ac2a2ed6a9144ea0c5e3587475fc68ae2868": 98858,
    "95e82736b508c35a9eaa9c379b02b2274d94182ddfb3211b2310023c14436cf5": 98858,
    "efae33cc2b3e66afc3cff542c37613a80b6e6380a9a8ba5f19ca137c5a8e3892": 98858,
}
ROLES = ("Dismount", "Mount", "Hearthstone")
HISTORICAL = dict(zip(ROLES, (347, 348, 391)))
MIDDLE = dict(zip(ROLES, (112, 113, 119)))
CURRENT = dict(zip(ROLES, (110, 111, 115)))


def scan(pair):
    key, path = pair
    build = CASES[key]
    early = build in (41810, 42178)
    modern = build == 98858
    links = HISTORICAL if early else CURRENT if modern else MIDDLE
    role = {v: k for k, v in links.items()}
    check(digest(path.read_bytes()) == key, "Replay fingerprint")
    p = target_protocol() if modern else load_protocol(build)
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = head["m_version"]
        check([v["m_build"], v["m_baseBuild"], head["m_dataBuildNum"]] == [build]*3 and
              (not modern or head["m_ngdpRootKey"]["m_data"].hex() == ROOT), "Client identity")
        tracker = list(p.decode_replay_tracker_events(read_member(arc, "replay.tracker.events")))
        raw = read_member(arc, "replay.game.events")
    states = timeline(tracker)
    owners = {r["m_userId"]:r["m_playerId"] for r in tracker if r["_eventid"] == 9}
    births = defaultdict(set)
    for r in tracker:
        if r["_eventid"] == 1 and r["m_unitTypeName"].startswith(b"Hero") and r["_gameloop"] < 96:
            births[r["m_controlPlayerId"]].add((r["m_x"], r["m_y"]))
    selected, cameras = defaultdict(set), defaultdict(list)
    previous, explicit, records = {}, {}, []
    group_users = set()
    counts, flags, transitions, repeats = Counter(), defaultdict(Counter), Counter(), Counter()
    for i, (row, prior, frame) in enumerate(iter_frames(p, raw)):
        u, t, kind = row["_userid"]["m_userId"], row["_gameloop"], row["_eventid"]
        if row["_event"].endswith(".SCameraUpdateEvent") and row["m_target"]:
            x, y = row["m_target"]["x"], row["m_target"]["y"]
            cameras[u].append((t, x/256, y/256))
        if kind == 29:
            group_users.add(u)
        if kind == 28 and row["m_controlGroupId"] == 10:
            delta = row["m_delta"]
            selected[u] = set(remove_items(sorted(selected[u]), delta["m_removeMask"])) | set(delta["m_addUnitTags"])
        if kind == 103 and row["m_state"] and previous.get(u) in role:
            repeats[role[previous[u]],row["m_state"]] += 1
        if kind != 27:
            continue
        ability = row["m_abil"]
        link = (ability or {}).get("m_abilLink")
        previous[u] = link
        if not link:
            continue
        prev = explicit.get(u)
        explicit[u] = link
        if link not in role:
            continue
        a = role[link]
        if a == "Dismount" and prev == links["Mount"]:
            transitions["mount_then_dismount"] += 1
        check(ability == dict(m_abilLink=link, m_abilCmdIndex=0, m_abilCmdData=None)
              and row["m_data"] == {"None":None} and row["m_otherUnit"] is None
              and row["m_unitGroup"] is None and row.get("m_vector") is None
              and encode_physical(p, row, prior) == frame, "Physical command shape")
        if modern:
            check(native_encode([native_row(row, prior, p)]) == frame, "Target frame")
        if key == SOURCE:
            check(u not in group_users and type(row["m_sequence"]) is int and 1 <= row["m_sequence"] <= 2**32,
                  "Source group or sequence")
        flag = row["m_cmdFlags"]
        bit = 20 if early else 19
        check(bool(flag & (1<<bit)) == (build <= 66488 or a == "Dismount"), "Unexpected continuous bit")
        counts[a] += 1
        flags[a][flag] += 1
        owner = owners[u]
        tag = divmod(next(iter(selected[u]),0), 1 << (18 if early else 22))
        state = at(states.get(tag,()), t)
        valid = len(selected[u]) == 1 and state and state[0] < t and state[1].startswith("Hero") and state[2:] == (owner,True)
        check(valid, f"Hero selection {build} {i}")
        records.append((i, strip(row), a, state[1]))
    jumps = Counter()
    for i, r, a, name in records:
        u, t = r["_userid"]["m_userId"], r["_gameloop"]
        homes = births[owners[u]]
        if len(homes) != 1:
            continue
        home, = homes
        camera = cameras[u]
        j = bisect_right(camera, (t+87, float("inf")))
        while j and j < len(camera) and camera[j][0] <= t+105:
            if dist(camera[j-1][1:], home) > 25 and dist(camera[j][1:], home) < 10:
                jumps[a] += 1
                break
            j += 1
    summary = dict(build=build, counts=counts, flags=dict(flags), camera_returns=jumps,
                   transitions=transitions, state2={a: repeats[a,2] for a in ROLES},
                   state1={a: repeats[a,1] for a in ROLES})
    return key, summary, records if key == SOURCE else []


def catalog(abilities, units, wells):
    ag = ET.fromstring(pinned(abilities, 55071, "d46f3eb576f9672c4c7722e95d136b5327ea4745941299a54507f1a2175dc049"))
    ug = ET.fromstring(pinned(units, 188555, "e313828c13bf3b053abd3d58e5d78da72b111202977f0873617eefbfadc61bd5"))
    order = [e.get("id") for e in ag if e.tag.startswith("CAbil") and e.get("id")]
    default = "CAbilEffectInstant[@default='1']/CmdButtonArray[@index='Execute']/Flags[@index='Continuous']"
    check(ag.find(default).get("value") == "1", "Instant default changed")
    for action, slot, seconds in zip(ROLES, ("Mount","Mount","Hearth"), (None,"1","6")):
        path = f"CUnit[@id='StormHeroMounted']/CardLayouts/LayoutButtons[@Slot='{slot}'][@AbilCmd='{action},Execute']"
        check(ug.find(path) is not None, "Current card changed")
        ability = ag.find(f"CAbilEffectInstant[@id='{action}']")
        override = ability.find("CmdButtonArray[@index='Execute']/Flags[@index='Continuous']")
        check((override is None if action == "Dismount" else override.get("value") == "0") and
              order.index(action)-order.index("Mount") == CURRENT[action]-CURRENT["Mount"], "Button or spacing")
        if seconds:
            check(ability.find("CastIntroTime").get("value") == seconds, "Cast time")
    pinned(wells, 2240899, WELLS)
    with closing(MPQArchive(wells)) as arc:
        for name in read_member(arc, "(listfile)").decode().splitlines():
            if name.lower().startswith("base.stormdata\\gamedata\\") and name.lower().endswith(".xml"):
                for node in ET.fromstring(read_member(arc,name)):
                    check(not (node.tag.startswith("CAbil") and node.get("id") in ROLES)
                          and node.get("id") != "StormHeroMounted", "Map-local override")


def produce(results, parent, output):
    observed = {key:summary for key,summary,rows in results}
    check(set(observed) == set(CASES) and len(results) == len(CASES), "Wrong reference set")
    controls = [r for r in observed.values() if r["build"] == 98858]
    for r in observed.values():
        check(set(r["camera_returns"]) <= {"Hearthstone"} and not any(r["state1"].values()),
              "Competing return or prior descriptor bit")
    for version in set(CASES.values()):
        group = [r for r in observed.values() if r["build"] == version]
        check(sum(r["camera_returns"].get("Hearthstone",0) for r in group) > 0, "Missing return witness")
        if version != 66488:
            check(sum(r["transitions"].get("mount_then_dismount",0) for r in group) > 0, "Missing pair")
    check(observed[SOURCE]["counts"] == {"Dismount":1, "Mount":167, "Hearthstone":29}
          and observed[SOURCE]["state2"] == {"Dismount":0, "Mount":55, "Hearthstone":7}, "TEN coverage")
    pinned(parent/"game-inputs.private.bin", *BASE)
    occupied = {i for i,t,k in json.loads(pinned(parent/"ordinals.private.json", *LEDGER))}
    rows, led = [], []
    for key, summary, records in results:
        if key != SOURCE:
            continue
        for ordinal, source, role, actor in records:
            check(ordinal not in occupied and source["m_cmdFlags"] == 0x100100, "Prior coverage or source flags")
            flags, = {delete_zero_bit(source["m_cmdFlags"], b) for b in range(9,15)}
            if role in ("Mount", "Hearthstone"):
                flags &= ~(1<<19)
            check(sum(r["flags"].get(role,{}).get(flags,0) > 0 for r in controls) >= 2,
                  "Two physical controls required for the exact mode")
            rows.append({**source, "m_abil":{**source["m_abil"], "m_abilLink":CURRENT[role]},
                         "m_cmdFlags":flags, "m_vector":None})
            led.append([ordinal, source["_gameloop"], 27])
    p = target_protocol()
    wire = encode_game_events(rows,p)
    native = [native_row(r, rows[j-1]["_gameloop"] if j else 0, p) for j,r in enumerate(rows)]
    check(len(rows) == 197 and [strip(r) for r in p.decode_replay_game_events(wire)] == rows and
          native_encode(native) == wire and [f.event for f in iter_game_events(wire)] == native,
          "Detached command check")
    ledger = json.dumps(led,separators=(",",":")).encode()
    report = dict(root=ROOT, source_links=HISTORICAL, current_links=CURRENT,
                  recordings=observed, inputs=len(rows), bytes=len(wire), wire_sha256=digest(wire),
                  ledger_sha256=digest(ledger), ledger_bytes=len(ledger), cast_outcomes_verified=False,
                  original_manager_starts_inferred=0, playback_verified=False)
    output.mkdir()
    (output/"game-inputs.private.bin").write_bytes(wire)
    (output/"ordinals.private.json").write_bytes(ledger)
    (output/"receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n", encoding="utf-8")
    print(len(rows), len(wire), digest(wire))


if __name__ == "__main__":
    parser = ArgumentParser()
    for name in ("abilities","units","wells","parent","output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("replays", type=Path, nargs="+")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    catalog(args.abilities, args.units, args.wells)
    files = {digest(path.read_bytes()):path for path in args.replays}
    check(len(files) == len(args.replays) and set(files) == set(CASES), "Wrong input set")
    with ProcessPoolExecutor(args.workers) as pool:
        result = list(pool.map(scan, [(k, files[k]) for k in CASES]))
    produce(result, args.parent, args.output)
