"""Restore Greymane's historical fourth level-four choice on the Incendiary custom map."""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_dragonshire_talent_map import digest, inventory
from build_extended_spikes_map import HERO, HISTORICAL, one, pinned, require
from runtime_catalog_probe import Storm


PARENT = "0c1f0de76f321c0b810531558c9b09bfe6d29f12b939e4e6bcb3254662f339ea"
GENN = "9747189f1c71e3fa92b0ee8ab7f9ce582d208a46cfa8241da9ee16fdfe4046df"
Q = "GreymaneGilneanCocktail"
TALENT = Q + "DraughtOverflow"
SCAN = Q + "ImpactSearchPersistent"
AREA = Q + "SpreadSearchArea"
FIND = "GreymaneHasGilneanCocktailDraughtOverflow"


def plan(historical, stock):
    hero, = [h for h in json.loads(pinned(historical, HISTORICAL)) if h["id"] == "Greymane"]
    old = hero["talents"]["4"]
    require(len(old) == 4 and old[-1]["id"] == TALENT and
            old[-1]["description"] == "Increases Gilnean Cocktail's explosion length by 35%.",
            "Historical talent or slot differs")
    root = ET.fromstring(pinned(stock, GENN))
    tree = one(root, "CHero[@id='Greymane']").findall("TalentTreeArray")
    tier = [r for r in tree if r.get("Tier") == "2"]
    require(len(tree) == 21 and [r.get("Talent") for r in tier] == [r["id"] for r in old[:3]] and
            [r.get("Column") for r in tier] == ["1", "2", "3"] and
            all(r.get("Talent") != TALENT for r in tree), "Different stock tree")
    talent = one(root, f"CTalent[@id='{TALENT}']")
    require(one(talent, "Abil").get("value") == Q, "Different ability")
    mods = [{n.tag:n.get("value") for n in group}
            for group in one(talent, "AbilityModificationArray").findall("Modifications")]
    require(len(mods) == 6 and
            [(m["Type"], m["Catalog"], m["Entry"], m["Field"], m["Value"]) for m in mods[:4]] == [
                ("FlatModification", "Effect", SCAN, "PeriodCount", "-2.000000"),
                ("FlatModification", "Effect", AREA, "AreaArray[0].Arc", "10.000000"),
                ("FlatModification", "Effect", AREA, "AreaArray[0].RadiusBonus", "1.000000"),
                ("FlatModification", "Effect", AREA, "AreaArray[0].Radius", "1.000000")] and
            [(m["Type"], m["Catalog"], m["Entry"], m["StringReplacement"]) for m in mods[4:]] == [
                ("CatalogReplacement", "Model", Q+"Spread", TALENT+"Spread"),
                ("CatalogReplacement", "Shape", Q+"ImpactArc", Q+"DraughtOverflowingImpactArc")],
            "Different retained modifications")
    search = one(root, f"CEffectEnumArea[@id='{AREA}']/AreaArray")
    persistent = one(root, f"CEffectCreatePersistent[@id='{SCAN}']")
    require(search.get("Arc") == "64.995" and search.get("RadiusBonus") == "1.125" and
            one(search, "Radius").get("value") == "1.5" and
            one(persistent, "PeriodCount").get("value") == "5" and
            one(persistent, "PeriodicEffectArray").get("value") == AREA and
            one(persistent, "PeriodicPeriodArray").get("value") == "0.0625", "Different search")
    validator = one(root, f"CValidatorPlayerTalent[@id='{FIND}']")
    require(one(validator, "WhichPlayer").get("Value") == "Caster" and
            one(validator, "Find").get("value") == "1" and one(validator, "Value").get("value") == TALENT,
            "Different ownership test")
    return len(tree)


def build(parent, historical, stock, output, stormlib=None):
    require(not output.exists() and not output.is_symlink(), "Choose a fresh output")
    source = pinned(parent, PARENT)
    require(len(source) == 2209935, "Different parent size")
    slot = plan(historical, stock)
    storm = Storm(stormlib)
    before, left = inventory(parent, storm)
    for path, raw in before.items():
        if path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml"):
            ids = {e.get("id") for e in ET.fromstring(raw)}
            require(not ids.intersection({"Greymane", SCAN, AREA, TALENT, FIND}),
                    "Map contains an unassessed local override")
    hero = ET.Element("CHero", id="Greymane")
    ET.SubElement(hero, "TalentTreeArray", index=str(slot), Talent=TALENT, Tier="2", Column="4")
    require(before[HERO].count(b"</Catalog>") == 1, "Ambiguous hero catalog")
    patch = before[HERO].replace(b"</Catalog>", ET.tostring(hero, encoding="us-ascii") + b"\r\n</Catalog>")
    with TemporaryDirectory(dir=output.parent) as temp:
        candidate = Path(temp)/"draught.s2ma"
        candidate.write_bytes(source)
        storm.replace(candidate, {HERO:patch})
        after, right = inventory(candidate, storm)
        require(after == {**before, HERO:patch} and parent.read_bytes() == source, "Unaccounted change")
        image = candidate.read_bytes()
        os.link(candidate, output)
    return dict(target_build=98785, parent_sha256=PARENT, candidate_sha256=digest(image), candidate_bytes=len(image),
                historical_catalog_sha256=HISTORICAL, target_catalog_sha256=GENN, target_selector=slot,
                tier=2, column=4, retained_stock_rows=slot, changed_member=HERO,
                before_member_sha256=digest(before[HERO]), after_member_sha256=digest(after[HERO]),
                unchanged_members=len(before)-1, parent_checks=left, candidate_checks=right,
                historical_geometry_verified=False, engine_selection_verified=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for argument in ("parent", "historical", "stock", "output"):
        cli.add_argument(argument, type=Path)
    cli.add_argument("--stormlib")
    print(json.dumps(build(**vars(cli.parse_args())), indent=2))
