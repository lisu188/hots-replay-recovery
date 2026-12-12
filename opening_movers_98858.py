"""Resolve the authored mover of every opening placement with an unknown footprint bit."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from dispatch_layout_98858 import LATEST
from hero_spatial_flags_98858 import catalogs, inputs, inventory, OLD_INDEX, NEW_INDEX
from lift_protocol_98785 import Image, check, pinned
from opening_unit_radii import CORE, HEROES, TRY_MODE, index_nodes
from opening_footprint import resolved_links
from spatial_register_98858 import enum, material
from tower_layer_98858 import registry_hash


def mover(index, unit):
    seen = set()
    value = None
    while unit not in seen:
        seen.add(unit)
        check(index[unit], "missing CUnit declaration")
        parents = {n.get("parent") for _, n in index[unit] if n.get("parent")}
        check(len(parents) <= 1, "conflicting parents")
        fields = set()
        for _, n in index[unit]:
            for entry in n.findall("Mover"):
                check(set(entry.attrib) == {"value"} and not len(entry), "unclassified mover expression")
                fields.add(entry.get("value"))
        check(len(fields) <= 1, "conflicting mover")
        if value is None and fields:
            value, = fields
        if unit is None:
            check(value is not None, "no mover field supplied by class defaults")
            return value
        unit = next(iter(parents), None)
    raise ValueError("cyclic inheritance")


def verify(a):
    img = Image(pinned(a.exe, LATEST))
    collision = enum(img, 0x2bf7a58, 32)
    previous, current = inventory(a.old_index, OLD_INDEX), inventory(a.new_index, NEW_INDEX)
    nodes, feet, _, nxml, ndelta, _ = catalogs(a, previous, current, collision)
    mapped, map_feet, _, _ = inputs(a, current, collision)
    active = index_nodes([(p,n) for p,n in nodes if p.startswith((CORE,HEROES))] + mapped)
    wide = index_nodes([(p,n) for p,n in nodes if p != TRY_MODE] + mapped)
    ledger = json.loads(material(a.ledger,"2a118d87ed1664d69dfd60a83f28cd0168b4639065741ae2c84bae17ca48344d"))
    cohorts = Counter(row["unit"] for row in ledger if row["known_bits"] == 95)
    check(len(cohorts) == 37 and sum(cohorts.values()) == 154, "different opening cohort")
    values = {}
    counts = Counter()
    declared = {n["id"] for n in feet + map_feet if n.get("id")}
    hashes = {name:registry_hash(name.encode("ascii")) for name in declared}
    multiplicities = Counter(hashes.values())
    live = Counter()
    for unit, slots in sorted(cohorts.items()):
        value = mover(active, unit)
        check(value == mover(wide, unit), "additional package changes mover for " + unit)
        values[unit] = dict(mover=value, placements=slots)
        counts[value] += slots
        link, _ = resolved_links(active, unit)
        check(link in declared, "missing live footprint")
        live[link] += slots
    return dict(build=98858, current_catalogs=nxml, changed_xmls=ndelta,
                qualified_placements=sum(counts.values()), authored_movers=counts,
                named_footprints=len(declared), colliding_named_hashes=sum(n>1 for n in multiplicities.values()),
                unique_named_live_lookup_keys={link:dict(placements=count, hash_for_authored_bytes=hex(hashes[link]),
                    catalog_names_with_hash=multiplicities[hashes[link]]) for link,count in sorted(live.items())},
                unit_types=values, new_target_footprint_bits=0, new_target_sync_markers=0)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for arg in ("exe","old_index","new_index","projection","units","modifiers","footprints","changed","scripts",
                "wells","old_delta","new_delta","includes","ledger"):
        p.add_argument(arg, type=Path)
    print(json.dumps(verify(p.parse_args()), indent=2))
