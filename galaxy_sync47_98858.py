"""CRC input of full primary vector slot 47. Supplied-state model, no inferred TEN values."""
from argparse import ArgumentParser
from dataclasses import dataclass
import json
from pathlib import Path
from struct import pack, unpack
from zlib import crc32

from command_creator_98858 import locate, structure
from dispatch_layout_98858 import LATEST, TEXT
from galaxy_constant_slots_98858 import string_bindings, first_sound
from lift_protocol_98785 import OLD_PE, Image, pinned
from literal_inputs_98785 import check, digest
from tower_layer_98858 import registry_hash
from verify_dispatch_group_native import TEXT_RVA

SITES=dict(primary=0x9707a0,mode=0x987d10,script=0x1ff1650,words=0x1ff13f0,table=0x1ff75b0,thread=0x1ff79e0,object=0x1ff5db0,tail=0x1fe60d0,inner=0x1fe57f0,item=0x1fe5250,hash32=0x2d0740,payload=0x2d2470,string_slot=0xae8f00)
WINDOWS=(
    (0x9707a0,0x970ee4,"28a1af758d56a66113ae6355dca09c5625f4be91241de2eea7bfcbc14d8b62fe"),
    (0x987db0,0x987e15,"ee5af7967fb31c634e26e66f416b5fb1b4237c9bd3dd9936b62b34b99a75b73a"),
    (0x1ff1650,0x1ff191c,"19b206b9e22f1abe740ee14ce67ac0d27ecc88b4023e16b4e9ce92f62a1ce748"),
    (0x2d6ff0,0x2d70cd,"8d97133b21647ff42fcc56d26f109b3bfe8a8b1cb783b865620f44287b22fb6e"),
    (0x200d2d0,0x200d2d7,"fc2544c0ab05329b8cb54c94f581fcf6b02de710e6b8201ef3cc1cedf90b98c0"),
    (0x200d2e0,0x200d2e7,"83f4e2126689a69a0838e2dc751091058e2f0e527ffb199a07a8ff2c57a5163f"),
    (0x1ff13f0,0x1ff1643,"ff3c1b0657ebe708630e4c3d1cd07c21527852d6740b69b5e17b493d7add7cba"),
    (0x1ff8f40,0x1ff8fd4,"5aa6620110fae0868b3fe2b8fc2ab9f823b9dbc089a87598e90a4ee89a23fbf4"),
    (0x1ff8980,0x1ff898f,"f6446e798e6f08266edb41f28d7f324925f0caaa3b7e4489676bfd7bb729c37d"),
    (0x1ff6170,0x1ff617f,"4e3c8300a26a81c9bcadaf3f008d5f05fa4202cd6dacf0812bfd0eeddebbe156"),
    (0x1fe60d0,0x1fe6202,"9508f7a10c446f2c7bf4fe5806922e81c68b0ee015e3ffa3c52cca1951d2d7ad"),
    (0x1ff75b0,0x1ff79dd,"9632e9b8b6eac05c4de77c1072ba182dbf3723733461e4c92027353beaf78df3"),
    (0x1ff5db0,0x1ff5fbb,"767750896e43cd95d93e7faada920939e63551849aeb75fc111c663883466f1c"),
    (0x987d10,0x987db0,"6f226d31a228d5fb7aed30962fd41ec041e404e13ee83db096067c8627e7e691"),
    (0xae8f00,0xae8f05,"f7a7d4fbbed6dbc2bf37e27cc0cbf24297d266a9bf7b6a54506c6fe8eaeae6c4"),
    (0x1ff5fc0,0x1ff5fcf,"8a03bd8106f1feb0f7939a137ff08fb43d5a77f0768cdefc48ff47853c3ef888"),
    (0x2d2470,0x2d24fb,"4824c2cfb161de07a4b33c250c2808f6d2057ff4b78481e56b0e195bb5f99d24"),
    (0x2d2460,0x2d2465,"40246ffd7f66d1d0f577f5baf13643f64cf2d9abaee706b0ebf305b77c2a4a04"),
    (0x2d3100,0x2d31a9,"3e5be5ad0996a70d584876eefb8af3c91d2bd9ebe0e990e146f3866499f229ba"),
    (0x1ff79e0,0x1ff7d87,"b121ebd4bbe426b1f341be5488e93a4585ac39b6757a3c945db27078f19a22fc"),
    (0x1fe57f0,0x1fe58ce,"915df237a055fb69f0bc29a9be6736e8a163d76fd80e613b4ba5f3e57fa43a3e"),
    (0x2826d0,0x282703,"3bfa657ab75daccfbb438cc1e3a2c7161ccd1c8d0ee39dbd58104069201ebc9b"),
    (0x2d31a9,0x2d3303,"6637de8b248e3f1c085aac9779108bd94a7a1a5183a6bd4d396bef7a308d7441"),
    (0x2d3020,0x2d30fe,"0d8ab67f89e223c2993d0c8ba5e228941fa659f0232aa317e03eb9c2d8062d71"),
    (0x1fe58ce,0x1fe595a,"1b05d01241c965a48045b2cd02bbbbcecbd25c32d31615425c4e6dcdf803a5f8"),
    (0x1fe5250,0x1fe55b1,"13c78b0e1bbb9f42fce140a202b9031a9e5e8036b5a981b335e6e227b3450248"),
    (0x2e3320,0x2e33ab,"85af409f5da689a1c9a764bba40bde85600d773e34c76aa571b1c86d783802c2"),
    (0x1fe5720,0x1fe57e5,"8762b0dfab305b64ea0acf320006ac4d42f9f00ceece465f6a183346eed8a921"),
    (0x2d0740,0x2d0908,"779d3516609e5de95066500baf4545ce6401dad0b4402a6e7cec4acb61e81e42"),
)


