"""Galaxy object bodies consumed by slot 47 in the 98348 reference."""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
from struct import pack, unpack_from
from zlib import crc32

from command_creator_98858 import locate, structure
from dispatch_layout_98858 import LATEST, TEXT
from lift_protocol_98785 import OLD_PE, Image, pinned
from literal_inputs_98785 import check, digest
from sound_live_globals_98858 import assignments, load_sources, typed_native
from sound_startup_98858 import original_native
from verify_dispatch_group_native import TEXT_RVA
from verify_sound_registry import verify as check_sound


TABLES={11:0x26b3be0,15:0x26b4e98,16:0x26b4bb8,17:0x26b4fa0,19:0x26b4f18,22:0x26b4d70}
# Byte sizes and offsets refer to the object, not the 16-byte registry entry.
ENDS={11:0x14,15:0xd4,16:0x18,19:0x24,22:0x30}
METHODS={11:0xacf750,15:0xae9340,16:0xae8ec0,19:0xae9380,22:0xae9400}
WINDOWS=(
    (0xacf750,0xacf755,"7afd318b638293fdafe632f2a392190f60142ff4f6383992479778d68182dec1"),
    (0xae9340,0xae9345,"f0d0c18ef82a533c9a17ec727a24382630fc848ae331f75b2dcfec50bcece219"),
    (0xae8ec0,0xae8ecf,"ef86e99b8d8e41eed51bdb09c7c9cc634bb190a5b36c63a4d951d2c0b3547eab"),
    (0xae9380,0xae9385,"7725e23d6cee4b2d79fbfe3c2d79ea7741b49a687b534e5186aa71ebfa106a73"),
    (0xae9400,0xae9405,"19909f5babf401e174cef9c8dcb89e2122221ea4da635cc84a0d22774110136f"),
    (0xae17a0,0xae17f3,"83703d1d4cc4e9a321b98ef4a14356cdff34cea342477c2069b317d3cb84b271"),
    (0xac55e0,0xac575c,"e8a58765b35ed24c03805b85eb8762263cc089a865632dcaaaf71ab55046a068"),
    (0xac5760,0xac5954,"6273efc1213fdf37e269f383efdbc6202b895f2608ca1b9574619fba3a3b7357"),
    (0x5ec660,0x5ec6b4,"6516f3a1a5dc90493697f52eabe9fdc55145537f8e05df9c82f007ec01da07e1"),
    (0x2d71a0,0x2d7222,"eba8959bc9d697bcd38402bfc390dbddcd65f32c95396c79fa31639b122d7eb4"),
    (0xaedd20,0xaede9e,"45b5e7889ec665b46a27c7ea6198898c12d898a6a874324276468ff90c8bf743"),
    (0xae1860,0xae19c1,"176f1cfe0d6b432a920aece7c7013b390951512caacc11e7140b23bbdcad636f"),
    (0x20c5df0,0x20c5e58,"5e2fb2808e3098cbf8cb1eb5248661ec49492fc4bf7d2a9f8b8bebc63897d56d"),
    (0x20c6090,0x20c60a1,"506a30ae7ed0e812f0de95b003fe04c696f0d613b67316a75fdd672169da7e1b"),
    (0x20c5ef0,0x20c5f08,"1103955bb42234908e3bea6ddde835a621c3972a711db982d6b5c26f7839c177"),
    (0x20c8380,0x20c83d7,"7d1e4bb6179cd241cf7931b8b6868706cc99773b4686f03799b2a5f67a4880dc"),
    (0xc29ca0,0xc29cb1,"ca119948d1147c060d10b5a249d57e0fac20acaf8af4c253198d1f440b129db5"),
    (0xc29b30,0xc29ba9,"55212735667dcd2424ce1f1131e8f544093c9103db7d01c483cf43027cbf423e"),
    (0xae3260,0xae32a7,"5652d4982fdb48e647824e62c93c6cdc1b0b8b25f1cc0edac8c3d23c8b3feaad"),
    (0x20d3ae3,0x20d3b5d,"218d354012bf67211113f1890e09da0053ffd645b01152487cb3b1316a4c19ae"),
    (0x20d6142,0x20d6307,"3713d9ad6beb3f01259e2a6372f2f864cb52522afe7873d57dde7fcf79ea10e8"),
    (0xac5fa0,0xac6001,"d1e91cecc6b26669197540c2f38703f7082bc4fac122d0ae05f54641db4f74d2"),
    (0xac6280,0xac6392,"7417169638bbd8f60b8bf71827faf9215478ef19fd95af3f69aecc46a7f76836"),
    (0xaee690,0xaee774,"645f349299227c1c9a9c0211cfea3c04c498e2e817fa1884e47a29238e8b6df5"),
    (0xae6c70,0xae6c78,"36d47cc8d966d56973b08ec4cc447306dca1ce7bde92ec1aa6476057cf336315"),
    (0xae6af0,0xae6af9,"243711e8728db7c0394851ffb44686c05129cd2b8420876ca25ab0316f2d372f"),
    (0xae6c90,0xae6c93,"b6cbececf1b07e74f37d57710c68c31f0b92cb08d51093252b321b07542e177b"),
    (0x1ff6390,0x1ff63a5,"e05771637cebe28880f310e7af9c59e76601a749f342abda49d8e749060ef17f"),
    (0xacb470,0xacb483,"898ed749ae36dbb7d4b888220f3f9bc931146de059826501896f63d902ada663"),
    (0xae42f0,0xae4303,"d6f5c89e2530f16edeefde596892dc22a9d927bf1cec49b74c8af4f968525f19"),
    (0xae43c0,0xae43e6,"666e2ddae516ec8f11261666237f060bbc49cfaf1515919032d14f473f563dfe"),
    (0xae4410,0xae4436,"ad2b023cfda9655cea3bf558e7359bb11782184619651e50b7e5e72468768fc4"),
    (0xae7090,0xae7135,"e4832d2a763d878591b11c7723b5ac67f1975af026ee5721859625e2fd4ffb6c"),
    (0x6e4360,0x6e43c7,"6b626b96ef31b936fe9bce976501e76fd6d11a948be2ad7fad6b3764b705e25e"),
    (0xaee780,0xaee801,"b92e70164bd59df23e62d969c006d1081f88738ef1e2efbd4c04a00fae63c859"),
    (0xaee0f0,0xaee15b,"c2a59ffca4a6b031a9b18d44a21b22c974e7a7f080246bb949aef80391359c8d"),
    (0xac5d80,0xac5deb,"fcf42d7697ca3963a974741a790742c9936b719cce205b86e7a513d1a89c195c"),
    (0x2d7222,0x2d7229,"3661851e35523d9506e789beba8e9970cafdb8ea49f111c203495243a95e601d"),
)


