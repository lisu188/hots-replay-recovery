"""Verify the latest named-script and recorded option constraints on the visibility operand."""
import argparse
from contextlib import closing
from hashlib import md5, sha256
import json
from pathlib import Path
from struct import pack
from zlib import crc32

from dispatch_contribution_98858 import OPENING
from dispatch_layout_98785 import OLD_TABLE, check_table
from first_sync_constraints_98785 import rank
from lift_protocol_98785 import Image, OLD_PE, pinned
from mod_word_98858 import NEW, ROOTS, require
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from portable_sync_98348 import decode_sync, encode_sync
from predict_camp_captures import SOURCE
from project_resource_setup_98785 import render
from protocol_loader import load_protocol
from verify_script_sync_words import raw_word, script_closure
from verify_sync_history_cadence import native as history_reference
from verify_world_visibility import CALL, SCAN, native
from well_resources_98785 import WELLS


OLD_INDEX = "dbcbedbcbfe2e98919c52ef8cc49e312736310e7d50c3dc88ea396941c9084ac"
NEW_INDEX = "d8774f6488b50ce60ac2648ab84adace098b42f03f4f9d8248c47cdb0ae8afe5"
PARTS = "4e63e4e1ababb24c5d36a052102f2f383f23ba932c7c0d9bbe979afd23a850b7"


def galaxy(path, expected):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == expected,"Unexpected scoped CASC inventory")
    rows = (line.split("\t") for line in raw.decode("utf-8-sig").splitlines())
    return {name:(ckey,int(n)) for name,ckey,n in rows if name.endswith(".galaxy")}


def visibility(old_index, new_index, old_scan, changed, libraries, wells):
    before, after = galaxy(old_index, OLD_INDEX), galaxy(new_index, NEW_INDEX)
    require(before.keys() == after.keys() and len(after) == 215, "Named script cohort changed")
    raw = old_scan.read_bytes()
    require(sha256(raw.replace(b"\r\n",b"\n")).hexdigest() ==
            "4eb9d356446f9bddc6a06a796b07ac18a4d2198643d32fa98e3969df31f0e3a0", "Old scan changed")
    report = json.loads(raw)
    require(report["source_sha256"] == SCAN and report["scripts_scanned"] == 215 and not report["errors"],
            "Incomplete old scan")
    changed_paths = [k for k in before if before[k] != after[k]]
    old_hits = {r["name"].lower():r for r in report["members"]}
    hits = {name for name, row in old_hits.items() if name not in changed_paths and row["md5"] == before[name][0]}
    require(len(hits) == len(old_hits), "Prior callers changed")
    def content(path, name):
        body = path.read_bytes()
        require((md5(body).hexdigest(),len(body)) == after[name],"Current script CKey or size differs")
        return body
    for name in changed_paths:
        body = content(changed/name, name)
        if CALL.search(body):
            hits.add(name)
    require(sha256(wells.read_bytes()).hexdigest() == WELLS,"Wrong map")
    with closing(MPQArchive(wells)) as arc:
        root = read_member(arc,"MapScript.galaxy")
    sources = {}
    for path in libraries.rglob("*.galaxy"):
        name = path.relative_to(libraries).as_posix().lower()
        require(path.name.lower() not in sources,"Ambiguous library basename")
        sources[path.name.lower()] = content(path, name)
    closure = script_closure(root,sources)
    closure_hits = {name:len(CALL.findall(body)) for name,body in closure.items() if CALL.search(body)}
    return dict(named_current=len(after), unchanged_path_key_size=len(after)-len(changed_paths),
                reread_changed_paths=sorted(changed_paths), positive_named_paths=sorted(hits),
                custom_root_sha256=sha256(root).hexdigest(),included_libraries=len(closure),
                direct_custom_root_calls=len(CALL.findall(root)),visibility_references_in_closure=closure_hits)


def options(protocol, raw):
    rows = []
    for e in protocol.decode_replay_game_events(raw):
        if e["_gameloop"] > 64:
            break
        if e["_eventid"] == 7:
            rows.append((e["_gameloop"],e["_userid"]["m_userId"],e["m_syncChecksummingEnabled"]))
    require(rows and all(loop == 0 for loop,_,_ in rows) and len({u for _,u,_ in rows}) == len(rows),
            "Opening option position or owner differs")
    return rows


