"""Recover the ordinary literal cache separately from compiled or executed map state."""
from argparse import ArgumentParser
import json
from pathlib import Path
import re
from struct import pack, unpack_from

from command_creator_98858 import locate, structure
from dispatch_layout_98858 import LATEST, TEXT
from galaxy_constant_slots_98858 import (direct_triggers, measure, load_sources)
from lift_protocol_98785 import OLD_PE, Image, pinned
from literal_inputs_98785 import check, digest
from sound_object_registry import ObjectRegistry
from verify_dispatch_group_native import TEXT_RVA

# Full successful IDA slices in the 98348 reference. Last range is the jump table.
WINDOWS=(
    (0x20188da,0x2018997,"a65ab71f97bd724868891779f24dc89ac9b2b4ea340c2a816fdeb3a369af99a9"),
    (0x2010340,0x201038f,"6a8cbee54fef6d34e8a1a757f451b53d7615c6673fadaccba1aadf55cd10f9ea"),
    (0x200fe40,0x200fe75,"a981da5596eb8d2db92cc42324ae843e9fa3f75f0feb6348271c497aae939875"),
    (0x1ff94a0,0x1ff956c,"8404e93e7f279301cdf7e2ca3f61a7fe7b521d2f0649c0fe671e30bf6cbc4446"),
    (0x1ff964f,0x1ff986c,"30382804312e640709ed61f52f1ce9d93b6878b4a6c9e29a987e2015c2b264c6"),
    (0x2009e18,0x2009f6b,"3ff7d21a87d776838fbaae7e0fb8d27b669b4a50e4415509f4b3b58d8abc1360"),
    (0x1ffa756,0x1ffa7ee,"3450a9a7f1958159816d97b09b1e10bddfeacc3bcc8f237fde2a795b34c6fecc"),
    (0x1ffa89d,0x1ffa93a,"764e5534824b6dad2f9a15c8b29def14ea1fbb1cd19854f8a006e32765565684"),
    (0x200a5a1,0x200a651,"6274ddabd783aa836750c762360e3fb884b996557e5a0eed687001907cdc1c06"),
    (0x1ff4950,0x1ff4a62,"acd7a7ccf24cbfd6720f4cfc3dea8328c3e52278c98c3806be9d16183e17ad71"),
    (0x1fe9630,0x1fe971a,"fdfc7f0909af3c19c18766806aeceac130c8e7f5faafd9eb588cf4a80fca1f96"),
    (0x1ff65a0,0x1ff65b1,"65adbe88cc9c4fb5de7021ef2bc156178a90a214b6486c073f2eeb4a4e858b29"),
    (0x1ff71b0,0x1ff7235,"e43e0db56e3fd6b2a6158ac80cd52673d05d482cf59f6ce469f6bcdbf992916f"),
    (0x1ff956c,0x1ff959f,"e9c04d2570730fe75de2b918e10f34527e8b7f1ffbaaf6feb3a16d2ec72b9909"),
    (0x1ff6b50,0x1ff6bd8,"1c31fe2eb7e47449d5655e6bb5e6f37ae9c5cad35ddea83c9e742c57a52191b8"),
    (0x1ff73c0,0x1ff7424,"8ce83e9c5be6dca3f66645583a2cf0a1f3720b33565c3cc27ae8eb4bea483c8f"),
    (0x1ff7240,0x1ff7257,"56f240af249ec09d2287ecae51bcda0f78a05b091469c2c0ba185c533c9c5168"),
    (0x200aa90,0x200accc,"1993d3db5ce0b4a827a7ef566c18c508a6a97712ee18a88f0a42cb265c6b0b1b"),
)
SITES=dict(node=0x20188da,append=0x2010340,reserve=0x200fe40,emit=0x1fe9630,
           opcode=0x1ff94a0,release=0x1ff4950,retire=0x1ff71b0)
