"""Verify the tag and row aliases on the reference tower radius path."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack

from dispatch_layout_98785 import load
from dispatch_layout_98858 import LATEST
from lift_protocol_98785 import Image, OLD_PE, check, pinned
from tower_owner_radius_98858 import native
from verify_dispatch_group_native import TEXT, TEXT_RVA


def selector(base, flags):
    check(base >= 0 and not base & 31, "unaligned reference")
    if not base or flags & 1:
        return 16
    return base ^ ((base ^ 16) & 31)


def prove(text):
    def at(pc, count):
        return text[pc-TEXT_RVA:pc-TEXT_RVA+count]

    def require(pc, data):
        check(at(pc,len(data)) == data, "wrong reference operands at %x" % pc)

    for pc, op, dest in (
        (0x9a3bd7,"e8",0x1607b10), (0x9a2c67,"e8",0x201a130),
        (0x201a151,"e9",0x201a5a0), (0x1607ebb,"0f86",0x1608051),
        (0x9a2e6a,"0f84",0x9a3012), (0x9a3c1d,"e8",0x1608180),
        (0x9a3c25,"e8",0x1605da0),
    ):
        opcode=bytes.fromhex(op)
        require(pc,opcode)
        end=pc+len(opcode)+4
        check(end+unpack("<i",at(end-4,4))[0]==dest, "different destination")
    for pc, data in {
        0x9a3bce:"f6c301740c488d4bff", 0x9a3bdc:"488bd84885db",
        0x9a2c45:"488bd148c744243010000000488d4c2430c685c8060000104533c94c8d85c8060000",
        0x201a139:"4885d27418f6020174054584c9740e450fb6004883c4205b",
        0x201a15e:"410fb638", 0x201a17b:"400fb6c7488b7c243083e01f488903",
        0x201a5af:"410fb6f0488bda488bf9",
        0x201a5e4:"400fb6c6488b7424384833c383e01f4833c3488b5c2430488907",
        0x9a2c6c:"4c8b4c243041bd00ffffff498bc14883e0e0",
        0x9a2db4:"4c8b4c2430", 0x9a2ddd:"498bc94883e1e0410fb6d183e21f05ff0000004123c5488b49704c8b04d1",
        0x9a2e04:"418980f000000041b701", 0x9a3889:"410fb6c7",
        0x9a2e3f:"448b81f00000004181c0ff0000004181e000ffffff448985d00600004c8b5a70498b0cc3443981f0000000",
        0x1607b79:"48894424684c8be0", 0x1608162:"488b442468",
        0x1607ea6:"418b82b00000004c03e84183bab800000000498bcd",
        0x1607ec5:"4533ff", 0x1607ee7:"4d896c24704981c598000000458b9ab40000004c8929",
        0x1607f01:"498b442470498bcd41c1eb024c896808",
        0x1607f8f:"498b4424704c89a880000000498b4424704c89b8880000004c89b890000000",
        0x9a3bfc:"84c0742cb8000000fcf00fc14378498b4648488b0c06f6c101740b48ffc9488bd3",
        0x16081ac:"488b53684883cf010fb74b02448b4308488b424848393cc8750448891cc8488b42784a891cc0",
        0x1605e08:"4439b9b8000000762f498b46704885c074c84c39b88800000075bf",
        0x1605e23:"4c8b00418bd70f1f80000000004c390075adffc24883c00883fa1172f0",
    }.items():
        require(pc,bytes.fromhex(data))
    for slot in range(2,16):
        require(0x1607f11+9*(slot-2),bytes.fromhex("498b4424704c8968")+bytes([slot*8]))
    for base in (0,32,0x10000,0x7FFFFFFFFFE0):
        for flags in range(256):
            tag=selector(base,flags)
            check(tag&31==16 and (tag&~31)==(base if not flags&1 else 0), "tag gate")
    for radius in (4096,4608):
        check((radius+255)&~255 == radius, "unexpected second rounding")
    return {hex(b):sha256(at(b,e-b)).hexdigest() for b,e in (
        (0x9a2c30,0x9a389a),(0x9a3b80,0x9a3c59),(0x201a130,0x201a190),
        (0x201a5a0,0x201a604),(0x1607b10,0x160817c),(0x1608180,0x16081dd),
        (0x1605da0,0x1605e40))}


def verify(a):
    text=pinned(a.text,TEXT)
    native(Image(pinned(a.old,OLD_PE)),text)
    windows=prove(text)
    old, before, _=load(a.old,OLD_PE)
    new, after, read=load(a.current,LATEST)
    left=list(map(before,old))
    right=list(map(after,new))
    starts={r[0]:i for i,r in enumerate(old)}
    mapped={}
    for key in windows:
        pc=int(key,16)
        i=starts[pc]
        hits=[j for j in range(4,len(new)-4) if right[j]==left[i]]
        counts=[]
        for k in (2,3,4):
            hits=[j for j in hits if right[j-k:j+k+1]==left[i-k:i+k+1]]
            counts.append(len(hits))
        check(len(hits)==1,"unresolved unwind neighborhood "+key)
        addr=new[hits[0]][0]
        mapped[key]=dict(matches_5_7_9=counts,candidate=hex(addr),
                         same_raw_16=read(addr,16)==text[pc-TEXT_RVA:pc-TEXT_RVA+16])
    return dict(build=98858,semantic_reference=98348,binary_pins=[OLD_PE,TEXT,LATEST],
                old_windows=windows,current_candidates=mapped,
                reference=dict(required_clear_mask=1,selected_slot=16,expanded_aliases=17,
                               expansion_requires_positive_type_b8=True,
                               second_rounding_preserves=[4096,4608]),
                actual_owner_verified=False,actual_row_verified=False,
                new_footprint_bits=0,new_sync_markers=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("old","text","current"):
        cli.add_argument(name,type=Path)
    print(json.dumps(verify(cli.parse_args()),indent=2))
