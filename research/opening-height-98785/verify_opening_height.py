"""Verify the placed height source and catalog footprint links for TEN's opening."""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import md5, sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_footprint import footprint_ids, resolved_links
from opening_unit_radii import CORE, HEROES, check, index_nodes, map_catalogs, projected_catalogs
from verify_dispatch_group_native import PE, TEXT, TEXT_RVA, pinned
from verify_placed_spatial_flags import native


MAP = "0aecf5c80bce7b34581e0ba4665cd5cbfb76910d9f7bd3f546ef253efa1e4d35"
LEDGER = "2a118d87ed1664d69dfd60a83f28cd0168b4639065741ae2c84bae17ca48344d"
TSV = "e8936ca6ad4c1d0132ff7cae9b4a05fa6e7ba57b3850b0af6584b17406f6ed39"
RECOMPUTE = {
    0xa2df50:"33db", 0xa2dfbf:"895de0", 0xa2e3db:"418b470c418b5728",
    0xa2e454:"c1ea02894dd8f6c2017407418b47148945e0418b4724488d4dc0",
    0x9bb0f3:"41bf2000000041b818000000",
    0x9bb1e9:"418bc7f6433a02410f44c0488b04184883e0e08b904c0100004103552089536c895370",
    0x99ac8f:"f6433a02b820000000b9180000000f44c1488b04184883e0e08b804c01000039436c0f94c0",
    0x99003e:"33f6488d05a987d101488903488d4b6048c743181000000033c048c7432010000000488973284889733048894338894340c64344108943466689734a",
    0x9900b5:"c783a000000000001000", 0x99ac6c:"f6433f01754480bba300000009733b",
}