# opcode -> handler, then (byte index of literal offset, call site, cache write)
OPS={
    3:(0x1ff964f,((1,0x1ff966b,0x1ff969d),)),
    78:(0x2009e18,((3,0x2009e34,0x2009e5b),)),
    79:(0x2009ed2,((3,0x2009eee,0x2009f15),)),
    114:(0x1ffa756,((3,0x1ffa777,0x1ffa79d),)),
    118:(0x1ffa89d,((5,0x1ffa8be,0x1ffa8e4),)),
    125:(0x1ff96da,((3,0x1ff96f6,0x1ff9728),)),
    126:(0x1ff976d,((1,0x1ff978b,0x1ff97b4),(4,0x1ff97cd,0x1ff97f4))),
    132:(0x200a5a1,((4,0x200a5bd,0x200a5ea),)),
}


def verify_code(code):
    def read(addr,width):
        return code[addr-TEXT_RVA:addr-TEXT_RVA+width]
    def rel(addr):
        return addr+4+int.from_bytes(read(addr,4),"little",signed=True)
    for begin,end,expected in WINDOWS:
        check(digest(read(begin,end-begin))==expected,"Literal code changed at "+hex(begin))
    for pos,dst in ((0x2018912,0x29b4290),(0x201892c,0x200fe40),(0x201896e,0x2010340),
                    (0x201894c,0x3d0c920),(0x2018955,0x4020924),(0x2018989,0x4020924),
                    (0x2010378,0x3d0c920),(0x1fe964f,0x3d0c920),(0x1ff49ae,0x4020924),
                    (0x1ff49fb,0x4020924),(0x1ff49f1,0x1ff71b0)):
        check(rel(pos)==dst,"Literal reference")
    check(read(0x200aa94,4)==pack("<I",0x1ff9592),"Empty string opcode")
    for op,(handler,fields) in OPS.items():
        check(read(0x200aa90+4*op,4)==pack("<I",handler),"VM dispatch")
        for index,call,store in fields:
            check(read(call,1)==b"\xe8" and rel(call+1)==0x1ff6b50,"Wrong box creation")
            skip=call-5
            size=4 if call==0x1ff978b else 3
            status=call+size+4
            check(read(skip,1)==b"\x75" and skip+2+read(skip+1,1)[0]==store+size,"Cache hit")
            check(read(status,1)==b"\xe8" and rel(status+1)==0x1ff65a0,"Missing error check")
            check(read(store,size)==(b"\x44\x89\x73\xfc" if size==4 else b"\x89\x73\xfc"),"Cache store")
            pos=handler if index!=4 or op!=126 else 0x1ff97b8
            check(read(pos,4)==bytes((0x41,0x8b,0x5d,index-1)),"Offset index")


def native(old,reference,new):
    a=Image(pinned(old,OLD_PE))
    b=Image(pinned(new,LATEST))
    verify_code(pinned(reference,TEXT))
    hits=locate(structure(old,OLD_PE,0),structure(new,LATEST,0x3000),SITES)
    for img,shift,expect in ((a,0,SITES),(b,0x3000,hits)):
        check(unpack_from("<Q",img.read(0x29b4298+shift,8))[0]==img.base+expect["emit"],"Emitter vtable")
    return {k:hex(v) for k,v in hits.items()}


def offsets(operand):
    """Recover offset operands only. No native instruction or bytecode execution."""
    check(operand and operand[0] in OPS,"No verified literal opcode")
    fields=OPS[operand[0]][1]
    check(len(operand)>=fields[-1][0]+3,"Truncated offset")
    return [int.from_bytes(operand[i:i+3],"little") for i,_,_ in fields]


