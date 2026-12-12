"""Static function ordering and lookup shared by Galaxy slots 43 and 47."""
from argparse import ArgumentParser
from dataclasses import dataclass, replace
import json
from pathlib import Path
from struct import pack, unpack

from command_creator_98858 import locate, structure
from dispatch_layout_98858 import LATEST, TEXT
from galaxy_callables_98858 import inventory
from galaxy_registry_fields_98858 import integer
from galaxy_sync43_98858 import Trigger
from galaxy_sync47_98858 import BucketItem
from lift_protocol_98785 import OLD_PE, Image, pinned
from literal_inputs_98785 import check, digest
from sound_live_globals_98858 import load_sources
from tower_layer_98858 import registry_hash
from verify_dispatch_group_native import TEXT_RVA


WINDOWS=(
    (0x1fece20,0x1fecee2,"4642475493e056a2d3edc2880be1a210f5c4c32c7e69386fe9d8bd04af6d1ff1"),
    (0x1ff05b0,0x1ff072c,"a73366f0cf73c543323f5cc52468266265233152099888b51ba38c23c528655a"),
    (0x1fecca0,0x1fece12,"b367d61b3d47bb7da5ebb987b1252333bcc4a7631eb6036710db266f007c2243"),
    (0x1ff0730,0x1ff093a,"ef02eacb5c91c07d478d0fc406ac1e01a3a5093d84187fc569573404270b1390"),
    (0x1ff0040,0x1ff02ad,"6e32da49d1f878969a6e597d932cba588d4129e3dee76e4fd7602ba4456b4032"),
    (0x1fefc00,0x1fefd11,"33ae1abc1cd204d5836081480b511e9c74e70e48addfbca9ad2e3619616ae4a8"),
    (0x2816d0,0x281730,"c24c52a22f384b4bdb8f57d168bc07c2db2e0927639ea9083872f412c45cdfa2"),
    (0x1febd20,0x1febd46,"aaa5636c605aedd0ab8b86451811a303d4aeb721c524c088c0285833a936cd9a"),
    (0x1febd46,0x1fec0c6,"f9ed96024552b3aa21aee0f89c2437eb5579328b9c4128b279691d4a8e10fc23"),
    (0x1fec0c6,0x1fec321,"9f401d6ff574f52953b0cb988288d7b403bc8f54440a3b4f30f76ba77a1f7afa"),
    (0x1fec321,0x1fec345,"da4aff71a633d45519580aaa61ad28b8a3609f64384a8d27bdb1da4106e222d3"),
    (0x1ff02b0,0x1ff02cd,"65338a7418def1d28e3917277999e19dfbf73432114b764f801a34cc6303497b"),
    (0x1fea66d,0x1fea78e,"16d74805d3d75fb23f60bf4deb24d56b296410c9a310d008c2235a1d40177886"),
    (0x19d8140,0x19d8172,"f4fc0861bf11e4abe09d6254dd257b92db7bd2a0ae5bfba5bcd49ba07365bdf7"),
    (0x1a2b860,0x1a2b927,"bb25b7df06bab2dbc8b2d54fb1df15e7b5cb1e9edcb553b06a82dde63998f27d"),
    (0x1fe6210,0x1fe63af,"881d7518097b3503c39c881488034f37f479f032ce967519a0b1c578ee0a18cc"),
    (0x1fec345,0x1fec34e,"9f61a4b01ef2792bfe001f2ddd7ad37937842b83a2985f70d26e17145953722a"),
    (0x1fec590,0x1fec6e1,"052d5a0fff3693ccef86b709cc51801cca0de345b2fc19f245d76f560829ce7a"),
    (0x1ff0940,0x1ff0991,"8ff66ca9b91432f23db5b222ac19a5e63970218333224f4b46a70284fd585a79"),
    (0x1ff4a70,0x1ff4c79,"15e92fea08b3891ed49dac1679f3acfc4219d24119dfd5834796c21a304f7c43"),
    (0x1ff02cd,0x1ff04cd,"f4d32d40953f45829b8552453aa301b7aeb8ac7a57383a21621f09aebb5ad0c6"),
    (0x1fed320,0x1fed369,"ddc229e691d72d75935c4cf53f2e8d36aa219c94efc46e4e87aa407116cd4feb"),
    (0x280b90,0x280c11,"103893a455ac0c6799aaa8f8d577efc22ff724412f4fe24ee4f347a6a41e3387"),
    (0x280ae0,0x280b81,"53ded5628df5e36b076550df63f0f565a2e741f0e1b3c4b3afab6e453ecd272b"),
    (0x1ff266b,0x1ff2b8d,"3a3365a28e45b1080252a41ceb7f44d5691406d6e71cb3c56bd9ef571205569e"),
    (0x1fec350,0x1fec3a5,"8f4adafbc158f0db1f8303fa28c03299f3e4eacadbc2478cd9819c67cca70942"),
    (0x200e730,0x200e736,"55d2183d912b43567dc0bad8c20d6c87b7bb60482262c342a68b606bd511b6fa"),
    (0x1fea660,0x1fea66d,"f0954fb6a90c52ec61dfde8e1325b8d32a31a03c68038379a7bf67cde849d537"),
    (0x1fe5250,0x1fe55b1,"13c78b0e1bbb9f42fce140a202b9031a9e5e8036b5a981b335e6e227b3450248"),
    (0xac2410,0xac248e,"c6674bc4046464ca3a5fc53fb7f2349f456d051a40254c7a29b47b1870f102ab"),
    (0x20169a9,0x20177e3,"0c39f38b883b6a9f335053962fdfdccd9654e32b2001a8ea59c54dfe11f8d4bb"),
    (0x1ff20e0,0x1ff20ff,"ddf2865ce18b893f7011f66b98a9cb65d53aa76312a860c634e26c0c5ba1203b"),
    (0x1ff2100,0x1ff211f,"6f5da94f914098775d09c432c83bbb55d02bc12f791bb9c3e9bd31531e2a9d81"),
    (0x1ff4f30,0x1ff4f5d,"eee583d64c7a2c50b1d87f93cd7c402e234515f207743885584f07a967bb3af6"),
    (0x1ff24f0,0x1ff266b,"c0a94dac2e872726ee61c91d03a1caf0e3ab17cda265fb56c48ef7fc1fe27b18"),
    (0x1ff4f5d,0x1ff4fe7,"85d765f5b882b11df24ec89d15ed759d3dcac86269adbb29b665c6fa6d061fda"),
    (0x200f800,0x200f805,"e366b06d0fa8faad858ea4bbb1955362ee063761f310617be474ffa89d9db891"),
    (0x2014770,0x20147a1,"19ca8a5c00295b56af8e3ba20b2cc2c40617cb6006f82db2db7ca5f5eb4405ea"),
    (0x2016460,0x2016523,"1f1f168d3b5a1826ab259ede1b27f8c6e75f401f6625a8d5dd060d86af80abd7"),
    (0x2015350,0x20153a2,"6fd26be82f1dce731dac4972a29a358f74b25e5dd771995add3d1a0c27e01a98"),
    (0x200f7e0,0x200f7f7,"b8ccb049fd68b545df527168746b56072c1fe0d311940ed0c623b6e190e752e8"),
    (0x1fed550,0x1fed6a1,"179894378a857790d52d8bbd3f3f09cc3165d2b42a4e25b4e552d1629222a7bd"),
)


