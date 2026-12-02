"""Rebuild private replay.details and the known initData bits for historical-layout map descendants."""

import argparse
from pathlib import Path
import json
from struct import unpack_from
from tempfile import TemporaryDirectory

from encoders import encode_details
from literal_inputs_98785 import check, digest, pinned
from opening_birth_wire import target_protocol
from project_custom_details_98785 import encode, map_info, physical
from project_resource_setup_98785 import DETAILS, R8, render, split_field
from setup_resource_crc import project, template

BASE = "d01ac4fa183303b9b91481b7cff0849d26c5051db589476e3d9622346261bdc2"
PARTS = "0bd198d0aedc904fb553a034c1f7b323caac0f357f54bdc037b1c6d7f9b63a3f"


def generate(r8, parent_map, details, setup_parts, package, map_receipt, output):
    check(not output.exists(), "Use a fresh destination")
    pinned(parent_map, 2208125, BASE)
    observed = json.loads(map_receipt.read_bytes())
    map_hash, size = observed["candidate_sha256"], observed["candidate_bytes"]
    pinned(package, size, map_hash)
    files, deps = map_info(parent_map)
    check(map_info(package) == (files, deps) and
          digest(files["DocumentHeader"]) == "dfa71d76f83f2562c7b5cd80f3875eb4107e26fa52a4ef0be1b7b4e45536524b",
          "Map metadata or dependencies differ")
    word, = unpack_from("<I", files["DocumentHeader"], 28)
    p = target_protocol()
    before = pinned(details, 1165, DETAILS[BASE])
    fields = p.decode_replay_details(before)
    refs = fields["m_cacheHandles"]
    check(len(refs)==5 and refs[-1]==b"s2ma\x00\x00EU"+bytes.fromhex(BASE), "Parent details have wrong map")
    handles = [*refs[:-1], refs[-1][:8]+bytes.fromhex(map_hash)]
    new = {**fields,"m_cacheHandles":handles}
    member = encode(new, p)
    wire = physical(member)
    old_wire = physical(before)
    check(encode(fields,p)==before and p.decode_replay_details(member)==new and
          p.decode_replay_details(encode_details(new,p))==new and before.count(refs[-1])==1 and
          before.replace(refs[-1],handles[-1])==member and
          wire.keys()==old_wire.keys() and [k for k in wire if wire[k]!=old_wire[k]]==[10] and wire[10]==handles,
          "Incomplete or unanticipated details change")
    original_parts = json.loads(pinned(setup_parts, 8594, PARTS))
    schema, named, values, evidence = template(r8,R8,98285)
    check(evidence["canonical_bytes_equal_recorded"], "Template serialization differs from R8")
    prior = p.decode_replay_initdata(render(original_parts,0))
    def encode_target(value):
        return project(schema,named,values,handles,word,value)
    parts = split_field(encode_target)
    check(parts["positions_lsb_first"]==original_parts["positions_lsb_first"], "Mod checksum field moved")
    for value in [0,0xffffffff,0x1059a3e6,*[1<<b for b in range(32)]]:
        baseline = render(original_parts,value)
        check(baseline==project(schema,named,values,refs,word,value), "Parent fragments differ")
        rebuilt = render(parts,value)
        check(rebuilt==encode_target(value), "Setup fragments differ from both complete writers")
        desc = {**prior["m_syncLobbyState"]["m_gameDescription"], "m_cacheHandles":handles, "m_modFileSyncChecksum":value}
        expected = {"m_syncLobbyState":{**prior["m_syncLobbyState"],"m_gameDescription":desc}}
        check(p.decode_replay_initdata(rebuilt)==expected, "Setup contains unexpected changes")
    serialized = (json.dumps(parts,sort_keys=True,separators=(",",":"))+"\n").encode()
    with TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp)/"resources"
        stage.mkdir()
        (stage/"details.private.bin").write_bytes(member)
        (stage/"setup-parts.private.json").write_bytes(serialized)
        stage.rename(output)
    return dict(target_build=98785,parent_map_sha256=BASE,map_sha256=map_hash,map_bytes=size,
                map_checksum=word,map_metadata_sha256={k:digest(v) for k,v in files.items()},dependencies=len(handles),
                details_bytes=len(member),details_sha256=digest(member),known_setup_parts_sha256=digest(serialized),
                setup_template_bytes=len(render(parts,0)),mod_field_bits_unknown=32,test_words=35,
                source_template_build=98285,resource_only_projection=True,verified_native_playback=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("r8","parent_map","details","setup_parts","package","map_receipt","output"):
        cli.add_argument(name,type=Path)
    print(json.dumps(generate(**vars(cli.parse_args())),indent=2))
