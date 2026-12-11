"""Constrain the first four TEN hero insertions on the current Dragon Shire layout."""
import argparse
from collections import Counter
from contextlib import closing
from fractions import Fraction
from hashlib import md5, sha256
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from first_sync_state_98858 import NEW_INDEX
from hero_revive_wire import STOCK
from lift_protocol_98785 import pinned
from mod_word_98858 import require
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import EXPECTED, ROOT
from opening_birth_wire import target_protocol
from opening_unit_radii import index_nodes, resolve_radius
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_unit_tags import pack
from unit_spatial_descriptor import LAYOUT, position_fields, small_handle
from verify_unit_spatial_descriptor import verify as native
from well_resources_98785 import WELLS


TRACKER = (14612,"4fb2990a2c35b1199fca861e86bbc98ed4e1d1abd01d1791d8d06ad6e462efce")
HEROES = {"HeroFaerieDragon":"brightwing", "HeroGreymane":"genn", "HeroKaelthas":"kaelthas",
          "HeroAnubarak":"anubarak"}
GAMELIB = "mods/heroesdata.stormmod/base.stormdata/triggerlibs/gamelib.galaxy"


def points(package, digest):
    require(sha256(package.read_bytes()).hexdigest() == digest,"Map differs")
    with closing(MPQArchive(package)) as arc:
        nodes = ET.fromstring(read_member(arc,"Objects"))
    result = {}
    for node in nodes.iter("ObjectPoint"):
        if node.get("Type") == "StartLoc":
            label = node.get("Name","")
            if label.startswith("Start Location Player "):
                owner = int(label.split()[-1])
                require(owner not in result,"Duplicate authored player start")
                result[owner] = tuple(Fraction(v) for v in node.attrib["Position"].split(",")[:2])
    require({1,2,6,7} <= set(result),"Missing one of the four opening player starts")
    return result


def census(rows):
    births,changes = [],[]
    kinds = Counter()
    initial = {}
    first_position = None
    for ordinal,e in enumerate(rows):
        k,t = e["_eventid"],e["_gameloop"]
        if k == 8:
            require(t > 64,"Found an earlier position sample")
            first_position = t
            break
        if t > 64:
            continue
        kinds[k] += 1
        if k in (1,3):
            key = e["m_unitTagIndex"],e["m_unitTagRecycle"]
            if k == 1:
                require(key not in initial,"Duplicate birth")
                initial[key] = (e["m_unitTypeName"].decode(),e["m_controlPlayerId"])
                births.append((t,*key,initial[key][0],initial[key][1],e["m_x"],e["m_y"]))
            else:
                name,owner = initial[key]
                changes.append((ordinal,t,name,owner,e["m_controlPlayerId"]))
    require(not any(kinds[k] for k in (2,4,6,7,8,12)), "Unexpected lifetime or position event before first sync")
    return births,changes,kinds,first_position


def physical(path, digest, build):
    proto = load_protocol(41810) if build == 41810 else target_protocol()
    pinned(path,(635140 if build == 41810 else EXPECTED[digest],digest))
    with closing(MPQArchive(path)) as arc:
        head = proto.decode_replay_header(arc.header["user_data_header"]["content"])
        version = head["m_version"]
        require((version["m_build"],version["m_baseBuild"],head["m_dataBuildNum"]) == (build,)*3,"Wrong build")
        if build == 98858:
            require(head["m_ngdpRootKey"]["m_data"].hex() == ROOT,"Unexpected root")
            setup = proto.decode_replay_details(read_member(arc,"replay.details"))
            require(setup["m_cacheHandles"][-1][8:].hex() == STOCK,"Not stock Dragon")
        raw = read_member(arc,"replay.tracker.events")
    return census(proto.decode_replay_tracker_events(raw))


