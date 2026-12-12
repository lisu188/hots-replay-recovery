"""Preserve original tower clicks strictly between a type change and retirement."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import delta_rows
from click_controls_98858 import LIBS, STOCK, catalog_files
from click_extension_98858 import BASE, INDEX
from command_snapshot_owners import OwnerHistory
from dragon_startup_births import predict
from encoders import encode_game_events
from hero_camera_lifetimes import timers
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import FIELDS, target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical
from target_clicks_98858 import map_binding
from unit_click_inputs import ID, clicks

CONTROLS = {
    "4dc5914f8f6ee3d8a2d12617aeac7430e01932442c29ce49731bf94eddce4afd": 1306615,
    "a5a1ea962634a363637ca4188646f4f749a548221b20b337e68abdea536eba2c": 943736,
    "e4ea38615186e82141a1baebee46f3cf27d6613f385754ae24483b74eb0b9ca8": 1835015,
}
LEVELS = {b"TownCannonTowerL2",b"TownCannonTowerL3"}
TRANSFORM = b"TownCannonTowerDead"


def placement(package,mechanics,count):
    with closing(MPQArchive(package)) as arc:
        parts = [read_member(arc,n) for n in ("Objects","Regions","MapScript.galaxy")]
    rows,_ = predict(*parts,mechanics.read_bytes())
    check(len(rows) == count, "Placement inventory")
    return rows


def interval(events,tick):
    if [r["_eventid"] for r in events] != [1,4,2]:
        return None
    birth,changed,end = events
    name = birth["m_unitTypeName"]
    owner = birth["m_controlPlayerId"]
    if (birth["_gameloop"] != 0 or name not in LEVELS or changed["m_unitTypeName"] != TRANSFORM
            or not 0 < changed["_gameloop"] < tick < end["_gameloop"]
            or owner != birth["m_upkeepPlayerId"] or owner not in (11,12)):
        return None
    return name.decode(),owner


def inspect(path,placed,modern):
    h = digest(path.read_bytes())
    p = target_protocol() if modern else load_protocol(41810)
    build,bits = (98858,22) if modern else (41810,18)
    if modern:
        check(h in CONTROLS, "Unexpected tower control")
        pinned(path,CONTROLS[h],h)
    else:
        pinned(path,635140,SOURCE)
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = head["m_version"]
        check((v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"]) == (build,)*3, "Replay build")
        if modern:
            details = p.decode_replay_details(read_member(arc,"replay.details"))
            check(head["m_ngdpRootKey"]["m_data"].hex() == ROOT and
                  details["m_cacheHandles"][-1][8:].hex() == STOCK, "Control map or root")
        raw = read_member(arc,"replay.game.events")
        tracker = list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    check(modern or digest(raw) == SOURCE_GAME_SHA256, "Different TEN member")
    histories = defaultdict(list)
    for r in tracker:
        if r["_eventid"] in (1,2,3,4,6,12):
            histories[r["m_unitTagIndex"],r["m_unitTagRecycle"]].append(r)
    for rank,prediction in enumerate(placed):
        check((prediction["m_unitTagIndex"],prediction["m_unitTagRecycle"]) == (rank,1), "Opening rank")
        start = histories[rank,1][0]
        check(start["_gameloop"] == 0 and start["_eventid"] == 1 and
              all(start[field] == prediction[field] for field in FIELDS), "Opening identity mismatch")
    owners = OwnerHistory(tracker)
    hits,roles = {},Counter()
    for i,prev,r,frame in clicks(p,raw):
        word,t = r["m_unitTag"],r["_gameloop"]
        rank,gen = divmod(word,1 << bits)
        if rank >= len(placed) or gen != 1:
            continue
        role = interval(histories[rank,gen],t)
        if not role:
            continue
        name,owner = role
        check(owners.lookup(word,t,bits) == ((owner,owner),"alive"), "No longer in original allocation")
        check(encode_physical(p,r,prev) == frame, "Click frame")
        if modern:
            check(native_encode([native_row(strip(r),prev,p)]) == frame, "Physical control frame")
        hits[i] = dict(strip(r),m_unitTag=(rank << 22) | gen)
        roles[f"{name}/{owner}"] += 1
    return hits,roles,dict(game_sha256=digest(raw),placement_births=len(placed),clicks=roles)


def project(source,gate,wells,curve,catalogs,baseline,stock,controls,output):
    check(not output.exists(), "Use a fresh destination")
    files = catalog_files(catalogs)
    lib = files[LIBS+"/mapmechanicslib.galaxy"]
    timer = timers(files[LIBS+"/heroeslib.galaxy"],files[LIBS+"/gamelib.galaxy"])
    binding = map_binding(gate,wells,lib,curve,timer)
    pinned(stock,2228175,STOCK)
    placed = placement(stock,lib,170)
    cases,proof = {},Counter()
    for path in controls:
        h = digest(path.read_bytes())
        check(h not in cases, "Repeated control")
        _,roles,cases[h] = inspect(path,placed,True)
        proof.update(roles)
    check(cases.keys() == CONTROLS.keys(), "Missing control")
    hits,roles,_ = inspect(source,placement(wells,lib,172),False)
    p = target_protocol()
    parent = read_parent(baseline,BASE,INDEX,p)
    check(len(parent) == 26365 and hits.keys().isdisjoint(parent), "Parent overlap")
    check(len(hits) == 24 and roles.keys() <= proof.keys(), "Unsupported tower type or owner")
    rows = list(hits.values())
    data = encode_game_events(rows,p)
    native = delta_rows(rows,p)
    check(native_encode(native) == data and [f.event for f in iter_game_events(data)] == native and
          [strip(r) for r in p.decode_replay_game_events(data)] == rows, "Click encodings differ")
    index = json.dumps([[i,r["_gameloop"],ID] for i,r in hits.items()],separators=(",",":")).encode()
    report = dict(source=SOURCE,baseline=len(parent),build=98858,root=ROOT,map_sha256=binding["map_sha256"],
                  stock_map=STOCK,control_cases=cases,rows=len(rows),by_initial_type_and_owner=roles,
                  generations=len({r["m_unitTag"] for r in rows}),wire_bytes=len(data),wire_sha256=digest(data),
                  ledger_bytes=len(index),ledger_sha256=digest(index),sync_added=0,playback_verified=False,
                  transition_times_predicted=False)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(data)
        (stage/"ordinals.private.json").write_bytes(index)
        (stage/"receipt.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
        stage.rename(output)
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source","gate","wells","curve","catalogs","baseline","stock","output"):
        cli.add_argument(key,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    print(json.dumps(project(**vars(cli.parse_args())),sort_keys=True,indent=2))