def integer(value,width):
    check(type(value) is int and 0<=value<1<<(8*width),"Out of range scalar")
    return value.to_bytes(width,"little")


@dataclass(frozen=True)
class Link:
    # None explicitly represents a null pointer. An unobserved pointer is not a Link.
    catalog_index:int | None

    def encode(self):
        return integer(65535 if self.catalog_index is None else self.catalog_index,2)


@dataclass(frozen=True)
class Players:
    mask:int

    def encode(self):
        return integer(self.mask,4)


@dataclass(frozen=True)
class Units:
    state:int
    tags:tuple

    def encode(self):
        return (integer(self.state,8)+integer(len(self.tags),4)
                +b"".join(integer(v,4) for v in self.tags))


@dataclass(frozen=True)
class Timer:
    flags:bytes
    state:bytes

    def encode(self):
        check(type(self.flags) is bytes and len(self.flags)==5
              and type(self.state) is bytes and len(self.state)==12,"Timer layout")
        return self.flags[:1]+self.flags[4:]+self.flags[1:4]+self.state


@dataclass(frozen=True)
class Sound:
    link:Link
    inner:bytes
    outer:bytes

    def encode(self):
        check(type(self.link) is Link and type(self.inner) is bytes and len(self.inner)==31
              and type(self.outer) is bytes and len(self.outer)==17,"Sound layout")
        return self.link.encode()+self.inner+self.outer


TYPES={11:Players,15:Sound,16:Link,19:Timer,22:Units}


def payload(kind,body):
    check(kind in TYPES and type(body) is TYPES[kind],"Unrecovered object class or wrong body")
    return body.encode()


def capture(kind,raw,*,catalog=None,arrays=None):
    """Use only supplied snapshot bytes. Pointer maps are explicit, local to the same snapshot."""
    check(kind in ENDS and type(raw) is bytes and len(raw)>=ENDS[kind],"Incomplete object")
    def pointer(offset):
        return unpack_from("<Q",raw,offset)[0]
    def descriptor(offset):
        p=pointer(offset)
        if p==0:
            return Link(None)
        check(catalog is not None and p in catalog and type(catalog[p]) is bytes
              and len(catalog[p])>=0x42,"Missing catalog object")
        return Link(unpack_from("<H",catalog[p],0x40)[0])
    if kind==11:
        return Players(unpack_from("<I",raw,0x10)[0])
    if kind==16:
        return descriptor(0x10)
    if kind==19:
        return Timer(raw[0x10:0x15],raw[0x18:0x24])
    if kind==22:
        n=unpack_from("<I",raw,0x18)[0]
        p=pointer(0x28)
        if not n:
            return Units(pointer(0x10),())
        check(p and arrays is not None and p in arrays and type(arrays[p]) is bytes
              and len(arrays[p])>=4*n,"Missing unit members")
        return Units(pointer(0x10),unpack_from("<"+str(n)+"I",arrays[p]))
    inner=raw[0xa0:0xaf]+raw[0xb0:0xc0]
    outer=raw[0xc0:0xc9]+raw[0xcc:0xd4]
    return Sound(descriptor(0x98),inner,outer)