def native(exe,reference,latest):
    old=Image(pinned(exe,OLD_PE))
    code=pinned(reference,TEXT)
    new=Image(pinned(latest,LATEST))
    def read(address,width):
        i=address-TEXT_RVA
        return code[i:i+width]
    for a,b,h in WINDOWS:
        check(digest(read(a,b-a))==h,"Sync47 code changed at "+hex(a))
    for a,b in ((0x987dfe,0x9707a0),(0x970b9e,0x1ff1650),
                (0x1ff16d1,0x2d6ff0),(0x1ff173d,0x2d6ff0),(0x1ff1837,0x2d6ff0),(0x1ff18d4,0x2d6ff0),
                (0x1ff18e4,0x1ff13f0),(0x1ff18ec,0x1ff8980),(0x1ff18f4,0x1ff6170),
                (0x1ff1911,0x1fe60d0),(0x1ff898a,0x1ff75b0),(0x1ff617a,0x1ff5db0),
                (0x1ff7799,0x1ff79e0),(0xae8f00,0x1ff5fc0),(0x1ff5fca,0x2d2470),
                (0x1fe60ee,0x1fe57f0),(0x1fe590d,0x1fe5250),(0x1fe5271,0x2e3320),
                (0x1fe54c9,0x1fe5720),(0x1fe6199,0x2826d0),(0x2826fe,0x2d2460),
                (0x2e3353,0x2826d0),(0x2d2460,0x2d0740)):
        check(read(a,1) in (b"\xe8",b"\xe9") and a+5+unpack("<i",read(a+1,4))[0]==b,
              "Wrong sync47 branch at "+hex(a))
    check(read(0x970b98,6)==bytes.fromhex("c703ffffffff") and
          read(0x970ba3,10)==bytes.fromhex("8b03f7d08987c4000000") and (0xc4-8)//4==47,
          "Primary slot changed")
    check(unpack("<12I",read(0x2d08d8,48))==tuple(0x2d0000+n for n in
          (0x86a,0x860,0x856,0x84c,0x844,0x839,0x82e,0x823,0x81b,0x810,0x805,0x7fa)),
          "Hash tail table")
    table=old.read(0x2648210,4096)
    check(digest(table)=="2606aebba613b64d6300f15a1206b22fb405c96769e6377b4fef9a5ca0ab31fa"
          and table==new.read(0x264b210,4096),"CRC table identity")
    hits=locate(structure(exe,OLD_PE,0),structure(latest,LATEST,0x3000),SITES)
    for img,shift,expect in ((old,0,SITES),(new,0x3000,hits)):
        check(unpack("<Q",img.read(0x26b4fa0+shift+0x68,8))[0]==img.base+expect["string_slot"],
              "Class 17 dispatch")
    return unpack("<1024I",table),hits,string_bindings(old,new,code)


def counted(value):
    check(type(value) is bytes,"Unresolved bytes")
    return pack("<I",len(value))+value


@dataclass(frozen=True)
class ScriptState:
    program:bytes
    arena:bytes
    head:int
    stack:bytes
    references:bytes
    words:tuple

    def encode(self):
        check(0<=self.head<=len(self.arena) and len(self.words)==8,"Missing VM words or head")
        check(4<=len(self.stack)<=65536 and 2<=len(self.references)<=65536,"Missing stack sentinels")
        return (counted(self.program)+counted(self.arena)+pack("<II",self.head,len(self.stack)-4)
                +self.stack+pack("<I",len(self.references)-2)+self.references+pack("<8I",*self.words))


@dataclass(frozen=True)
class ThreadBody:
    first:tuple
    halfword:int
    next_word:int
    data:bytes
    refs:bytes
    last:tuple

    def encode(self):
        def vector(v):
            check(type(v) is bytes,"Unknown thread buffer")
            return b"\x01"+counted(v) if v else b"\0"
        return (pack("<5IHI",*self.first,self.halfword,self.next_word)+vector(self.data)
                +vector(self.refs)+pack("<2I",*self.last))


def trailer_fields(memory):
    """Read the 20 bytes at table +0 in native checksum order."""
    check(type(memory) is bytes and len(memory)==20,"Thread trailer size")
    a,b,c,d,word,e,f,g,h=unpack("<4HI4H",memory)
    return a,word,e,b,f,c,g,d,h


