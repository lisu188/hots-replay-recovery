"""Resolve the current normal-creation catalog branch for TEN's four opening heroes."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import md5, sha256
import json
from pathlib import Path
from struct import unpack
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from dispatch_layout_98785 import fingerprints
from dispatch_layout_98858 import LATEST
from first_sync_state_98858 import OLD_INDEX, NEW_INDEX
from lift_protocol_98785 import Image, OLD_PE, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_collision import FIELDS, MODIFIER_MEMBERS, collision_mask, enumerators
from opening_footprint import FOOTPRINT_MEMBERS, resolved_links, verify_native
import opening_hidden_bit as hidden
from opening_missile_flag import missile, native as flag_labels
from opening_unit_radii import CORE, HEROES, MEMBER_SET, PROJECTION, check, index_nodes
from repair_unit_tags import pack
from spatial_births_98858 import HEROES as HERO_TYPES
from unit_spatial_descriptor import advance, descriptor, small_handle
from verify_script_sync_words import script_closure
from well_resources_98785 import WELLS

BIRTHS = "1f07d5fe43b5bf6ba687dcac6c101f2da853658701859e56f5f4b1077f5f10c5"


def inventory(path, expected):
    raw = path.read_bytes()
    check(sha256(raw).hexdigest() == expected, "Wrong content inventory")
    return {p:(h,int(n)) for p,h,n in (ln.split("\t") for ln in raw.decode("utf-8-sig").splitlines())}


def key(raw):
    return md5(raw).hexdigest(),len(raw)


def include_manifests(old_delta, new_delta, current, files, catalog):
    final = {}
    for path, digest in [(old_delta,"e8936ca6ad4c1d0132ff7cae9b4a05fa6e7ba57b3850b0af6584b17406f6ed39"),
                         (new_delta,"3e97a58372866559350396bd00b40902e4a83c06e05be4d052d8cad76e91ef71")]:
        data = path.read_bytes()
        check(sha256(data).hexdigest()==digest,"Wrong full MNDX delta")
        for line in data.decode("utf-8-sig").splitlines():
            path,_,_,ckey,size = line.split("\t")
            if path.endswith("/gamedata.xml"):
                check(path in files and ckey != "-", "New or removed manifest")
                final[path] = ckey,int(size)
    for name,value in final.items():
        raw = (current/name).read_bytes()
        check(key(raw)==value, "Current manifest differs")
        root = ET.fromstring(raw)
        check(root.tag=="Includes" and all(c.tag=="Catalog" and set(c.attrib)=={"path"}
              and not len(c) and (name.rpartition("/")[0]+"/"+c.attrib["path"].lower()) in catalog for c in root),
              "Unhandled include outside current catalog")
    return len(final)


def old_cohort(archive, expected, old, source):
    """Revalidate the exhaustive old selector and every CKey before inheriting a result."""
    data = {}
    hashes = []
    with ZipFile(archive) as arch:
        for name in arch.namelist():
            raw = arch.read(name)
            digest = sha256(raw).hexdigest()
            check(digest == source[name]["sha256"] and len(raw) == source[name]["bytes"], name)
            hashes.append((name,digest))
            if name in old:
                check(key(raw) == old[name], name)
                data[name] = raw
            else:
                check(name.endswith("/gamedata.xml") and ET.fromstring(raw).tag == "Includes",
                      "Unclassified old catalog outside GameData directory")
    check(sha256(json.dumps(sorted(hashes),separators=(",",":")).encode()).hexdigest() == expected,
          "Incomplete 98348 catalog cohort")
    return data


def inspect_catalog(raw, name, unit_nodes, footprints, modifiers, labels):
    root = ET.fromstring(raw)
    if root.tag != "Catalog":
        check(not any(n.tag.startswith(("CUnit","CFootprint")) or n.tag in FIELDS for n in root.iter()),
              "Unexpected declaration outside Catalog")
        return
    unit_nodes.extend((name,n) for n in root if n.tag.startswith("CUnit"))
    footprints.extend(n.attrib for n in root.iter("CFootprint"))
    for field in FIELDS:
        fields = list(root.iter(field))
        check(raw.lower().count(field.lower().encode()) == len(fields), "Unclassified modifier mention")
        for n in fields:
            check(set(n.attrib) == {"index","value"} and n.get("index") in labels
                  and n.get("value") in ("0","1") and not len(n), "Unclassified collision modifier")
            modifiers[field] += 1


def catalogs(a, old, new, collision_labels):
    old_data = a.projection.read_bytes()
    check(sha256(old_data).hexdigest() == PROJECTION, "Unexpected XML projection")
    source = {r["path"]:r for r in json.loads(old_data)["source_files"] if r["kind"] == "XML"}
    old_xml = {n:k for n,k in old.items() if "/gamedata/" in n and n.endswith(".xml")}
    current_xml = {n:k for n,k in new.items() if "/gamedata/" in n and n.endswith(".xml")}
    check(len(source) == 5575 and set(old_xml) <= source.keys(), "Old corpus coverage mismatch")
    old_members = {}
    for path, digest in [(a.units,MEMBER_SET),(a.modifiers,MODIFIER_MEMBERS),(a.footprints,FOOTPRINT_MEMBERS)]:
        old_members.update(old_cohort(path,digest,old_xml,source))
    changed = {n for n,k in current_xml.items() if old_xml.get(n) != k}
    old_nodes,footprints,counts = [],[],Counter()
    for n in (old_members.keys() & current_xml.keys()) - changed:
        inspect_catalog(old_members[n],n,old_nodes,footprints,counts,collision_labels)
    for n in sorted(changed):
        body = (a.changed/n).read_bytes()
        check(key(body) == current_xml[n],"Current catalog content differs")
        inspect_catalog(body,n,old_nodes,footprints,counts,collision_labels)
    check(len(changed) == 53 and sum(current_xml[n][1] for n in changed) == 9893439, "Current delta differs")
    manifests = {n for n in source.keys()-old_xml.keys() if n.endswith("/gamedata.xml")}
    check(len(manifests)==63 and all(source[n]["xml_root"]=="Includes" for n in manifests),"Old include set differs")
    modified_includes = include_manifests(a.old_delta,a.new_delta,a.includes,manifests,current_xml)
    return old_nodes,footprints,counts,len(current_xml),len(changed),modified_includes


def original_enums(image, labels, rva):
    actual = []
    for i in range(len(labels)):
        j,ptr,size = unpack("<QQQ",image.read(rva+24*i,24))
        check(i == j and 0 < size < 80, "Different current enum table")
        actual.append(image.read(ptr-image.base,size).decode("ascii"))
    check(actual == labels,"Current original enum differs from the semantic reference")


def inputs(a, index, dialect):
    with closing(MPQArchive(a.wells)) as archive:
        check(sha256(a.wells.read_bytes()).hexdigest() == WELLS, "Wrong wells map")
        entries = read_member(archive,"(listfile)").decode().splitlines()
        xml = {p:read_member(archive,p) for p in entries if p.lower().endswith(".xml")}
        scripts = [p for p in entries if p.lower().endswith(".galaxy")]
        check([p.lower() for p in scripts] == ["mapscript.galaxy"],"Unexpected map scripts")
        main = read_member(archive,scripts[0])
    candidates = defaultdict(list)
    for n,value in index.items():
        if n.endswith(".galaxy"):
            body = (a.scripts/n).read_bytes()
            check(key(body) == value, "Current script content differs")
            candidates[Path(n).name].append(body)
    closure = script_closure(main,{n:ls[0] for n,ls in candidates.items() if len(ls)==1})
    check(set(closure)==set(hidden.LIBRARIES),"Different Dragon includes")
    found = set()
    for name,body in dict(closure,mapscript=main).items():
        for owner,ident,_ in hidden.script_uses(name,body.decode("utf-8-sig")):
            found.add((name,owner,ident))
        check(all(field.lower().encode() not in body.lower() for field in FIELDS),
              "Script refers to collision modifier")
    check(found==hidden.ALLOWED,"Unaccounted script use of hidden state")
    for library,owner,line in [
        ("gamelib.galaxy","auto_libGame_gf_SpawnHero_TriggerFunc","libNtve_gf_CreateUnitsAtPoint2(1, libGame_gv_players[lp_heroIndex].lv_heroData.lv_unitType, c_unitCreateIgnorePlacement, lp_player, lp_spawnLocation, null);"),
        ("nativelib.galaxy","libNtve_gf_CreateUnitsAtPoint2","UnitCreate(lp_count, lp_type, lp_flags, lp_player, lp_p, PointGetFacing(lp_p), lp_creatorUnit);")]:
        text = closure[library].decode("utf-8-sig")
        owners = [f for f,l in zip(hidden.functions(text),text.splitlines(),strict=True) if l.strip()==line]
        check(owners == [owner],"Ordinary hero creation path differs")
    nodes,feet,mods = [],[],Counter()
    for n,raw in xml.items():
        inspect_catalog(raw,"map/"+n,nodes,feet,mods,dialect)
    check(not mods,"Wells map changes collision modifiers")
    return nodes,feet,len(closure),len(found)


def verify(a):
    old,new = inventory(a.old_index,OLD_INDEX),inventory(a.new_index,NEW_INDEX)
    flags = flag_labels(a.old_pe,a.text)
    collision,providers = enumerators(a.old_pe,a.text)
    setters = verify_native(a.old_pe,a.text)
    old_image = hidden.Image(pinned(a.old_pe,hidden.PE),pinned(a.text,hidden.TEXT))
    hide = hidden.native(old_image)
    latest = Image(pinned(a.new_pe,LATEST))
    original_enums(latest,flags,0x2bf80f8)
    original_enums(latest,collision,0x2bf7a58)
    lookup = fingerprints(a.old_pe,a.new_pe,OLD_PE,LATEST)
    current_sites = {hex(addr):hex(lookup(addr)[0]) for addr in [0x9a8660,0x99ac00,0x9bbb89]}
    nodes,feet,counts,catalog_count,changed,modified_includes = catalogs(a,old,new,collision)
    map_nodes,map_feet,includes,hide_uses = inputs(a,new,collision)
    feet.extend(map_feet)
    check([f for f in feet if not f.get("id")] == [{"default":"1"}], "Unexpected unnamed footprint")
    check(counts[FIELDS[0]] == 0, "Catalog now adds a collision category")
    active = index_nodes([(n,u) for n,u in nodes if n.startswith((CORE,HEROES))]+map_nodes)
    all_types = index_nodes(nodes+map_nodes)
    check(missile(all_types,"MISSILE",flags)==1 and
          collision_mask(all_types,"MedicMedivacDropship",collision)==1<<24,
          "Current positive missile or flying unit missing")
    raw = a.births.read_bytes().replace(b"\r\n",b"\n")
    check(sha256(raw).hexdigest()==BIRTHS,"Unexpected births ledger")
    births = json.loads(raw)["ten"]["post_zero_heroes"]
    check({row["unit"] for row in births}==set(HERO_TYPES),"Different four hero types")
    rows = []
    for row in births:
        hero = row["unit"]
        def fields(index):
            return missile(index,hero,flags),collision_mask(index,hero,collision),resolved_links(index,hero)
        m,c,fp = fields(active)
        check((m,c,fp) == fields(all_types) and not m and 0<c<1<<24 and fp==("",""),
              "Unexpected hero flag, collision categories, or footprint")
        native_bytes = descriptor(pack(row["index"],row["recycle"],22),row["owner"],*row["authored_xy_fixed4096"],
                                  row["radius_fixed4096"],collision_flags=c,state38=0,type_de=0,state4c=0,state3c=0,state41=0)
        check(native_bytes.hex()==row["live_descriptor_value"] and row["live_descriptor_mask"]=="ffffff0fffffffffffffffff",
              "Changed descriptor outside four flags")
        handle = small_handle(*row["cell"],0,0)
        check(handle==int(row["empty_non_deferred_grid_handle"],16),"Conditional handle differs")
        term = advance(0,native_bytes,handle)
        for initial in (0,0xdeadbeef,0xffffffff):
            reg = initial
            for byte in native_bytes + handle.to_bytes(4,"little"):
                reg ^= byte
                for _ in range(8):
                    reg = (reg>>1) ^ (0xedb88320 if reg&1 else 0)
            check(advance(initial,native_bytes,handle)==reg,"Physical operation fold differs")
        rows.append(dict(unit=hero,loop=row["loop"],unit_index=row["index"],base_collision=hex(c),
                         collision_categories=[n for i,n in enumerate(collision) if c & (1<<i)],
                         missile=m,footprint=list(fp),ordinary_creation_flag_nibble=0,
                         ordinary_descriptor=native_bytes.hex(),empty_immediate_handle=hex(handle),
                         ordinary_fold_from_zero_raw=hex(term)))
    return dict(build=98858,original_pe_sha256=LATEST[1],catalog_index_sha256=NEW_INDEX,
                birth_receipt_sha256=BIRTHS,old_semantic_reference=98348,
                recovered_old_footprint_setter_callers=len(setters),
                recovered_old_direct_hide_callers=hide["hide_callers"],registered_old_collision_providers=providers["registered_classes"],
                current_original_enum_rows=[len(flags),len(collision)],current_enum_rvas=["0x2bf80f8","0x2bf7a58"],
                corresponding_unwind_locations_without_instruction_identity=current_sites,
                game_data_catalogs=catalog_count,changed_catalogs=changed,modified_or_added_bytes=9893439,
                include_manifests=63,changed_include_manifests=modified_includes,
                collision_modifier_entries={k:counts[k] for k in FIELDS},named_footprint_declarations=sum(bool(f.get("id")) for f in feet),
                class_default_footprints=1,wells_map_sha256=WELLS,
                included_galaxy_libraries=includes,allowed_hidden_helper_references=hide_uses,
                unclassified_hidden_helper_references=0,ordinary_hero_creations=rows,
                conditions=["98348 creation and spatial semantics carry to 98858",
                            "selected live type and catalog are the recorded hero at first insertion",
                            "registered catalog modifiers govern collision overrides",
                            "empty footprint lookup misses and no instance footprint override is installed",
                            "no extra native hide, order, effect or direct instance write intervenes",
                            "the per-operation handle and CRC terms require immediate insertion into an empty cell"],
                live_instance_flags_observed=False,spatial_history_reconstructed=False,first_sync_verified=False)


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("old_pe","text","new_pe","old_index","new_index","projection","units","modifiers",
                  "footprints","changed","scripts","wells","births","old_delta","new_delta","includes"):
        parser.add_argument(field,type=Path)
    print(json.dumps(verify(parser.parse_args()),indent=2))