def fast_contribution(table):
    # Test every independent bit of the four other fields, the zero origin and a mixed tuple.
    cases = [(0,0,0,0), (0x12345678,0xabcdef01,0x80000000,0x87654321)]
    for field in range(4):
        for bit in range(32):
            trial = [0]*4
            trial[field] = 1 << bit
            cases.append(tuple(trial))
    slot_deltas = set()
    vector_deltas = set()
    enabled_slots = []
    for spatial,world0,flags,scalar in cases:
        traces = []
        for visible_operand in (0,0xffffffff):
            values = (spatial,visible_operand,world0,flags,scalar)
            accumulator = 0xffffffff
            for value in values:
                accumulator = raw_word(table,accumulator,value)
            slot = crc32(pack("<5I",*values))
            require(slot == accumulator ^ 0xffffffff,"Old table and zlib disagree on the five inputs")
            # Fast-mode 72-word branch. Report only the wire CRC, before any containing frame operation.
            vector = bytes([72])+pack(">I",slot)+bytes(71*4)
            traces.append((slot,crc32(vector)))
        enabled,disabled = traces
        enabled_slots.append(enabled[0])
        slot_deltas.add(enabled[0]^disabled[0])
        vector_deltas.add(enabled[1]^disabled[1])
    require(len(slot_deltas) == len(vector_deltas) == 1, "Visibility delta varies")
    spatial_rank = rank([x^enabled_slots[0] for x in enabled_slots[2:34]])
    require(spatial_rank == 32, "Unexpected rank for unknown spatial accumulator")
    return dict(other_field_cases=len(cases), slot0_xor_enabled_vs_disabled=hex(slot_deltas.pop()),
                count72_serialized_vector_crc_xor=hex(vector_deltas.pop()), spatial_operand_to_slot0_rank=spatial_rank)


def compare(prior_pe, prior_text, old_index, new_index, old_scan, changed, libraries, wells, source,
            parts, opening, controls):
    native_ref = native(prior_pe,prior_text)
    history = history_reference(prior_pe,prior_text)
    require(history["fast_counted_words"] == 72 and history["post_tick_fast_mode4_nonzero_capable_slots"] == [0],
            "Prior fast history branch differs")
    table = check_table(Image(pinned(prior_pe,OLD_PE)).read(OLD_TABLE,4096))
    scripts = visibility(old_index,new_index,old_scan,changed,libraries,wells)
    p = target_protocol()
    projected = options(p,pinned(opening, OPENING))
    require(sha256(parts.read_bytes()).hexdigest() == PARTS, "Unknown setup fragments")
    setup = json.loads(parts.read_bytes())
    def fog(desc):
        return desc["m_syncLobbyState"]["m_gameDescription"]["m_gameOptions"]["m_fog"]
    fog_samples = [fog(p.decode_replay_initdata(render(setup,x))) for x in [0,*[1<<i for i in range(32)],0xffffffff]]
    def recorded(path,key,build):
        proto = load_protocol(41810) if build == 41810 else p
        pinned(path,(635140 if build == 41810 else NEW[key],key))
        with closing(MPQArchive(path)) as arc:
            head = proto.decode_replay_header(arc.header["user_data_header"]["content"])
            version = head["m_version"]
            require((version["m_build"],version["m_baseBuild"],head["m_dataBuildNum"]) == (build,)*3,"Wrong build")
            if build == 98858:
                require(head["m_ngdpRootKey"]["m_data"].hex() == ROOTS[build], "Wrong root")
            setup = proto.decode_replay_initdata(read_member(arc,"replay.initData"))
            opts = options(proto,read_member(arc,"replay.game.events"))
            marker_bytes = read_member(arc,"replay.sync.events")
        records = decode_sync(marker_bytes)
        first = records[0]
        require(encode_sync(records) == marker_bytes and first.gameloop == 64 and first.event_id == 2,
                "Unexpected first marker")
        return opts, dict(checksum_option_true=sum(v for _,_,v in opts), checksum_option_false=sum(not v for _,_,v in opts),
                          fog=fog(setup),first_record_has_explicit_vector=first.words is not None,
                          first_u16=hex(first.value_u16),map_handle=setup["m_syncLobbyState"]["m_gameDescription"]["m_cacheHandles"][-1].hex())
    original, source_receipt = recorded(source,SOURCE,41810)
    require(original == projected and len(original) == 10 and set(fog_samples) == {source_receipt["fog"]},
            "Projected TEN opening or fog differs")
    paths = {sha256(path.read_bytes()).hexdigest():path for path in controls}
    require(paths.keys() == NEW.keys(), "Incomplete current cohort")
    results = {key:recorded(path,key,98858)[1] for key,path in sorted(paths.items())}
    by_map = {}
    for key in sorted({r["map_handle"] for r in results.values()}):
        subset = [r for r in results.values() if r["map_handle"] == key]
        by_map[key] = dict(recordings=len(subset), distinct_first_u16=len({r["first_u16"] for r in subset}),
                           fog_values=sorted({r["fog"] for r in subset}))
    return dict(native_reference=native_ref, conditional_fast_model=fast_contribution(table),
                named_script_check=scripts, ten_source=source_receipt,
                checked_ten_target_option_rows=len(projected), ten_projected_fog_values=sorted(set(fog_samples)),
                current_controls=results, by_current_map=by_map, current_ten_sampled_visibility_operand=None,
                verified_target_sync_records=0)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("prior_pe","prior_text","old_index","new_index","old_scan","changed","libraries","wells",
                "source","parts","opening"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("controls",nargs=6,type=Path)
    print(json.dumps(compare(**vars(cli.parse_args())),indent=2))