def threads(limit,rows,trailer):
    """Pass the output of trailer_fields, already in CRC order."""
    check(0<=limit<=0xffffffff and len(trailer)==9,"Thread dimensions")
    result=bytearray(pack("<II",limit,len(rows)))
    for i,(tag,a,b,body) in enumerate(rows):
        result.extend(pack("<IHH",tag,a,b))
        if i<limit and tag>>21==i:
            check(isinstance(body,ThreadBody),"Missing thread body")
            result.extend(body.encode())
        else:
            check(body is None,"Inactive thread payload")
    result.extend(pack("<HI7H",*trailer))
    return bytes(result)


def string_payload(text):
    """Class 17 +0x68. None means a known null interned pointer."""
    if text is None:
        return b"\0"
    check(type(text) is bytes and text and b"\0" not in text,"Unknown interned value")
    return b"\x01"+pack("<I",registry_hash(text))


def objects(word_0c,free_head,rows):
    """Classes 11, 15, 16, 17, 19, 22 and ordinary free entries."""
    from galaxy_registry_fields_98858 import payload
    check(len(rows)<=65534 and (free_head==0 or 2<=free_head<len(rows)+2),"Registry dimensions")
    result=bytearray(pack("<III",word_0c,2+len(rows),free_head))
    for generation,link,refs,kind,body in rows:
        result.extend(pack("<HHHB",generation,link,refs,kind))
        if kind==17:
            check(body is not None,"Missing live string payload")
            result.extend(string_payload(body))
        elif kind==255:
            check(body is None,"Unrecovered object class")
        else:
            result.extend(payload(kind,body))
    return bytes(result)


@dataclass(frozen=True)
class BucketItem:
    name:bytes
    key:int
    first:bytes
    second:bytes
    fields:tuple
    indices:tuple
    tail:tuple

    def encode(self):
        out=bytearray(pack("<II",registry_hash(self.name),self.key))
        for value in (self.first,self.second):
            check(type(value) is bytes and not b"\0" in value,"Expected C string without terminator")
            out.extend(counted(value+b"\0"))
        out.extend(pack("<4I",*self.fields))
        out.extend(pack("<I",len(self.indices)))
        out.extend(pack("<"+"H"*len(self.indices),*self.indices))
        out.extend(pack("<3I",*self.tail))
        return bytes(out)


def bucket_tail(buckets,word20,names):
    """Caller supplies the observed per-bucket chain order, including empty buckets."""
    out=bytearray(pack("<II",len(buckets),word20))
    for bucket in buckets:
        for record in bucket:
            out.extend(record.encode())
    out.extend(pack("<I",len(names)))
    for name in names:
        check(type(name) is bytes,"Missing final name")
        out.extend(pack("<I",registry_hash(name)))
    return bytes(out)


def full_input(script,thread_state,registry_state,last):
    """Mode 0 with stable nonzero enable. Refuse incomplete or unknown state."""
    return script.encode()+threads(*thread_state)+objects(*registry_state)+bucket_tail(*last)


def table_crc(table,raw):
    state=0xffffffff
    for byte in raw:
        state=(state>>8)^table[(state^byte)&255]
    return state^0xffffffff

def study(exe,reference,latest,source):
    table,hits,names=native(exe,reference,latest)
    # Isolate the typed payloads. Pointers, slot placement and refcounts are not inferred.
    payloads=[string_payload(v) for n,v in names]
    check(len(set(payloads))==len(set(v for n,v in names)),"Unexpected internal hash collision")
    for p in payloads:
        check(table_crc(table,p)==crc32(p),"Native CRC disagreement")
    # Same allocations and equal text values in two possible first-use orders.
    # These synthetic packets are intentionally unrelated to TEN's unknown VM state.
    tags=[(1,0,1,17,b"example")]*2
    inputs=[]
    for a,b in ((0x10002,0x10003),(0x10003,0x10002)):
        arena=b"\0"+pack("<II",0,a)+b"example\0"+pack("<II",9,b)+b"example\0"
        fake=ScriptState(b"\x03\x09\0\0\x03\x19\0\0",arena,25,bytes(4),bytes(2),(0,)*8)
        inputs.append(full_input(fake,(0,(),(0,)*9),(0,0,tags),((),0,())))
    results=[table_crc(table,raw) for raw in inputs]
    check(results[0]!=results[1] and results==[crc32(raw) for raw in inputs],"Sensitivity check")
    return dict(reference=98348,target=98858,primary_slot=47,mode=0,
                sites={k:hex(v) for k,v in hits.items()},verified_static_bytes=sum(b-a for a,b,h in WINDOWS),
                string_payloads=len(payloads),unique_payloads=len(set(payloads)),
                ordered_payloads_sha256=digest(b"".join(payloads)),
                first_report=first_sound(source),synthetic_only=dict(input_lengths=list(map(len,inputs)),
                differing_bytes=sum(x!=y for x,y in zip(*inputs,strict=True)),
                crc32=[hex(n) for n in results]),latest_instructions_verified=False,
                ten_slot47=None,verified_sync=0,playback_verified=False)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("exe","reference","latest","source"):
        cli.add_argument(name,type=Path)
    print(json.dumps(study(**vars(cli.parse_args())),sort_keys=True,indent=2))