def native(exe,reference,latest):
    old=Image(pinned(exe,OLD_PE))
    code=pinned(reference,TEXT)
    new=Image(pinned(latest,LATEST))
    def read(a,n):
        return code[a-TEXT_RVA:a-TEXT_RVA+n]
    for a,b,h in WINDOWS:
        check(digest(read(a,b-a))==h,"Changed rank window at "+hex(a))
    for a,b in ((0xac242f,0x1fece20),(0x1fece7a,0x2d2460),(0x1fece91,0x1ff05b0),
                (0x1ff0675,0x1a2b860),(0x1ff06c5,0x2816d0),(0x2816fe,0x19d8140),
                (0x1fe6387,0x1febd20),(0x1fec59f,0x1ff0730),(0x1fec5a4,0x1febd20),
                (0x1fec5ff,0x1fecca0),(0x1fec660,0x200e730),(0x1fed331,0x200e730),
                (0x1ff2b2d,0x1fed550),(0x1ff2b32,0x1fec590),(0x1ff278b,0x1fec350),
                (0x1ff20f5,0x1ff4f30),(0x1ff2115,0x1ff4f30),
                (0x2016a17,0x1ff2100),(0x2016a2d,0x1ff20e0),(0x2017514,0x200f800),
                (0x1fea6c2,0x1ff0040),(0x1ff0150,0x280b90),(0x1ff019f,0x2d2460),
                (0x1ff023c,0x1fefc00),(0x1febde1,0x1fecca0),(0x1fec051,0x1fefc00),
                (0x1fec2ae,0x1ff0940),(0x1fec2e6,0x1ff02b0)):
        check(read(a,1)==b"\xe8" and a+5+unpack("<i",read(a+1,4))[0]==b,
              "Callback path changed at "+hex(a))
    for a,b in ((0x1fece8a,0x2fa70c8),(0x1ff0756,0x2fa6ff0),(0x201746b,0x29b4138),
                (0x1febdd5,0x29a4de0),(0x1ff0124,0x2667058),(0x1fecd12,0x2667058),
                (0x1ff20ee,0x2fa71a8),(0x1ff210e,0x2fa71c0)):
        check(a+7+unpack("<i",read(a+3,4))[0]==b,"Different lookup data at "+hex(a))
    check(read(0x200e730,6)==b"\xb8"+pack("<I",2016)+b"\xc3","Native opcode bias")
    sites=dict(set_callback=0xac2410,index_lookup=0x1fece20,signature_lookup=0x1fecca0,
               table_lookup=0x1ff05b0,registration=0x1ff0040,insert=0x1fefc00,
               build=0x1febd20,rank=0x1fec321,key_order=0x1fec19f,visit=0x1ff0940,
               setup=0x1fec590,finish=0x1fe6210,comparison=0x2816d0,use=0x1ff4a70,
               emit=0x1fea660,node=0x201746b,program=0x1ff266b,op_pass=0x1ff0730,
               full_index=0x1fed320,append_fn=0x1ff20e0,append=0x1ff4f30,
               native_count=0x200e730,closure=0x1fec350)
    hits=locate(structure(exe,OLD_PE,0),structure(latest,LATEST,0x3000),sites)
    widths=old.read(0x2fa6ff0,143)
    check(digest(widths)=="ac2c1b22f6756b6861725a9b536029e7f84e458d055ee3f4b1dfa1d160a71320",
          "Reference opcode lengths changed")
    for image,shift,expected in ((old,0,sites),(new,0x3000,hits)):
        check(image.read(0x2fa6ff0+shift,143)==widths and image.read(0x2667058+shift,2)==b"#\0"
              and image.read(0x29a4de0+shift,13)==b"$GIStackInit\0","Script compiler data")
        check(unpack("<Q",image.read(0x29b4148+shift,8))[0]==image.base+expected["emit"],
              "Function-node emit method")
    return widths,hits


