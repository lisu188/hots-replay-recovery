"""Rebuild the independent-well map candidate from the Concentrated Blast map and stock Dragon data."""

import argparse
from hashlib import md5
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_dragonshire_talent_map import inventory
from literal_inputs_98785 import check, digest, pinned
from runtime_catalog_probe import Storm
from well_lifetimes_98785 import PARENT, WELLS

UNIT = r"Base.StormData\GameData\UnitData.xml"
SCRIPT = "MapScript.galaxy"
MODE = "mods/heroesbrawlmods/brawlmapmods/coop/deadmansstand.stormmod/base.stormdata/gamedata/unitdata.xml"
REGISTRATION = b"    libGame_gt_TownTownHallKilledMoonwellSearch_Init();\r\n"
EVIDENCE = "c2578ffe4a9a8537a9dbf99df6a59c74c99a2e535609bb970592bd4ac5f74042"
INDEX = "7b7ecab66a4a3bfc5fd18384a1eb557d7e1bdbb74a8fe9bb37585c646b46c253"
STOCK = "e313828c13bf3b053abd3d58e5d78da72b111202977f0873617eefbfadc61bd5"
ALTERNATE = "fd263a6d3d8489c0b6dc8ee034c86f16dda4febc513cd9a9f9718b759cb5c65d"
BEHAVIORS = "ad326522849b387aef954d3f1f80165d18d1fa0a6d212d29f07ec5b06daf6884"
CORE = "22ea89bb0e94448ed19e7c4621880712b7872693a42b93d03947620f70a70e62"
DRAGON = "871c23230d951d1fd7bf61e57b51cf0d3e0e275c85a00a3bcd794223d9cf4217"
LIB = "a6384749fbe8f676cbd6ccb9ec1aeac004815d37a8e1c2f8f9f8f176b2bfca09"
KEEP = ["StatusBarController", "BuildingMediumDamage", "ImmunetoSylvanasBlackArrowStructureDebuff"]
REMOVE = ["StructureInvulnerability", "PermaInvulnerable"]


def catalog(core, units, dragon, alt, catalog_index, behaviors):
    a = ET.fromstring(pinned(core, 17250, CORE))
    b = ET.fromstring(pinned(units, 188555, STOCK))
    c = ET.fromstring(pinned(dragon, 1462, DRAGON))
    buff = ET.fromstring(pinned(behaviors, 496334, BEHAVIORS))
    alt_raw = pinned(alt, 23209, ALTERNATE)
    lines = pinned(catalog_index, 835023, INDEX).decode("utf-8-sig").splitlines()
    (entry,) = [l.split("\t") for l in lines if l.startswith(MODE + "\t")]
    check(
        entry == [MODE, md5(alt_raw).hexdigest(), str(len(alt_raw))],
        "Alternate stock entry differs from 98785 content key",
    )
    other = ET.fromstring(alt_raw)
    base = b.find("CUnit[@id='StormBaseTownStructure']")
    check(
        base is not None
        and not base.get("parent")
        and base.find("Attributes[@index='NoMinionAggro']").get("value") == "1",
        "Different town base",
    )
    defaults = [r for tree in (a, b) for r in tree if r.tag == "CUnit" and "id" not in r.attrib]
    check(
        len(defaults) == 2
        and not any(r.findall("BehaviorArray") for r in defaults)
        and all(r.get("id") not in (*WELLS, "StormBaseTownStructure", None) for r in c if r.tag == "CUnit"),
        "Changed unit inheritance",
    )
    check(
        buff.find(
            "CBehaviorBuff[@id='StructureInvulnerability']/Modification/StateFlags[@index='Invulnerable']"
        ).get("value")
        == "1"
        and buff.find("CBehaviorBuff[@id='PermaInvulnerable']").get("parent") == "StormInvulnerable"
        and buff.find(
            "CBehaviorBuff[@id='StormInvulnerable']/Modification/StateFlags[@index='Invulnerable']"
        ).get("value")
        == "1",
        "Changed immunity behavior",
    )
    patches = []
    static = {}
    for level, name in enumerate(WELLS):
        u = b.find(f"CUnit[@id='{name}']")
        example = other.find(f"CUnit[@id='{name}']")
        fields = [r for e in (base, u) for r in e.findall("BehaviorArray")]
        check(
            u.get("parent") == "StormBaseTownStructure"
            and [f.attrib for f in fields] == [{"Link": k} for k in KEEP + REMOVE]
            and u.find("FlagArray[@index='Invulnerable']").get("value") == "1"
            and u.find("FlagArray[@index='TownStructureMoonwell']").get("value") == "1"
            and all(
                u.find(f"Attributes[@index='{k}']").get("value") == "1"
                for k in ("ImmuneToAOE", "ImmuneToSkillshots")
            ),
            "Unexpected well behavior or targeting attributes",
        )
        allowed = [
            r
            for r in example
            if (r.tag == "FlagArray" and r.get("index") == "Invulnerable") or r.tag == "BehaviorArray"
        ]
        check(
            [(r.tag, r.attrib) for r in allowed]
            == [
                ("FlagArray", {"index": "Invulnerable", "value": "0"}),
                ("BehaviorArray", {"index": "3", "removed": "1"}),
                ("BehaviorArray", {"index": "4", "removed": "1"}),
            ],
            "Different authored removal",
        )
        patch = ET.Element("CUnit", id=name)
        for r in allowed:
            ET.SubElement(patch, r.tag, dict(r.attrib))
        patches.append(ET.tostring(patch, encoding="us-ascii"))
        raw_vitals = {r.tag: r.get("value") for r in u if r.tag.startswith(("Life", "Shield"))}
        check(
            raw_vitals == {"LifeStart": ("550", "700")[level], "LifeMax": ("550", "700")[level]}
            and all(not n.tag.startswith("Shield") for d in [*defaults, base] for n in d),
            "Different authored vitals",
        )
        static[name] = dict(
            stock_well_life_start=int(raw_vitals["LifeStart"]),
            stock_well_life_max=int(raw_vitals["LifeMax"]),
            shield_fields_on_checked_chain=[],
            kept_behaviors=KEEP,
            removed_behaviors=REMOVE,
        )
    return patches, static


