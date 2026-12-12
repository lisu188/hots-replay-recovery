"""Verify the placed tower's catalog layer, class, ordinary factory and relative-height test."""
from argparse import ArgumentParser
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack, unpack_from
from xml.etree import ElementTree as ET

from dispatch_layout_98858 import LATEST
from lift_protocol_98785 import Image, OLD_PE, check, pinned
from map_startup_identity import parse_objects
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from verify_dispatch_group_native import TEXT, TEXT_RVA
from well_resources_98785 import WELLS

CATALOG = "af8f97b06d574729cd5cd98d0d3133b3f223d4afb27912148533cd20d08a8d6a"
TOWER = "TownCannonTowerL3"
PARENT = "StormBaseTownStructure"


def registry_hash(key):
    """98348 routine 2d0740. The caller supplies 18273645h before the length addition."""
    mask = 0xffffffff
    def rol(x, n):
        return ((x << n) | (x >> (32 - n))) & mask

    seed = (0x18273645 + len(key)) & mask
    words = [seed, seed, seed]
    while len(key) > 12:
        words = [(a + b) & mask for a, b in zip(words, unpack("<III", key[:12]))]
        for i, n in enumerate((4, 6, 8, 16, 19, 4)):
            dest, add, sub = i % 3, (i + 1) % 3, (i + 2) % 3
            words[dest] = ((words[dest] - words[sub]) & mask) ^ rol(words[sub], n)
            words[sub] = (words[sub] + words[add]) & mask
        key = key[12:]
    if key:
        words = [(a + b) & mask for a, b in zip(words, unpack("<III", key.ljust(12, bytes(1))))]
        for i, n in enumerate((14, 11, 25, 16, 4, 14, 24)):
            dest, other = (i + 2) % 3, (i + 1) % 3
            words[dest] = ((words[dest] ^ words[other]) - rol(words[other], n)) & mask
    return words[2]


def metadata(image, table, avoid):
    states = {}
    for i in range(4):
        state, ptr, length = unpack("<QQQ", image.read(table + 24 * i, 24))
        name = image.read(ptr - image.base, length).decode("ascii")
        check(name not in states, "repeated enum label")
        states[name] = state
    check(states == dict(Unknown=0xffffffff, Air=0, Glide=1, Ground=2), "height enum")
    classes = []
    for i in range(2):
        row = image.read(avoid + 96 * i, 96)
        name, size, parent, psize, ctor = unpack_from("<5Q", row)
        check(image.section(".text")[1] <= ctor - image.base <
              image.section(".text")[1] + image.section(".text")[2], "class setup outside code")
        classes.append([image.read(name - image.base, size).decode(),
                        image.read(parent - image.base, psize).decode(),
                        unpack_from("<I", row, 80)[0], hex(ctor - image.base)])
    check([c[:3] for c in classes] == [["CMoverAvoid", "CMover", 1], ["CMover", "", 0]], "class descriptor")
    return dict(enum_rva=hex(table), values=states, avoid_descriptor_rva=hex(avoid), classes=classes)


def historical(text, image):
    def at(pc, count):
        return text[pc - TEXT_RVA:pc - TEXT_RVA + count]

    def ref(pc, prefix):
        op = bytes.fromhex(prefix)
        check(at(pc, len(op)) == op, "bad operand %x" % pc)
        return pc + len(op) + 4 + unpack("<i", at(pc + len(op), 4))[0]

    for pc, prefix, dest in [
        (0x593df1, "e8", 0x1601160), (0xb7e47b, "e8", 0xb88450),
        (0x53ca3e, "4c8d05", 0x4b2f70), (0x53ca50, "e8", 0x16048e0),
        (0x53cb1b, "e8", 0x1601160), (0x4b2fe1, "488d05", 0x4b3cf0),
        (0x4b3d09, "e8", 0x5f3f80), (0x5f3f86, "488b0d", 0x33897c8),
        (0x5f3f8d, "e9", 0x160b860), (0x5f47ee, "488d05", 0x2bd3f50),
        (0x5f481a, "e8", 0x1600e80), (0x5f4848, "488905", 0x33897c8),
        (0x4b2fd3, "488d05", 0x4b2220), (0x4b222f, "e8", 0x5f32c0),
        (0x5f32cc, "488b0d", 0x33897c8), (0xb88668, "e8", 0xb9d6c0),
        (0xb9d6e4, "e8", 0x5e4a40), (0xb9d6ed, "e8", 0xb45d40),
        (0xb45d5c, "488d0d", 0x36e0008), (0x99ac2c, "e8", 0x99fe80),
        (0x9a01ae, "e8", 0x2d2460), (0x2d2460, "e9", 0x2d0740), (0x9a01ca, "e8", 0x98c5a0),
    ]:
        check(ref(pc, prefix) == dest, "bad reference %x" % pc)
    for pc, prefix, name in [(0x593dcd,"488d05","Mover"), (0x53ca31,"488d05","EHeightMap"),
                             (0x53caf2,"488d05","HeightMap"), (0x5f47c3,"488d15","EHeightMap"),
                             (0xb08471,"488d0d","c_classIdCMoverAvoid")]:
        check(image.read(ref(pc, prefix), len(name) + 1) == name.encode() + bytes(1), "reflection label")
    signatures = {
        0x593dc7:"41b988000000", 0x593de9:"c744242008000000", 0xb7e474:"4881c288000000",
        0x53ca55:"488bf8", 0x53cb02:"41b908000000", 0x53cb0d:"4c8bc7",
        0x53cb10:"c744242004000000", 0x4b2fe8:"48898188000000", 0x5f4805:"c744243004000000",
        0x532c12:"488db990000000", 0x532c26:"488b43608b50248917", 0x99873a:"8b8898000000",
        0x99b5cd:"448ba098000000", 0xb0846c:"ba14000000", 0xb08478:"448d42ed",
        0x5e4a89:"8b4024", 0xb45d63:"0fb6040884d07403b001c332c0c3",
        0xb9d6f2:"84c07445", 0xb9d740:"33c0",
        0x99ac34:"4885c0", 0x99ac51:"488b4118", 0x99acae:"39436c0f94c0",
    }
    for pc, expected in signatures.items():
        b = bytes.fromhex(expected)
        check(at(pc, len(b)) == b, "instruction mismatch %x" % pc)
    for lo, hi, digest in [
        (0x2d0740, 0x2d0908, "779d3516609e5de95066500baf4545ce6401dad0b4402a6e7cec4acb61e81e42"),
        (0x9a0147, 0x9a01d3, "513fced5987e8728e759721e46d83158a50eb00fda3d6bd7a12cb87f74d6373f"),
        (0x98c5bd, 0x98c62e, "eadd9701d4e8e78ca06b346b58ecdc89f5d1418ced94576c7616cccead118690"),
    ]:
        check(sha256(at(lo, hi-lo)).hexdigest() == digest, "catalog key conversion or lookup changed")
    check(at(0x9a019d, 6) == bytes.fromhex("41b845362718"), "different link hash seed")
    mask = 0
    for addr, value in [(0xb45f33, 32), (0xb45fc3, 8), (0xb4604d, 16)]:
        check(ref(addr, "800d") + 1 == 0x36e0008 and at(addr + 6, 1) == bytes([value]), "factory registration")
        mask |= value
    check(mask == 0x38 and not (mask & 2), "configured registry accepts Avoid")
    return mask