def checked_name(name):
    check(type(name) is bytes and name and b"\0" not in name,"Need a nonempty native name")
    return name


def qualified(base,scope):
    """The all-ones scope suppresses qualification. A known zero still appends #0."""
    checked_name(base)
    integer(scope,4)
    return base if scope==0xffffffff else base+b"#"+str(scope).encode("ascii")


def signed(value):
    integer(value,4)
    return value-(1<<32) if value>=1<<31 else value


def offsets(nodes,widths):
    """Post-optimization nodes after fallthrough removal. Use only opcode and entry nodes."""
    check(type(widths) is bytes and len(widths)==143 and all(widths),"Missing opcode lengths")
    check(type(nodes) is tuple,"Need emitted order")
    pc=4
    starts={}
    for kind,value in nodes:
        if kind=="entry":
            check(checked_name(value) not in starts,"Duplicate entry")
            starts[value]=pc
        elif kind=="op":
            check(type(value) is int and 0<=value<len(widths),"Unknown opcode")
            pc+=widths[value]
            check(pc<1<<31,"Unsupported program length")
        else:
            raise ValueError("Unresolved compiler node")
    return starts,pc


def floor_slot(keys,key):
    """First equal midpoint, otherwise last smaller position. Keys are signed."""
    lo,hi=0,len(keys)-1
    while lo<=hi:
        mid=(lo+hi)//2
        if keys[mid]==key:
            return mid
        if keys[mid]<key:
            lo=mid+1
        else:
            hi=mid-1
    return hi


@dataclass(frozen=True)
class Symbol:
    name:bytes
    hash32:int
    position:int


