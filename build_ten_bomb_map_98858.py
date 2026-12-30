"""Build a separate TEN-only WELLS descendant with the two recorded Kael'thas cost paths."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_dragonshire_talent_map import inventory
from literal_inputs_98785 import check, digest, pinned
from native_controls_98858 import ROOT
from runtime_catalog_probe import Storm
from ten_bomb_cost_98858 import CATALOG, COOLDOWN, ENERGY, RESET, TRAIT, cost_flow

STORM = (224328, "d21b125a4dbeb8d5e52771c1a4a49ee12e7fa19bc2ddd600e31265f73cdc38ba")
PATH = r"Base.StormData\GameData\EffectData.xml"
WELLS = "3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e"
SCOPE = (1409, "ac5c873ddbf86d8ab9f02f7e64752390d50a180623d8ae4f6a38fd9c18407a12")
BEFORE = "0e02f64abed5bec1d2d2e08762aa0e1d7b26fab1c175a0cb43963d68d5de14bb"


def patch(members):
    """Override the two existing indexed writes. No change to the ability's base cost or active validator."""
    original = members[PATH]
    check(len(original) == 9403 and digest(original) == BEFORE and original.endswith(b"</Catalog>\r\n")
          and original.count(b"</Catalog>") == 1, "Other effect catalog")
    prior = ET.fromstring(original)
    precedent = prior.find("CEffectModifyPlayer[@id='GreymaneGoForTheThroatResetPlayerCooldown']")
    check(precedent is not None and
          [n.attrib for n in precedent] == [{"index": "2", "Value": "60"}], "Missing indexed override")
    for name, raw in members.items():
        key = name.lower().replace("\\", "/")
        if (key.startswith("base.stormdata/gamedata/") and key.endswith(".xml")) or key.endswith(".galaxy"):
            check(not any(token.encode("ascii") in raw for token in
                          (TRAIT, "KaelthasLivingBomb", ENERGY, COOLDOWN)), "Competing map rule")
    mod = ET.Element("CEffectModifyPlayer", id=RESET)
    for i, value in enumerate(("0", "0.000")):
        ET.SubElement(mod, "EffectArray", index=str(i), Value=value)
    entry = ET.tostring(mod, encoding="us-ascii")
    return original.replace(b"</Catalog>", b"    "+entry+b"\r\n</Catalog>")


def build(parent, catalog, trace, output, stormlib):
    check(not output.exists() and not output.is_symlink(), "Use a fresh destination")
    base = pinned(parent, 2240899, WELLS)
    flow = cost_flow(ET.fromstring(pinned(catalog, *CATALOG)))
    history = json.loads(pinned(trace, *SCOPE))
    pinned(stormlib, *STORM)
    storm = Storm(str(stormlib.resolve()))
    before, initial = inventory(parent, storm)
    check(len(before) == 73, "Unexpected map contents")
    replacement = patch(before)
    with TemporaryDirectory(dir=output.parent) as tmp:
        result = Path(tmp)/"candidate.s2ma"
        result.write_bytes(base)
        storm.replace(result, {PATH: replacement})
        after, final = inventory(result, storm)
        check(after == {**before, PATH: replacement} and parent.read_bytes() == base,
              "Change outside the existing effect catalog")
        data = result.read_bytes()
        os.link(result, output)
    return dict(format="ten-bomb-map-v1", target_build=98858, root=ROOT, parent_sha256=WELLS,
                candidate_sha256=digest(data), candidate_bytes=len(data), stock_catalog_sha256=CATALOG[1],
                member=PATH, before_member_sha256=BEFORE, after_member_sha256=digest(replacement),
                unchanged_content_members=len(after)-1, new_effect_ids=0, layer=flow,
                condition="TEN only. Both first activations must end on death through the caster final effect.",
                new_fields=[dict(index=0, value="0"), dict(index=1, value="0.000")],
                source_scope=history, before_checks=initial, after_checks=final,
                applied_on_death_verified=False, client_execution_verified=False, complete=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("parent", "catalog", "trace", "output", "stormlib"):
        cli.add_argument(name, type=Path)
    print(json.dumps(build(**vars(cli.parse_args())), indent=2, sort_keys=True))
