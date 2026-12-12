"""Verify the reference registry writer, the tower's lookup path and the physical catalog identities."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack

from dispatch_layout_98785 import fingerprints
from dispatch_layout_98858 import LATEST
from first_sync_state_98858 import NEW_INDEX
from footprint_activation_98858 import catalog
from hero_spatial_flags_98858 import inventory
from lift_protocol_98785 import Image, OLD_PE, check, pinned
from opening_unit_radii import HEROES
from tower_layer_98858 import TOWER, registry_hash
from verify_dispatch_group_native import TEXT, TEXT_RVA


def catalog_ids(image, first, descriptor):
    tables = []
    for base in (first, first + 0x8c0, first + 0x1180):
        labels = []
        for i in range(86):
            number, address, size = unpack("<QQQ", image.read(base + 24*i, 24))
            check(i == number and 0 < size < 128, "catalog ID table changed")
            labels.append(image.read(address - image.base, size).decode("ascii"))
        check(labels[33] == "Footprint" and labels[83] == "Unit", "different catalog ID")
        tables.append(labels)
    check(tables[0] == tables[1] == tables[2], "catalog ID tables disagree")
    address, size = unpack("<QQ", image.read(descriptor, 16))
    check(image.read(address-image.base, size) == b"CFootprint" and
          unpack("<I", image.read(descriptor + 72, 4)) == (33,), "footprint type descriptor")
    return tables[0]


def routes(text):
    def at(pc, count):
        return text[pc - TEXT_RVA:pc - TEXT_RVA + count]

    def rel(pc, expected):
        op = bytes.fromhex(expected)
        check(at(pc, len(op)) == op, "bad relative instruction at %x" % pc)
        end = pc + len(op) + 4
        return end + unpack("<i", at(end-4, 4))[0]

    # Full writer, query and catalog-to-view windows keep the intervening operands pinned.
    for begin, end, expected in (
        (0x320a60,0x320e18,"bfc42cce76bb283e27774306460afe997f63dcf56c4bb4ec6ec18e0e5c6e3ad4"),
        (0x98a730,0x98a8af,"0a3dc0930ab1a68b98d37ba29c6877a0fb378c3bd214df7654be79196b8faf45"),
        (0x1607af0,0x1607b04,"04c9f930e016ccbded57b86751bb8431a205aeaedac9888a15b76a2763a04d36"),
        (0x98a3f0,0x98a72b,"393ebb5e2ba82ef6f59332722da9b1525c369b3eae132cbdddc8f66b48e63708"),
        (0x98c5a0,0x98c71c,"5c586301d09194cb89ec6eaf910071ed601fc9d1935202eed937497af8707530"),
        (0x98a8b0,0x98a9c3,"8fa0e2d5c77f783c0a1686f207bac42f7007afa7cac4cb3014f9ea4420795781"),
        (0x9a38a0,0x9a3b25,"38a66f33ea59047184d1ae130808e6620c6ad60b152fffa93196f66f91a09235"),
        (0x9a0080,0x9a029b,"79d79cb845276b140b29cb5fecce4c39662c001b377d552d0dfe197c785957bd"),
        (0x99ac00,0x99ace3,"ab2049e2164b116d559552872a812a2b21d7295319d17c7a484955eb996f3811"),
        (0x99fe80,0x99fe91,"0f29c5fa9432d85347835c7a490bc2c3f9d2573652d64122b8bd41fab72edd19"),
        (0x2d0740,0x2d0908,"779d3516609e5de95066500baf4545ce6401dad0b4402a6e7cec4acb61e81e42"),
    ):
        check(sha256(at(begin,end-begin)).hexdigest()==expected, "different reference window")
    for pc, dest in (
        (0x97d927,0x320a60), (0x320de2,0x98a730), (0x320fe5,0x98a8b0),
        (0x98a7fb,0x1607af0), (0x98a841,0x98a3f0), (0x98a851,0x98afc0),
        (0x98a43e,0x2d2460), (0x98a451,0x98c5a0), (0x98a564,0x2d2460),
        (0x98a660,0x98abc0), (0x98a6cb,0x98a9e0), (0x98c665,0x1a2b860),
        (0x97b5dc,0x9a38a0), (0x9a3abe,0x9a0080), (0x9a01ae,0x2d2460),
        (0x9a01ca,0x98c5a0), (0x99ac2c,0x99fe80),
    ):
        check(rel(pc,"e8") == dest, "different direct target at %x" % pc)
    check(rel(0x2d2460,"e9") == 0x2d0740, "hash trampoline")
    root = rel(0x97d915,"488b0d")
    check(root == rel(0x98a73d,"488b05") == rel(0x9a38a7,"488b05")
          == rel(0x9a01b3,"488b0d") == 0x3388b18, "different catalog root")
    check(rel(0x98a593,"488905") == rel(0x98a63c,"488b3d")
          == rel(0x98c603,"482b3d") == 0x2f33c08, "different node displacement")
    for pc, expected in {
        0x320a92:"4c8bf9", 0x320dd1:"498b8ff0050000", 0x320fdb:"488b8ff0050000",
        0x98a74c:"4c8bb010010000", 0x98a7ab:"48396b18", 0x98a800:"488b4830",
        0x98a809:"4883c118", 0x98a557:"41b845362718", 0x98a586:"894318488d4320",
        0x98a705:"48893a48890f41ff4620", 0x98c717:"488bc7ebe3",
        0x9a38bf:"4c8bb0a0020000", 0x9a3aa5:"488d9398080000",
        0x9a014e:"488b88f8050000", 0x9a015a:"488b4930", 0x9a0163:"4883c118",
        0x9a019d:"41b845362718", 0x9a01c3:"488b89f0050000", 0x9a01cf:"48894608",
        0x99fe8a:"480588080000c3", 0x99ac45:"488b8300020000", 0x99ac51:"488b4118",
    }.items():
        code = bytes.fromhex(expected)
        check(at(pc,len(code)) == code, "operand mismatch at %x" % pc)
    check(0x898 + at(0x9a01cf+3,1)[0] == 0x888 + at(0x99ac51+3,1)[0] == 0x8a0,
          "writer and live view point at different fields")


def verify(a):
    old = Image(pinned(a.old, OLD_PE))
    new = Image(pinned(a.current, LATEST))
    text = pinned(a.text, TEXT)
    prior = catalog_ids(old, 0x2b9c568, 0x2bc21a0)
    current = catalog_ids(new, 0x2b9f768, 0x2bc53a0)
    check(prior == current, "different 86-entry catalog prefix")
    routes(text)
    mapped = fingerprints(a.old,a.current,OLD_PE,LATEST)
    candidates = {}
    for rva in (0x97d927,0x320a60,0x320dd1,0x98a730,0x98a841,0x98a3f0,0x98a6e0,
                0x98c5a0,0x9a38a0,0x9a3abe,0x9a0080,0x9a01ca,0x99ac00,0x99fe80,0x2d0740):
        target, _ = mapped(rva)
        candidates[hex(rva)] = dict(rva=hex(target),
            raw_16_equal=new.read(target,16) == text[rva-TEXT_RVA:rva-TEXT_RVA+16])
    index = inventory(a.index,NEW_INDEX)
    units, unit_hash = catalog(index,HEROES+"gamedata/unitdata.xml",a.units,a.changed)
    feet, foot_hash = catalog(index,HEROES+"gamedata/footprintdata.xml",a.footprints,a.changed)
    tower, = [u for u in units if u.tag=="CUnit" and u.get("id")==TOWER]
    reference = tower.find("Footprint").get("value")
    declarations = [f.get("id") for f in feet if f.tag=="CFootprint" and f.get("id")]
    check(reference == "Footprint2x2ContourBlockLOS" and declarations.count(reference)==1,
          "tower link missing or ambiguous in HeroesData")
    value = registry_hash(reference.encode("ascii"))
    check(value == 0x09fe587b, "unexpected spelling hash")
    competing = [s for s in declarations if s!=reference and registry_hash(s.encode("ascii"))==value]
    check(not competing, "non-unique spelling hash")
    return dict(build=98858, semantic_reference=98348, files=[OLD_PE,TEXT,LATEST],
                data_table_prefix_entries=86, copies_per_build=3, footprint_catalog_id=33, unit_catalog_id=83,
                reference_root="0x3388b18", reference_footprint_rows_offset="0x110", reference_unit_rows_offset="0x2a0",
                reference_registry_offset="0x5f0", reference_live_result_offset="0x8a0",
                physical_member_hashes=[unit_hash,foot_hash], live_link=reference, authored_hash=hex(value),
                matching_names_in_heroes_data=1, unwind_candidates=candidates,
                active_owner_membership_verified=False, registry_presence_verified=False,
                new_target_footprint_bits=0, new_target_sync_markers=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("old","text","current","index","units","footprints","changed"):
        cli.add_argument(name,type=Path)
    print(json.dumps(verify(cli.parse_args()),indent=2))