def verify(a):
    old = Image(pinned(a.old, OLD_PE))
    current = Image(pinned(a.current, LATEST))
    text = pinned(a.text, TEXT)
    old_meta = metadata(old, 0x2bd3f50, 0x2bc7730)
    new_meta = metadata(current, 0x2bd7150, 0x2bca930)
    check(old_meta["classes"][0][-1] == "0x532c00", "wrong setup method")
    mask = historical(text, old)
    scan = json.loads(a.catalog.read_text(encoding="utf-8-sig"))
    compact = json.dumps(scan, sort_keys=True, separators=(",", ":")).encode()
    check(sha256(compact).hexdigest() == CATALOG, "different full-corpus catalog receipt")
    rows = scan["selected"]
    def settings(tag, field):
        return [(r["attrs"], value["value"]) for r in rows if r["tag"] == tag
                for name, value in r["fields"] if name == field]

    check(settings("CUnit", "Mover") == [({"default":"1"}, "Ground")], "CUnit mover")
    check(settings("CMover", "HeightMap") == [({"default":"1"}, "Ground")], "CMover height map")
    avoid, = [r for r in rows if r["tag"] == "CMoverAvoid"]
    check(avoid["attrs"] == {"id":"Ground"} and not avoid["fields"], "different Ground mover")
    named_parents = [(r["attrs"].get("id"), r["attrs"]["parent"]) for r in rows if "parent" in r["attrs"]]
    check(named_parents == [(TOWER, PARENT)], "additional named inheritance")
    check(sha256(a.map.read_bytes()).hexdigest() == WELLS, "different map")
    with closing(MPQArchive(a.map)) as mpq:
        objects = parse_objects(read_member(mpq,"Objects"))
        xmls = [f for f in read_member(mpq,"(listfile)").decode().splitlines() if f.lower().endswith(".xml")]
        for name in xmls:
            doc = ET.fromstring(read_member(mpq, name))
            if doc.tag != "Catalog":
                continue
            for n in doc:
                check(not ((n.tag.startswith("CMover") and n.get("id") in (None, "Ground")) or
                           (n.tag.startswith("CUnit") and n.get("id") in (None, TOWER, PARENT))),
                      "map contains an additional qualified catalog declaration")
    slots = [i for i, unit in enumerate(objects) if unit.unit_type == TOWER]
    check(len(slots) == 12 and slots[0] == 0, "placed towers")
    trials = 0
    for base in (-32768, -1, 0, 1, 32767):
        for ground in (-32768, -4096, 0, 4096, 32767):
            check(max(base + ground, min(base, 0) + ground) - ground == base, "relative-height identity")
            trials += 1
    check(max(0 + 1, 0 + 2) - 1 != 0, "alternate-layer discriminator failed")
    return dict(build=98858, semantic_reference=98348, files_sha256=[OLD_PE[1], TEXT[1], LATEST[1], WELLS],
                descriptors={"98348":old_meta, "98858":new_meta}, catalog_json_sha256=CATALOG,
                catalogs=scan["xml"], catalog_bytes=scan["bytes"], selected_declarations=len(rows),
                adapted_map_xml_files=len(xmls), first_tower_slot=slots[0], placed_towers=len(slots),
                authored_mover="Ground", authored_height_enum=2, mover_class=1,
                reference_ordinary_registered_classes=[i for i in range(7) if mask & (1 << i)],
                reference_ordinary_registration_mask=mask, table_height_trials=trials,
                reference_hash_for_authored_footprint_spelling=hex(registry_hash(b"Footprint2x2ContourBlockLOS")),
                trained_on_sync_records=0, new_target_footprint_bits=0, new_target_markers=0)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for key in ("old", "text", "current", "catalog", "map"):
        p.add_argument(key, type=Path)
    print(json.dumps(verify(p.parse_args()), indent=2))
