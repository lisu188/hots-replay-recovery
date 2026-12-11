"""Verify the role table in two original PEs and dispatch in the 98348 static reference."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import struct

from audit_loadout_98858 import physical
from dispatch_layout_98785 import fingerprints
from dispatch_layout_98858 import LATEST, TEXT
from lift_protocol_98785 import Image, OLD_PE, check, pinned
from literal_inputs_98785 import SOURCE
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive


ROLES = (("Tank",4047), ("Brus",4050), ("RAsn",4049), ("MAsn",4052), ("Heal",4048), ("Supp",4051))
TEXT_RVA = 0xba000
WINDOWS = {
    (0x1dad7c0,0x1dad8ce): "1a743469ff28e9cf85bb18d5e16e65dfa2cbd304451adcc761c19d6c0df8b88a",
    (0x1db48cd,0x1db4a0d): "c509963dcad65c505b8a261437b2ec1da393c550c74b34994a77709d2af9c8a3",
    (0x1db4a10,0x1db4a66): "ff8c6e3e472edafb145a6fef377ec019ff1b93aea22da7efe9d9e91b98d5a05e",
    (0xa50100,0xa5011d): "a2e9dc0b4170801f4827dccca77cd9cbdc374069e784ee0e58b31fe387237acd",
    (0xa50430,0xa5044f): "ae21fc973e16140d1d84a3a1508eef579ec714eb14297418522f1e0f6ba01aee",
    (0xa4fa80,0xa4fa96): "d2663cdeaad2befc105c0b53c084f0c276bedb023eddc3c442477180225a7882",
}


def verify_table(image, rva):
    check(image.read(rva-24,8) == bytes(8), "Ordinal zero")
    for j,(code,identifier) in enumerate(ROLES):
        word, attr, pointer, size = struct.unpack("<IIQQ", image.read(rva+j*24,24))
        name = b"EDSTR_GAMEATT_HERO_ROLE_FILL_" + code.upper().encode()
        check((word.to_bytes(4,"big"),attr,size) == (code.encode(),identifier,len(name)) and
              image.read(pointer-image.base,size+1) == name+b"\0", "Native role table")


def verify(prior, current, static_text, original):
    prior_image = Image(pinned(prior, OLD_PE))
    current_image = Image(pinned(current, LATEST))
    verify_table(prior_image,0x26ae628)
    verify_table(current_image,0x26b1628)
    text = pinned(static_text,TEXT)
    def at(address,size):
        offset = address - TEXT_RVA
        return text[offset:offset+size]
    for (start,end),expected in WINDOWS.items():
        check(sha256(at(start,end-start)).hexdigest()==expected,"Different 98348 instruction window")
    # Bind the direct call targets and ordinal-to-attribute helper to the old, verified data.
    for site,target in ((0x1dad87f,0xa50100),(0x1dad8ab,0xa50430),(0x1db49ca,0xa4fa80),
                        (0x1db49d1,0xa50100),(0x1db49e8,0x1db4a10)):
        opcode, displacement = struct.unpack("<Bi",at(site,5))
        check(opcode == 0xe8 and site+5+displacement==target,"Different direct call")
    check(at(0xa5010c,3)==b"\x48\x8d\x05" and
          0xa50113+struct.unpack("<i",at(0xa5010f,4))[0]==0x26ae628-24+4,"Ordinal accessor")
    check(at(0x1dad83a,8)==bytes.fromhex("81 f9 64 6e 61 52 74 1e") and
          at(0x1dad85e,2)==bytes.fromhex("eb 6e"),"Named hero skips filter loop")
    mapped = fingerprints(prior,current,OLD_PE,LATEST)
    candidates = {hex(s):hex(mapped(s)[0]) for s in
                  (0x1dad7c0,0x1dad8ab,0x1db4941,0x1db49b2,0xa50100,0xa50430,0xa4fa80)}
    pinned(original,(635140,SOURCE))
    with closing(MPQArchive(original)) as archive:
        rows = physical(read_member(archive,"replay.attributes.events"))
    heroes = {s:w.to_bytes(4,"big").decode() for n,i,s,w in rows if n==999 and i==4002 and 1<=s<=10}
    expected = ["Faer","Anub","Genn","Kael","Nova","Genn","Kael","Tyrd","Abat","Barb"]
    check([heroes.get(s) for s in range(1,11)]==expected and
          all(i not in range(4047,4053) for n,i,s,w in rows if n==999),"Source hero or role settings")
    return dict(native_role_order=[dict(code=k,attribute=i,mask=1<<n) for n,(k,i) in enumerate(ROLES,1)],
                original_hero_words=expected,source_recorded_filters=0,
                role_table_rvas={"98348":"0x26ae628","98858":"0x26b1628"},
                verified_instruction_build=98348,latest_instruction_semantics_verified=False,
                unwind_candidates_98348_to_98858=candidates,
                rand_all_roles_mask_98348=126,qualified_target_wire_assignments=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ("prior","current","static_text","original"):
        cli.add_argument(arg,type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())),indent=2,sort_keys=True))