def scripts(raw, lib):
    pinned(lib, 1179642, LIB)
    code = lib.read_bytes().replace(b"\r\n", b"\n")
    start = code.index(
        b"bool libGame_gt_TownTownHallKilledMoonwellSearch_Func (bool testConds, bool runActions) {"
    )
    stop = code.index(b"// Trigger:", start)
    sub = code[start:stop]
    check(
        b"libGame_ge_TownStructureTypes_TownHall" in sub
        and b"lv_townIndex = libGame_gf_TownGetTownForUnit" in sub
        and b"lv_structureUnits[lv_structureIndex]" in sub
        and b"libGame_ge_TownStructureTypes_Moonwell" in sub
        and sub.count(b"UnitKill(") == 2
        and b"TriggerAddEventUnitDied(libGame_gt_TownTownHallKilledMoonwellSearch, null);" in sub,
        "Different well destruction callback",
    )
    check(
        digest(raw) == "38bde241c87da5760d7cfa7341e19613d063f51f11458ebcfd361e572fc18059"
        and raw.count(REGISTRATION) == 1
        and raw.count(b"libGame_gt_TownStructureDies_Init();") == 1
        and raw.count(b"    gf_HistoricalGameInitTriggers();") == 1
        and raw.count(b"    gf_HistoricalGameInitLib();") == 1
        and b"libGame_InitLib();" not in raw
        and b"libGame_InitTriggers();" not in raw,
        "Different startup path",
    )
    return raw.replace(REGISTRATION, b"")


def build(
    parent,
    core,
    units,
    dragon,
    alternate,
    catalog_index,
    behaviors,
    game_lib,
    history,
    output,
    stormlib=None,
):
    check(not output.exists() and not output.is_symlink(), "Choose a fresh output")
    source = pinned(parent, 2226033, PARENT)
    proof = json.loads(history.read_bytes())
    check(
        digest(json.dumps(proof, sort_keys=True, separators=(",", ":")).encode()) == EVIDENCE,
        "Different source and native lifetimes",
    )
    patches, static = catalog(core, units, dragon, alternate, catalog_index, behaviors)
    storm = Storm(stormlib)
    before, left = inventory(parent, storm)
    raw = before[UNIT]
    check(
        digest(raw) == "894bf4e9f02cb4b18a4ff53e9269fd1f54d5fafb3afc484fffd79734e0f78072"
        and raw.endswith(b"</Catalog>\r\n")
        and raw.count(b"</Catalog>") == 1,
        "Different map unit definitions",
    )
    protected = set(WELLS) | set(REMOVE) | {"StormInvulnerable", "StormBaseTownStructure"}
    for name, value in before.items():
        if name.lower().startswith("base.stormdata\\gamedata\\") and name.lower().endswith(".xml"):
            check(
                all(r.get("id") not in protected for r in ET.fromstring(value)),
                "Map already overrides well rules",
            )
    changed = {
        UNIT: raw.replace(b"</Catalog>", b"    " + b"\r\n    ".join(patches) + b"\r\n</Catalog>"),
        SCRIPT: scripts(before[SCRIPT], game_lib),
    }
    with TemporaryDirectory(dir=output.parent) as tmp:
        candidate = Path(tmp) / "candidate.s2ma"
        candidate.write_bytes(source)
        storm.replace(candidate, changed)
        after, right = inventory(candidate, storm)
        check(
            after == {**before, **changed} and parent.read_bytes() == source, "Unexpected map member change"
        )
        data = candidate.read_bytes()
        os.link(candidate, output)
    return dict(
        target_build=98785,
        parent_sha256=PARENT,
        candidate_sha256=digest(data),
        candidate_bytes=len(data),
        source_and_current_receipt_canonical_sha256=EVIDENCE,
        native_alternate_unitdata_sha256=ALTERNATE,
        native_alternate_content_md5=md5(alternate.read_bytes()).hexdigest(),
        stock_shared_units_sha256=STOCK,
        stock_behavior_sha256=BEHAVIORS,
        stock_game_library_sha256=LIB,
        stock_well_records=static,
        changed_members={
            k: dict(before=digest(before[k]), after=digest(v)) for k, v in sorted(changed.items())
        },
        unchanged_content_members=len(before) - 2,
        parent_checks=left,
        candidate_checks=right,
        exact_41810_hit_points_known=False,
        combat_outcomes_verified=False,
        client_execution_verified=False,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in (
        "parent",
        "core",
        "units",
        "dragon",
        "alternate",
        "catalog_index",
        "behaviors",
        "game_lib",
        "history",
        "output",
    ):
        cli.add_argument(name, type=Path)
    cli.add_argument("--stormlib")
    print(json.dumps(build(**vars(cli.parse_args())), indent=2))