def after_hash(kind,raw):
    """Return post-visit bytes. Native signed-byte writeback never modifies the caller's capture."""
    check(kind in ENDS and type(raw) is bytes and len(raw)>=ENDS[kind],"Incomplete object")
    if kind not in (15,19):
        return raw
    off=0xc8 if kind==15 else 0x14
    return raw[:off]+pack("<i",unpack_from("<b",raw,off)[0])+raw[off+4:]


def immediate(kind):
    """Successful constructor before caller writes. No sound or soundlink defaults."""
    if kind==11:
        return Players(0)
    if kind==19:
        return Timer(bytes.fromhex("0001000001"),bytes(12))
    check(kind==22,"No verified fixed initial state")
    return Units(0,())


def native(exe,reference,latest):
    old=Image(pinned(exe,OLD_PE))
    code=pinned(reference,TEXT)
    new=Image(pinned(latest,LATEST))
    def read(a,n):
        return code[a-TEXT_RVA:a-TEXT_RVA+n]
    for a,b,h in WINDOWS:
        check(digest(read(a,b-a))==h,"Changed class method at "+hex(a))
    typed_native(exe,reference)
    original_native(exe,reference)
    check_sound(exe,reference)
    sites=dict(players=0xae17a0,sound=0xac55e0,inner=0xac5760,descriptor=0x5ec660,
               timer=0xaedd20,units=0xae1860,timer_reset=0xaee690,units_release=0xae7090)
    pointers={}
    for kind,table in TABLES.items():
        for delta in (0x18,0x20,0x50,0x68):
            name=f"class_{kind}_{delta:x}"
            addr=unpack_from("<Q",old.read(table+delta,8))[0]-old.base
            sites[name]=addr
            pointers[name]=unpack_from("<Q",new.read(table+0x3000+delta,8))[0]-new.base
    hits=locate(structure(exe,OLD_PE,0),structure(latest,LATEST,0x3000),sites)
    check(all(hits[k]==v for k,v in pointers.items()),"Different class vtable")
    for kind,target in METHODS.items():
        check(sites[f"class_{kind}_68"]==target,"Wrong checksum entry")
    for a,b in ((0xacf750,0xae17a0),(0xae9340,0xac55e0),(0xae8eca,0x5ec660),
                (0xae9380,0xaedd20),(0xae9400,0xae1860),(0xac55f7,0xac5760),
                (0xac577b,0x5ec660),(0xac58b1,0x2d71a0),(0xae4419,0xae7090),
                (0xae70cc,0x6e4360),(0xae43c9,0xaee780),(0x20d62f2,0xac5fa0)):
        check(read(a,1) in (b"\xe8",b"\xe9") and a+5+unpack_from("<i",read(a+1,4))[0]==b,
              "Wrong object call")
    return hits


def study(exe,reference,latest,root,index,wells):
    from galaxy_sync47_98858 import native as verify_47, table_crc
    hits=native(exe,reference,latest)
    table,_,_=verify_47(exe,reference,latest)
    _,files=load_sources(root,index,wells)
    _,_,events=assignments(files)
    classes={"playergroup":11,"unitgroup":22,"timer":19}
    bodies={k:payload(k,immediate(k)) for k in classes.values()}
    order=[classes[kind] for name,kind in events if kind!="soundlink"]
    check(Counter(order)=={11:358,22:747,19:713} and len(events)==2106,"Different globals")
    data=b"".join(bodies[k] for k in order)
    check(table_crc(table,data)==crc32(data),"Constructor CRC mismatch")
    return dict(reference=98348,target=98858,conditional_classes=dict(sorted(Counter(order).items())),
                candidate_sites={k:hex(v) for k,v in hits.items()},verified_method_bytes=sum(b-a for a,b,h in WINDOWS),
                isolated_lengths={k:len(v) for k,v in bodies.items()},isolated_bytes=len(data),
                isolated_sha256=digest(data),isolated_crc32=hex(crc32(data)),
                constructor_class_digest=digest(bytes(order)),unresolved_soundlinks=len(events)-len(order),
                live_state_verified=False,target_instruction_proof=False,ten_slot47=None,verified_sync=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("exe","reference","latest","root","index","wells"):
        cli.add_argument(name,type=Path)
    print(json.dumps(study(**vars(cli.parse_args())),sort_keys=True,indent=2))
