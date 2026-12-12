"""Verify the conditional choice of position in the 98348 unit target writer."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from command_target_writer_98858 import TEXT, TEXT_RVA, check, pinned, verify

WINDOWS = (
    (0x63cb00, 0x63cb62, "7e53e830a7e5e80d58095af05c"),
    (0x63cd00, 0x63cdc9, "17f4d3ee43f87923ad4f8e05c9"),
    (0x63d0d0, 0x63d348, "da3d81e8f0363212a8f98cf486"),
    (0x63d348, 0x63d3c8, "dde0699561c9c1ee369c29b6a7"),
)


def position_source(flags, tag, count, stored, signed_4c, field_3c, field_41):
    """Select the input object. Assumes populated chunks and a selector in 0..15."""
    check(0<=flags<=65535 and 0<=tag<2**32 and 0<=count<=2**32-1
          and -128<=signed_4c<128 and 0<=field_3c<=255 and 0<=field_41<=255,"Field range")
    if not flags & 0x20:
        return None  # The writer skips this target.
    if not flags & 0x40 or tag in (0,0xffffffff) or (tag>>22)>=count or stored!=tag:
        return "descriptor"
    if flags & 1 and (signed_4c>0 or (field_3c|field_41)&16):
        return "descriptor"
    return "unit"


def instructions(code):
    def read(a,n):
        return code[a-TEXT_RVA:a-TEXT_RVA+n]

    def match(a,h):
        check(read(a,len(h)//2)==bytes.fromhex(h),f"instruction {a:#x}")

    def edge(a):
        match(a,"e8")
        return a+5+unpack_from("<i",read(a+1,4))[0]

    for a,b,h in WINDOWS:
        check(sha256(read(a,b-a)).hexdigest().startswith(h),f"block {a:#x}")
    check(edge(0x63cda8)==0x63d0d0 and edge(0x63d103)==0x63cb00,"position or lookup call")
    for a,op,dest in [(0x63cb17,"3b05",0x34f02c4),(0x63cb21,"488d0d",0x34f02c8),
                      (0x63d12e,"8b05",0x3366118)]:
        match(a,op)
        end=a+len(op)//2+4
        check(end+unpack_from("<i",read(end-4,4))[0]==dest,"global reference")
    match(0x63cb14,"c1e816")
    match(0x63cb4e,"69caf002000048034c2408443b4110480f44c1c3")
    match(0x63d110,"40f6d740f6c70175154438784c7f0cf6403c107506f64041107403498bdf")
    match(0x63d141,"488d5360")
    match(0x63d227,"8b4368")
    match(0x63d23a,"488d5610")
    match(0x63cdad,"8b08894b108b4804894b148b4008894318")
    helpers=[]
    for base,dst in ((0x63d348,"488d4d20"),(0x63d388,"488d4de0")):
        for i in unpack_from("<16I",read(base,64)):
            match(i,dst)
            helpers.append(edge(i+4))
    check(len(set(helpers))==32,"position dispatch")
    return [hex(i) for i in helpers]


def inspect(old,prior,latest,text):
    proof=verify(old,prior,latest,text)
    helpers=instructions(pinned(text,TEXT))
    # Enumerate signed-byte boundaries and both values of the two bit tests.
    routes={s:0 for s in ("descriptor","unit")}
    tag=(17<<22)|3
    for status in range(-128,128):
        for a in (0,16):
            for b in (0,16):
                route=position_source(111,tag,18,tag,status,a,b)
                routes[route]+=1
                check(position_source(111,tag,18,tag-1,status,a,b)=="descriptor","stale generation")
    return dict(images=proof["images"],text98348=TEXT,sites={k:proof["sites"][k] for k in
                ("issue_unit","emit_unit","pack_unit","pack_point")},verified_instruction_builds=[98348],
                metadata_only=[98785,98858],slot_index_shift=22,chunk_size=16,unit_bytes=752,
                same_tag_flag111_synthetic=routes,unit_helpers=helpers[:16],descriptor_helpers=helpers[16:],
                sampled_ten_position_source=None,verified_markers=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for key in ("old","prior","latest","text"):
        cli.add_argument(key,type=Path)
    print(json.dumps(inspect(**vars(cli.parse_args())),indent=2,sort_keys=True))
