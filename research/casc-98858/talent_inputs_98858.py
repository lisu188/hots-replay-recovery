"""Rebuild standalone TEN talent selections and conditional awards on the 98858 well map."""

import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_locust_swarm_98785 import ANUB, OLD, Q, plan
from combined_first_purchases import ALIAS
from encoders import encode_game_events, encode_tracker_events
from literal_inputs_98785 import check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from talent_path_98785 import catalogs, control_case, project, roster_trees, stripped, verify_swarm_catalogs
from verify_fourth_column_98785 import verify_replay

WELL = "3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e"
NATIVE = {
    "4420b31e760c5f7b84be9a13b3482cff782443b79e7cb1312e68947071b18430": 1464596,
    "4dc5914f8f6ee3d8a2d12617aeac7430e01932442c29ce49731bf94eddce4afd": 1306615,
    "a5a1ea962634a363637ca4188646f4f749a548221b20b337e68abdea536eba2c": 943736,
    "d8e531923e8e9c91773085c1dcda6ef404a81503a21ce1d41032d591b3ab942e": 1273855,
    "e0e0a0294059514fbc56f59a1fc3355c5354c1569e151619bd65f50707dc013a": 1201758,
    "efae33cc2b3e66afc3cff542c37613a80b6e6380a9a8ba5f19ca137c5a8e3892": 1246978,
}


def emit(choices, awards, output):
    p = target_protocol()
    ordered = sorted(choices.items())
    ledger = [[i, r["_gameloop"], r["_eventid"]] for i, r in ordered]
    rows = [r for _, r in ordered]
    wire = encode_game_events(rows, p)
    frames = [native_row(r, rows[i-1]["_gameloop"] if i else 0, p) for i, r in enumerate(rows)]
    check(native_encode(frames) == wire and [frame.event for frame in iter_game_events(wire)] == frames
          and [stripped(r) for r in p.decode_replay_game_events(wire)] == rows, "Talent input bytes differ")
    award_wire = encode_tracker_events(awards, p)
    check([stripped(r) for r in p.decode_replay_tracker_events(award_wire)] == awards, "Award bytes differ")
    check(len(awards) == len(rows) and all(award["_gameloop"] == row["_gameloop"]+1
                                          for award, row in zip(awards, rows)), "Award order differs")
    files = {"game-inputs.private.bin": wire,
             "ordinals.private.json": json.dumps(ledger, separators=(",", ":")).encode(),
             "talent-awards.sparse.private.bin": award_wire}
    with TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp)/"talents"
        stage.mkdir()
        for name, data in files.items():
            (stage/name).write_bytes(data)
        stage.rename(output)
    return {name: {"bytes": len(data), "sha256": digest(data)} for name, data in files.items()}


def generate(source, historical, package, manifest, selected, roster, reader, output, controls, prior_column=None):
    check(not output.exists(), "Use a fresh destination")
    pinned(package, 2240899, WELL)
    current = selected / "members.private"
    prefix = "mods/heroesdata.stormmod/base.stormdata/"
    script = current / (prefix+"triggerlibs/gamelib.galaxy")
    stock, patched, defined = catalogs(package, manifest, current, script, reader)
    check(all(list(t) == sorted(t,key=lambda item:(item.tier,item.column)) for t in patched.values()),
          "Map has nonstandard flat talent order")
    all_stock = roster_trees([roster], 98858)
    check(all(stock[name] == all_stock[name] for name in stock), "Different TEN stock trees")
    anub = current / (prefix+"gamedata/heroes/anubarakdata/anubarakdata.xml")
    plan(historical, anub)
    with closing(MPQArchive(package)) as arc:
        names = read_member(arc, "(listfile)").decode("utf-8-sig").splitlines()
        xml = ((n, read_member(arc, n)) for n in names
               if n.lower().startswith("base.stormdata\\gamedata\\") and n.lower().endswith(".xml"))
        verify_swarm_catalogs(xml, ET.fromstring(pinned(anub,232462,ANUB)))
    validated = {}
    refs = set()
    for path in controls:
        key = digest(path.read_bytes())
        check(key in NATIVE and key not in validated, "Unexpected or duplicated native reference")
        report, observations = control_case((path, key, NATIVE[key], all_stock), 98858)
        refs.update(observations)
        validated[key] = report["physical_pairs"]
    check(validated.keys() == NATIVE.keys(), "Missing required native references")
    current_cells = {(t,c) for _,_,t,c,_ in refs}
    bridge = None
    if prior_column:
        witness = verify_replay(prior_column)
        name, index = witness["unit"], witness["selector"]
        cell = all_stock[name][index]
        check((cell.tier, cell.column, cell.talent) == (witness["tier"], witness["column"], witness["talent"])
              == (2,4,"GenericTalentMercenaryLord") and name == "HeroLostVikingsController",
              "Historical witness disagrees with current stock")
        # Re-read the same complete stock XML using the prior SHA-256 pin.
        vikings = roster / "members.private" / (prefix+"gamedata/heroes/lostvikingsdata/lostvikingsdata.xml")
        pinned(vikings, 401194, "2f5aff9d582aa9d121466b3e097bc3c332c42cff477602b1aaeb5aa1db3d52d7")
        check((2,4) not in current_cells, "Current corpus already supplies the requested cell")
        refs.add((name,index,cell.tier,cell.column,cell.talent))
        bridge = dict(build=98785, witness_sha256=witness["sha256"], hero=name, selector=index,
                      tier=cell.tier, column=cell.column, talent=cell.talent, matched_stock_xml=True,
                      current_native_witness=False)
    choices, awards, details = project(source, historical, patched, defined, refs, {**ALIAS, OLD:Q})
    return dict(target_build=98858, map_sha256=WELL, current_reference_pairs=dict(sorted(validated.items())),
                covered_current_tier_columns=sorted(current_cells), prior_build_cell=bridge,
                source_choices=len(details), classifications=dict(Counter(r["result"] for r in details)),
                exact_current_picks=sum(r["native_exact_pick"] for r in details if r["result"]=="projected"),
                files=emit(choices, awards, output), purchases=details, target_sync_records_derived=0,
                conditions=["same player ownership, team levels, enabled tiers and next-loop award timing"],
                effect_and_simulation_parity_verified=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("source","historical","package","manifest","selected","roster","reader","output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("controls", nargs="+", type=Path)
    cli.add_argument("--prior-column", type=Path)
    print(json.dumps(generate(**vars(cli.parse_args())), indent=2))