class LiteralPool:
    """One new compiler arena. Only the ordinary, successful, unrestored path."""
    def __init__(self,registry,start):
        check(type(start) is int and 0<start<0x300000,"Bad initial extent")
        self.registry=registry
        self.start=start
        self.data=bytearray()
        self.head=0
        self.lengths={}

    def append(self,value):
        check(isinstance(value,bytes) and b"\0" not in value,"Expected raw string content")
        offset=self.start+len(self.data)+8
        check(offset+len(value)+1<0x300000,"Literal arena capacity")
        self.data.extend(pack("<II",self.head,0)+value+b"\0")
        self.head=offset
        self.lengths[offset]=len(value)
        return offset

    def emit(self,offset):
        check(offset in self.lengths,"Bad literal offset")
        return b"\x03"+offset.to_bytes(3,"little") if self.lengths[offset] else b"\x01"

    def cached(self,offset):
        check(offset in self.lengths and self.lengths[offset],"Bad nonempty literal offset")
        word=unpack_from("<I",self.data,offset-self.start-4)[0]
        if word:
            slot=word&65535
            check(self.registry.live.get(slot)==17 and
                  self.registry.generations[slot]==word>>16,"Stale literal")
        return word

    def touch(self,offset):
        word=self.cached(offset)
        if not word:
            word=self.registry.allocate(17)
            check(word,"No ordinary slot")
            i=offset-self.start
            self.data[i-4:i]=pack("<I",word)
        return word

    def teardown_order(self):
        """One cache reference per touched site. Other references may keep a box alive."""
        words=[]
        node=self.head
        for expected in reversed(self.lengths):
            check(node==expected,"Broken literal chain")
            if self.lengths[node]:
                word=self.cached(node)
                if word:
                    words.append(word)
            node=unpack_from("<I",self.data,node-self.start-8)[0]
        check(node==0 and len(set(words))==len(words),"Aliased or cyclic cache")
        return words


def script_sites(direct):
    sites=[]
    for destination,name,body in direct:
        create=f'{destination} = TriggerCreate("{name}");'
        check(body.strip().splitlines()[0].strip()==create,"Unexpected trigger entry")
        for line in body.splitlines():
            line=line.strip()
            if not line:
                continue
            check(re.fullmatch(r'(?:\w+ = )?\w+\([^;{}]*\);',line) and
                  '\\' not in line and '//' not in line and '/*' not in line and
                  '?' not in line and '&&' not in line and '||' not in line,"Unexpected hook")
            parts=line.split('"')
            check(len(parts)%2==1,"Unterminated literal")
            for value in parts[1::2]:
                sites.append((line==create,value.encode("ascii")))
    return sites


def exercise(values):
    registry=ObjectRegistry()
    pool=LiteralPool(registry,1)
    ids=[pool.append(value) for value in values]
    check(not registry.live and not pool.teardown_order(),"Eager allocation")
    addresses=[offsets(pool.emit(i))[0] for i in ids if pool.emit(i)!=b"\x01"]
    words=[pool.touch(i) for i in addresses]
    check(words==[pool.touch(i) for i in addresses] and
          words[::-1]==pool.teardown_order(),"Unstable or reordered cache")
    return len(registry.live)


def audit(old,reference,new,root,index,wells,source):
    hits=native(old,reference,new)
    parent=measure(old,reference,new,root,index,wells,source)
    direct,_=direct_triggers(*load_sources(root,index,wells))
    sites=script_sites(direct)
    callbacks=[v for own,v in sites if own]
    extra=[v for own,v in sites if not own]
    check(len(callbacks)==len(set(callbacks))==1202 and all(callbacks),"Overlapping callbacks")
    check(not set(callbacks)&set(extra),"Overlapping values")
    distinct=sorted(set(callbacks+extra))
    check((len(extra),extra.count(b""),len(distinct))==(731,4,1807),"Hook population")
    base=parent["model"]["conditional_live"]
    models={}
    for name,values in (("callback_names",callbacks),("distinct_values",distinct),
                        ("separate_sites",[v for own,v in sites])):
        slots=exercise(values)
        total=base+slots
        models[name]=dict(literal_boxes=slots,conditional_live=total,
                          next_virgin_at_least=total+2,wrap_minimum=total+65536)
    return dict(reference=98348,target=98858,latest_candidates=hits,
                pinned_code_bytes=sum(b-a for a,b,h in WINDOWS[:-1]),table_bytes=143*4,
                operand_indices={str(op):[i for i,_,_ in args] for op,(_,args) in OPS.items()},
                parent_base=base,hook_order=parent["direct_registrations"]["ordered_sha256"],
                literal_order=digest(b"".join(bytes([own])+v+b"\0" for own,v in sites)),
                hooks=len(callbacks),other_arguments=len(extra),empty_arguments=extra.count(b""),
                hypotheses=models,first_report=parent["first_report"],target_instructions_verified=False,
                target_execution_known=False,target_sound_word=None,added=0,verified_sync=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("old","reference","new","root","index","wells","source"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True,indent=2))