def measure(births, starts):
    population = Counter((x//2,y//2) for *_,x,y in births)
    heroes = []
    extras = []
    for tick,index,recycle,name,owner,x,y in births:
        if tick == 0:
            continue
        if name.startswith("Hero"):
            match, = [slot for slot,(ax,ay) in starts.items() if ax >= 0 and ay >= 0 and (int(ax),int(ay)) == (x,y)]
            heroes.append(dict(loop=tick, unit=name, owner=owner, index=index, recycle=recycle,
                               authored_start_slot=match,cell=[x//2,y//2], births_in_cell=population[x//2,y//2]))
        else:
            extras.append(dict(unit=name,loop=tick,cell=[x//2,y//2]))
    return dict(birth_count=len(births), post_zero_heroes=heroes, other_post_zero_births=extras,
                birth_cell_occupancy_histogram=dict(sorted(Counter(population.values()).items())))


def verify(old_pe, static_text, source, prefix, wells, stock, inventory, libraries, roster, controls):
    prior = native(old_pe,static_text)
    raw = inventory.read_bytes()
    require(sha256(raw).hexdigest() == NEW_INDEX,"Wrong build inventory")
    metadata = {p:(h,int(n)) for p,h,n in (s.split("\t") for s in raw.decode("utf-8-sig").splitlines())}
    def member(base, name):
        body = (base/name).read_bytes()
        require((md5(body).hexdigest(),len(body)) == metadata[name],"Current asset differs")
        return body
    game = member(libraries,GAMELIB)
    for phrase in [b"lv_spawnPoint = PlayerStartLocation(lv_slot);",
                   b"libGame_gf_SpawnHero(lv_itPlayer, lv_itPlayer, libGame_gv_players[lv_itPlayer].lv_spawnPoint);",
                   b"c_unitCreateIgnorePlacement, lp_player, lp_spawnLocation, null);"]:
        require(phrase in game,"Current hero spawn path differs")
    starts = points(wells,WELLS)
    retail = points(stock,STOCK)
    source_births,_,_,first_record = physical(source,SOURCE,41810)
    dst_births,_,_,_ = census(target_protocol().decode_replay_tracker_events(pinned(prefix,TRACKER)))
    require(source_births == dst_births and all(starts[k] == retail[k] for k in (1,2,6,7)),
            "Source, projected or stock opening start points differ")
    target = measure(dst_births,starts)
    with closing(MPQArchive(wells)) as arc:
        catalog_names = [name for name in read_member(arc,"(listfile)").decode().splitlines()
                         if "gamedata" in name.lower() and name.lower().endswith(".xml")]
        map_nodes = [(name,n) for name in catalog_names
                     for n in ET.fromstring(read_member(arc,name)).findall("CUnit") if n.get("id") in HEROES]
    for h in target["post_zero_heroes"]:
        hero = h["unit"]
        short = HEROES[hero]
        path = f"mods/heroesdata.stormmod/base.stormdata/gamedata/heroes/{short}data/{short}data.xml"
        nodes = [(path,n) for n in ET.fromstring(member(roster,path)).findall("CUnit") if n.get("id") == hero]
        radius = resolve_radius(index_nodes(nodes+map_nodes),hero)["radius_fixed4096"]
        x,y = (v*4096 for v in starts[h["authored_start_slot"]])
        require(x.denominator == y.denominator == 1 and radius <= 0x3c00,"Unknown grid branch")
        value,cx,cy = position_fields(pack(h["index"],h["recycle"],22),h["owner"],int(x),int(y))
        require([cx,cy] == h["cell"] and h["births_in_cell"] == 1,"Hero cell has a competing tracked birth")
        value |= (((radius+1023)//1024)&15)<<24
        h.update(radius_fixed4096=radius, authored_xy_fixed4096=[int(x),int(y)],
                 live_descriptor_value=LAYOUT.pack(value,cx,cy,radius).hex(),
                 live_descriptor_mask=LAYOUT.pack(0x0fffffff,0xffff,0xffff,0xffffffff).hex(),
                 empty_non_deferred_grid_handle=hex(small_handle(cx,cy,0,0)))
    paths = {sha256(p.read_bytes()).hexdigest():p for p in controls}
    require(paths.keys() == EXPECTED.keys(),"Wrong stock cohort")
    group = []
    for key,path in sorted(paths.items()):
        births,changes,_,first = physical(path,key,98858)
        row = measure(births,retail)
        current_starts = [(h["loop"],h["cell"]) for h in row["post_zero_heroes"]]
        require(current_starts == [(h["loop"],h["cell"]) for h in target["post_zero_heroes"]] and
                all(h["births_in_cell"] == 1 for h in row["post_zero_heroes"]),"Stock hero cell or order differs")
        row.update(sha256=key,first_position_batch_loop=first, owner_transitions=[
            dict(loop=t,unit=n,old_owner=o,new_owner=v) for _,t,n,o,v in changes])
        group.append(row)
    return dict(stock_map_sha256=STOCK,wells_sha256=WELLS,catalog_inventory_sha256=NEW_INDEX,
                old_spatial_comparisons=prior["crc_differential_cases"],
                original_ten_first_position_batch_loop=first_record, projected_tracker_sha256=TRACKER[1],
                ten=target, stock_controls=group, verified_ten_spatial_accumulator=None)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("old_pe","static_text","source","prefix","wells","stock","inventory","libraries","roster"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("controls",type=Path,nargs=5)
    print(json.dumps(verify(**vars(cli.parse_args())),indent=2))