def verify(executable, section, projection, units, footprints, gate, candidate, past_ledger, delta, new_dir):
    labels = native(executable,section)
    text = pinned(section,TEXT)
    for rva, encoded in RECOMPUTE.items():
        expected = bytes.fromhex(encoded)
        check(text[rva-TEXT_RVA:rva-TEXT_RVA+len(expected)]==expected, "Wrong native height window")
    check(labels[2]=="HeightOffset" and labels[5]=="ForcePlacement", "Wrong placed flag table")
    check(sha256(candidate.read_bytes()).hexdigest()==MAP and sha256(past_ledger.read_bytes()).hexdigest()==LEDGER
          and sha256(delta.read_bytes()).hexdigest()==TSV, "Wrong map, opening descriptor ledger or root delta")
    files, historical = projected_catalogs(projection, units)
    authored, old_map_nodes = map_catalogs(gate)
    known_ids = footprint_ids(files, footprints, gate)
    prior = json.loads(past_ledger.read_bytes())
    counts = Counter(row["unit"] for row in prior)
    check(len(prior)==172 and counts==authored+Counter(TownMercCampCaptureBeacon=5, DragonballCaptureBeacon=2),
          "Unexpected map and ledger")
    with closing(MPQArchive(candidate)) as current, closing(MPQArchive(gate)) as original:
        objects = read_member(current,"Objects")
        check(objects==read_member(original,"Objects") and read_member(current,"DocumentInfo")==
              read_member(original,"DocumentInfo"), "Placement or dependency changed")
        placed = list(ET.fromstring(objects).iter("ObjectUnit"))
        flags = Counter(tuple((f.tag,f.get("Index"),f.get("Value")) for f in unit) for unit in placed)
        check(flags=={():58,(("Flag","ForcePlacement","1"),):107}, "Unexpected placed height or other authored flag")
        current_map_nodes = []
        for name in read_member(current,"(listfile)").decode().splitlines():
            if name.lower().endswith(".xml"):
                parsed = ET.fromstring(read_member(current,name))
                if parsed.tag=="Catalog":
                    check(not list(parsed.iter("CFootprint")), "Map introduces a new footprint declaration")
                    current_map_nodes.extend(("candidate/"+name, u) for u in parsed if u.tag.startswith("CUnit"))
    delta_rows = [line.split("\t") for line in delta.read_text().splitlines()]
    active_changes = {n:(nc,int(ns)) for n,oc,sz,nc,ns in delta_rows
                      if n.startswith((CORE,HEROES)) and n.endswith(".xml") and nc}
    check(not any(n.startswith((CORE,HEROES)) and n.endswith(".xml") and not nc
                  for n,_,_,nc,_ in delta_rows), "An active XML file was removed")
    receipt = json.loads((new_dir/"members.json").read_bytes())
    check(receipt["root_md5"]=="3df8639047d04a9cdb8b3afdae20a3d8" and receipt["blocked_http_attempts"]==0 and
          len(active_changes)==len(receipt["members"]) and {r["casc_path"] for r in receipt["members"]}==
          set(active_changes), "Current XML extraction differs")
    old_active = [(p,n) for p,n in historical if p.startswith((CORE,HEROES))]
    latest = [(p,n) for p,n in old_active if p not in active_changes]
    old_active_definitions = {}
    with ZipFile(footprints) as old_fp:
        for path in old_fp.namelist():
            if path.startswith((CORE,HEROES)):
                old_active_definitions[path] = [ET.tostring(node) for node in ET.fromstring(old_fp.read(path)).iter("CFootprint")]
    current_definitions = {p:v for p,v in old_active_definitions.items() if p not in active_changes}
    for member in receipt["members"]:
        name = member["casc_path"]
        raw = (new_dir/"members.private"/name).read_bytes()
        check((md5(raw).hexdigest(),len(raw)) == active_changes[name]
              and sha256(raw).hexdigest()==member["sha256"], "Wrong current content")
        root = ET.fromstring(raw)
        check(root.tag!="Includes","Changed include source")
        current_definitions[name] = [ET.tostring(node) for node in root.iter("CFootprint")]
        latest.extend((name,n) for n in root if n.tag.startswith("CUnit"))
    old_tree, new_tree = index_nodes(old_active+old_map_nodes), index_nodes(latest+current_map_nodes)
    pairs = {name:resolved_links(new_tree,name) for name in counts}
    check(pairs=={name:resolved_links(old_tree,name) for name in counts}, "Changed inherited footprint")
    def selected(definitions):
        used = {value for pair in pairs.values() for value in pair if value}
        result = {k:[] for k in used}
        for path, declarations in definitions.items():
            for raw in declarations:
                node_id = ET.fromstring(raw).get("id")
                if node_id in result:
                    result[node_id].append((path,raw))
        check(all(result.values()), "Missing active base footprint declaration")
        return {key:sorted(items) for key,items in result.items()}
    check(selected(old_active_definitions)==selected(current_definitions), "A named opening footprint declaration changed")
    categories = Counter()
    for unit,num in counts.items():
        live,dead = pairs[unit]
        check(all(link in known_ids for link in (live,dead) if link), "Missing named footprint declaration")
        categories["live_and_dead" if live and dead else "live_only" if live else "none"] += num
    counts_by_type = {name:dict(slots=num, live=pairs[name][0], dead=pairs[name][1])
                      for name,num in sorted(counts.items())}
    check(categories==dict(live_only=130,live_and_dead=24,none=18)
          and all(pairs[r["unit"]][0] and r["known_bits"]==95 or not pairs[r["unit"]][0]
                  and r["known_bits"]==96 for r in prior), "Unexpected footprint partition")
    return dict(binary_build=98348,binary_sha256=PE[1],binary_bytes=PE[0],static_text_sha256=TEXT[1],
                native_height_windows=len(RECOMPUTE),candidate_build=98785,candidate_sha256=MAP,
                old_catalog_xml_by_canonical_projection=len(files),changed_active_xml_read=len(active_changes),
                placed_map_slots_without_height_offset=len(placed), nonzero_placement_height_overrides=0,
                authored_initial_height_difference_from_selected_base=0,
                opening_footprint_categories=dict(categories),opening_named_live_footprints=len({a for a,b in pairs.values() if a}),
                resolved_catalogs=counts_by_type, new_engine_equivalence_proved=False,
                first_target_crc=None, proven_dynamic_footprint_slots_added=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("executable","section","projection","units","footprints","gate","candidate","past_ledger","delta","new_dir"):
        cli.add_argument(name,type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())),indent=2))