class FunctionIndex:
    """A complete supplied table in the exact bucket and chain order at 1FEBD20."""
    def __init__(self,buckets,expected_count):
        integer(expected_count,4)
        check(type(buckets) is tuple and len(buckets)&(len(buckets)-1)==0,
              "Need complete power-of-two bucket table")
        check(all(type(b) is tuple for b in buckets),"Unordered chain")
        check(sum(map(len,buckets))==expected_count,"Incomplete table")
        self.buckets=buckets
        self.by_name={}
        keys=[]
        arranged=[]
        for i,chain in enumerate(buckets):
            for entry in chain:
                check(type(entry) is Symbol,"Missing function record")
                check(checked_name(entry.name) not in self.by_name,"Ambiguous repeated symbol")
                check(entry.hash32==registry_hash(entry.name) and entry.hash32&(len(buckets)-1)==i,
                      "Mismatched function hash or bucket")
                key=signed(entry.position)
                index=floor_slot(keys,key)+1
                keys.insert(index,key)
                arranged.insert(index,entry)
                self.by_name[entry.name]=entry
        self.keys=tuple(keys)
        self.ordered=tuple(arranged)
        self.indices={entry.name:i for i,entry in enumerate(arranged)}

    @classmethod
    def from_slot47(cls,buckets,count):
        """Use a slot 47 snapshot at index construction, before any later mutations."""
        check(type(buckets) is tuple and all(type(b) is tuple for b in buckets),"Need bucket order")
        def project(item):
            check(type(item) is BucketItem and len(item.fields)==4 and len(item.tail)==3,
                  "Incomplete function record")
            check(item.name==qualified(item.first,item.tail[0]),"Qualified and bare names disagree")
            return Symbol(item.name,item.key,item.fields[2])
        return cls(tuple(tuple(project(i) for i in chain) for chain in buckets),count)

    def lookup(self,name):
        """The unqualified callback lookup, including its native miss value."""
        if name is None or not self.buckets:
            return 0xffffffff
        h=registry_hash(checked_name(name))
        for entry in self.buckets[h&(len(self.buckets)-1)]:
            if h==entry.hash32 and len(name)==len(entry.name) and name==entry.name:
                return self.indices[entry.name]
        return 0xffffffff

    def bind(self,trigger):
        check(type(trigger) is Trigger,"Need a trigger")
        index=self.lookup(trigger.callback)
        check(index!=0xffffffff,"Callback is absent")
        check(trigger.compiled_index is None or (type(trigger.compiled_index) is int
              and trigger.compiled_index==index),"Conflicting compiled index")
        return replace(trigger,compiled_index=index)

    def opcode2_operand(self,base,scope):
        """Only for compiler fixup type 4 followed by opcode 2."""
        key=qualified(base,scope)
        check(key in self.by_name,"Missing fixup symbol")
        position=signed(self.by_name[key].position)
        check(position!=-2,"Unresolved fixup")
        index=floor_slot(self.keys,position)
        check(index>=0 and self.keys[index]==position,"Missing code position")
        return 2016+index


def bind_snapshot(buckets,count,triggers,starts):
    """Cross-check a complete nonempty slot 47 table against actual emitted labels."""
    result=FunctionIndex.from_slot47(buckets,count)
    init=b"$GIStackInit#0"
    check(init in result.by_name,"Missing stack initializer")
    check(type(starts) is dict and type(triggers) is tuple,"Need emitted labels and ordered triggers")
    positions={entry.name:entry.position for entry in result.ordered}
    if init not in starts:
        check(positions.pop(init)==4,"Unexpected synthesized stack initializer")
    check(positions==starts and all(type(pc) is int for pc in starts.values()),
          "Table and emitted positions disagree")
    return tuple(result.bind(t) for t in triggers)


def study(exe,reference,latest,root,index,wells):
    widths,hits=native(exe,reference,latest)
    src=inventory(*load_sources(root,index,wells))
    direct=tuple(name.encode("ascii") for name in src.callbacks)
    names=tuple(d.name.encode("ascii") for d in src.definitions)
    declarations=tuple(dict.fromkeys(d.name.encode("ascii") for d in src.declarations))
    check(set(direct)<=set(names)==set(declarations) and len(direct)==1202 and len(names)==4605,
          "Unexpected adapted source scope")
    # These are comparison cohorts only. No ordinal is returned as a native index.
    bare={name:registry_hash(name) for name in names}
    callbacks=b"".join(pack("<I",bare[name]) for name in direct)
    check(digest(callbacks)=="847916a8f42255de917c521a52a4b5850349c4de7c099336230cc7898a01090e",
          "Callback stream differs from slot 43")
    first={name:i for i,name in enumerate(declarations)}
    defs={name:i for i,name in enumerate(names)}
    return dict(reference=98348,target=98858,verified_reference_bytes=sum(b-a for a,b,_ in WINDOWS),
                candidate_sites={k:hex(v) for k,v in sorted(hits.items())},
                opcode_widths=len(widths),width_sha256=digest(widths),reference_opcode2_bias=2016,
                source_definitions=len(names),distinct_bare_hashes=len(set(bare.values())),
                callbacks=len(direct),callback_hashes_sha256=digest(callbacks),
                declaration_definition_disagreements=sum(first[n]!=defs[n] for n in direct),
                callback_bucket_counts={str(size):len({bare[n]&(size-1) for n in direct})
                                        for size in (16,256,1024,4096)},
                verified_ten_indices=0,target_instruction_proof=False,verified_sync=0,
                complete_inputs_added=0,ten_slot43=None,ten_slot47=None)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for key in ("exe","reference","latest","root","index","wells"):
        cli.add_argument(key,type=Path)
    print(json.dumps(study(**vars(cli.parse_args())),sort_keys=True,indent=2))
