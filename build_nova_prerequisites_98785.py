"""Restore Nova's three shifted prerequisite cells on the build-98785 Draught map."""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_dragonshire_talent_map import digest, inventory
from build_extended_spikes_map import HERO, HISTORICAL, one, require
from runtime_catalog_probe import Storm


PARENT = "b099caf05554cc2ba8c28ca6e2fffb0c5bde7201a4eeaf7b9bbb802507bcce36"
MEMBER = "2fb9921f3151bef54fc1f13806d0cc87f2f8321cf9795a40270bdbe920d0b936"
STOCK = "721086138a01ff65659616556ea617c85f968d8bd28ec888fa6397bde0ce113a"
TRIPLE = "NovaHeroicAbilityTripleTap"
PRECISION = "NovaHeroicAbilityPrecisionStrike"
ROWS = (
    (17, "NovaMasteryLethalDecoy", 6, 3, 16, TRIPLE, None),
    (18, "NovaMasteryFastReload", 7, 1, 20, PRECISION, TRIPLE),
    (19, "NovaMasteryPrecisionBarrage", 7, 2, 20, None, PRECISION),
)


def patch(raw, historical, stock):
    require(len(raw) == 2115 and digest(raw) == MEMBER, "Unexpected input map HeroData")
    require(len(stock) == 185225 and digest(stock) == STOCK, "Unexpected installed Nova catalog")
    require(len(historical) == 417280 and digest(historical) == HISTORICAL, "Unexpected 41810 catalog")
    hero, = [h for h in json.loads(historical) if h["id"] == "Nova"]
    stock_rows = one(ET.fromstring(stock), "CHero[@id='Nova']").findall("TalentTreeArray")
    local = one(ET.fromstring(raw), "CHero[@id='Nova']")
    candidate = raw
    require(len(stock_rows) == 21 and len(local.findall("TalentTreeArray")) == 19, "Unexpected tree sizes")
    child = "PrerequisiteTalentArray"
    def requirements(row):
        return [n.attrib["value"] for n in row.findall(child)]
    for index, name, tier, column, level, inherited, needed in ROWS:
        old = hero["talents"][str(level)][column - 1]
        require(old["id"] == name and old.get("prerequisite") == needed, "Historical talent or prerequisite differs")
        require(requirements(stock_rows[index]) == ([inherited] if inherited else []) and
                stock_rows[index-1].get("Talent") == name and
                requirements(stock_rows[index-1]) == ([needed] if needed else []),
                "Stock native or displaced prerequisite differs")
        node = one(local, f"TalentTreeArray[@index='{index}']")
        require(node.attrib == dict(index=str(index), Talent=name, Tier=str(tier), Column=str(column))
                and len(node) == 0, "Incorrect map destination")
        original = ET.tostring(node, encoding="us-ascii").strip()
        require(candidate.count(original) == 1, "Could not uniquely locate raw map row")
        operation = {"index": "0", "value": needed} if needed else {"index": "0", "removed": "1"}
        ET.SubElement(node, child, operation)
        candidate = candidate.replace(original, ET.tostring(node, encoding="us-ascii").strip(), 1)
    return candidate


def build(parent, historical, stock, output, stormlib=None):
    require(not output.exists() and not output.is_symlink(), "Choose a fresh output")
    source = parent.read_bytes()
    require(len(source) == 2210550 and digest(source) == PARENT, "Unexpected map parent")
    storm = Storm(stormlib)
    before, left = inventory(parent, storm)
    patched = patch(before[HERO], historical.read_bytes(), stock.read_bytes())
    with TemporaryDirectory(dir=output.parent) as temp:
        candidate = Path(temp) / "nova.s2ma"
        candidate.write_bytes(source)
        storm.replace(candidate, {HERO: patched})
        after, right = inventory(candidate, storm)
        require(after == {**before, HERO: patched} and parent.read_bytes() == source, "Unaccounted change")
        image = candidate.read_bytes()
        os.link(candidate, output)
    return dict(target_build=98785, parent_bytes=len(source), parent_sha256=PARENT,
                candidate_bytes=len(image), candidate_sha256=digest(image), changed_member=HERO,
                before_member_sha256=MEMBER, after_member_sha256=digest(patched),
                unchanged_members=len(before)-1, historical_catalog_sha256=HISTORICAL, target_catalog_sha256=STOCK,
                corrected=[dict(selector=i, talent=name, tier=t, column=c, before=prev, after=need)
                           for i, name, t, c, _, prev, need in ROWS],
                parent_checks=left, candidate_checks=right, live_selection_verified=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for argument in ("parent", "historical", "stock", "output"):
        cli.add_argument(argument, type=Path)
    cli.add_argument("--stormlib")
    print(json.dumps(build(**vars(cli.parse_args())), indent=2))
