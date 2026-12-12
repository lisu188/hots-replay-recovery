"""Verify the native SoundWait predicate and its relation to event 46 without running any client."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from command_creator_98858 import locate
from dispatch_layout_98858 import LATEST
from pool_unwind_98785 import OLD, NEW, load
from verify_dispatch_group_native import TEXT, TEXT_RVA, pinned
from verify_sound_offset_native import verify as verify_event

MASK = 0xffffffff
SITES = dict(wait=0x20d5480, convert=0x989d00, arm=0xac64b0, play=0xac6750,
             periodic=0xac6080, receive=0xac61b0, gate=0x6899e0, dispatch=0x77bb60,
             position=0x13e0bc0, limit=0x13e09f0, invoke_wait=0x20035d9,
             constant_names=0xaf0b58, register_constant=0xaeea40)
# Include complete branch windows to catch changes between the interpreted sites.
WINDOWS = (
    (0xaf0b55,0xaf0b7d,"9d8b9ef6e45feac409f2396d5d598336110c8f2128f5560a8eaee4d1d87b5a43"),
    (0xaeea4f,0xaeea98,"5cef9dc84e31e8796d12ea312d04c63a5aca0443f275fefb8b54139d004dd3b3"),
    (0x20d549a,0x20d54e8,"237484c17dc36a14875dc0af302d5367b25a0f62b336b771cf64a4429e4072d6"),
    (0xac60db,0xac6115,"1ebe9beccf3a79100a06b5cb2bb44f627f27555df1712f9d6053627ecf0a66aa"),
    (0xac61b0,0xac6257,"fc5b2a0f85a3d0e50f016bb760ae97770c50ac4cc29eadc43318c6520aade8fd"),
    (0xac64b0,0xac64f7,"e3f46f726264cbd2a4eec21abc82a2e3ef99473ef211d8513d6080c20d7db383"),
    (0xac6750,0xac67ba,"e884e9f2a42c61ba660776c6be649d51f9a8bddc8d31e2d9f3f68f1d7167f1b4"),
    (0x6899e0,0x689ace,"77ebe1eda880ec374ced0bbc5a7e27a78fab7083ec54d0c991bdd04c5ac0e4d6"),
)


def check(ok,why):
    if not ok:
        raise ValueError(why)


def milliseconds(fixed):
    return ((fixed*1000)&MASK)>>12


def report(mode,threshold,active,blocked,local_user,received,busy,status,position,limit):
    """Evaluate the periodic path for one valid object. None means no backing pointer."""
    if not active or mode==MASK or blocked or received & (1<<(local_user&31)) or busy:
        return False
    if status is None or status==3:
        return True
    if status==0:
        return False
    if mode==0:
        return (position&MASK)>=(threshold&MASK)
    return mode==1 and ((limit-position)&MASK)<=(threshold&MASK)


def receive(mode,threshold,received,reporter,required,eligible):
    """State writes to +C8,+CC,+D0 after the listener and any normal completion callback."""
    mask = received | (1<<(reporter&31))
    if (required & eligible & 0xffff) & ~mask:
        return mode,threshold,mask
    return MASK,0,0


def exercise():
    check([milliseconds(v) for v in (0,1,4095,4096,1<<29)]==[0,0,999,1000,0],"Conversion")
    def test(status,position,limit,mode=1,threshold=0,**kw):
        args = dict(active=True,blocked=False,local_user=4,received=0,busy=False)
        return report(mode,threshold,status=status,position=position,limit=limit,**(args|kw))
    cases = [test(None,0,100),test(3,0,100),not test(0,100,100),test(2,100,100),
             not test(2,99,100),not test(2,101,100),test(2,98,100,threshold=2),
             test(2,2,100,0,2),not test(2,1,100,0,2),not test(3,0,0,MASK),
             not test(None,0,0,received=16),not test(3,0,0,busy=True),
             not test(3,0,0,blocked=True),not test(None,0,0,active=False),
             test(None,0,0,received=32),test(1,MASK,0,threshold=1)]
    check(all(cases),"Dispatch boundary")
    partial = receive(1,0,0,4,0x31,0x30)
    check(partial==(1,0,16) and receive(*partial,4,0x31,0x30)==partial and
          receive(*partial,5,0x31,0x30)==(MASK,0,0),"Acknowledgement transition")
    return dict(conversions=5,dispatch=len(cases),receipt=3)


def verify_code(code):
    def op(rva,hex_bytes):
        data = bytes.fromhex(hex_bytes)
        check(code[rva-TEXT_RVA:rva-TEXT_RVA+len(data)]==data,f"Unexpected code at {rva:x}")
    def rel(rva,prefix,target):
        op(rva,prefix)
        off = rva+len(bytes.fromhex(prefix))
        check(off+4+unpack_from("<i",code,off-TEXT_RVA)[0]==target,f"Unexpected target at {rva:x}")
    for lo,hi,pin in WINDOWS:
        check(sha256(code[lo-TEXT_RVA:hi-TEXT_RVA]).hexdigest()==pin,f"Window mismatch at {lo:x}")
    # R8D = 0 then 16-15. The constant helper forwards that value to the +28 writer.
    op(0xaf0b55,"4533c0")
    rel(0xaf0b58,"488d0d",0x26b7f00)
    rel(0xaf0b63,"e8",0xaeea40)
    op(0xaf0b68,"ba10000000")
    rel(0xaf0b6d,"488d0d",0x26b7f18)
    op(0xaf0b74,"448d42f1")
    rel(0xaf0b78,"e8",0xaeea40)
    rel(0xaeea93,"e9",0x200f380)
    op(0x200f380,"48895c24084889742410574881ec80010000488bf9418bf0b134488bdae87e1d0000"
                 "488bc8e89620000048894310488bd3c7431808010000897328")
    rel(0x234d10,"488d15",0x29aaa40)
    rel(0x234d1c,"488d0d",0x4120b50+24*1250)
    check(unpack_from("<I",code,0x200accc+4*1250-TEXT_RVA)[0]==0x20035cf,"SoundWait VM")
    op(0x20035cf,"448b47f48b57f88b4ffc")
    rel(0x20035d9,"e8",0x20d5480)
    rel(0x20d54d6,"e8",0x989d00)
    op(0x989d00,"69c1e8030000c1e80cc3")
    rel(0x20d54e3,"e8",0xac64b0)
    # Once a wait context exists, its descriptor carries kind 3 and the full supplied word.
    op(0x20d5548,"c744242003000000895c2438")
    for site in (0xac6110,0xac64ed,0xac67b5):
        rel(site,"e8",0x6899e0)
    rel(0x689a82,"e8",0x13e0bc0)
    rel(0x689a8f,"e8",0x13e09f0)
    op(0x13e0bc0,"4c8b81b00200004d85c0750333c0c38b812402000084d2751e0f57c0f3480f2ac0"
                 "f3410f5e8088000000f30f59052e412601f3480f2cc0c3")
    rel(0x13e0bea,"f30f5905",0x2644d20)
    op(0x13e09f0,"488b81b00200004885c07501c384d274078b8098000000c38b8094000000c3")
    rel(0x689ab4,"e8",0x77bb60)


def verify(old,prior,latest,text):
    verify_event(old,text)
    verify_code(pinned(text,TEXT))
    images = []
    names = b"c_soundOffsetStart"+bytes(6)+b"c_soundOffsetEnd"+bytes(2)
    for path,pin,shift in ((old,OLD,0),(prior,NEW,0),(latest,LATEST,0x3000)):
        rows,descriptor,read = load(path,pin)
        check(read(0x26b7f00+shift,len(names))==names,"Offset constant names changed")
        if pin==OLD:
            check(read(0x29aaa40,10)==b"SoundWait\0" and
                  unpack_from("<f",read(0x2644d20,4))[0]==1000.0,"Wrong method or scale")
        images.append((rows,list(map(descriptor,rows))))
    a,b,c = images
    middle,current = locate(a,b,SITES),locate(a,c,SITES)
    check(current==locate(b,c,middle),"Different metadata maps")
    return dict(build_order=[98348,98785,98858],inputs=[dict(bytes=n,sha256=h) for n,h in (OLD,NEW,LATEST,TEXT)],
                sites_as_rvas={k:[hex(t[k]) for t in (SITES,middle,current)] for k in SITES},
                verified_instruction_builds=[98348],native_wait_ordinal=1250,
                start_mode=0,end_mode=1,disabled=MASK,checks=exercise(),
                object_offsets=dict(required=160,active=192,mode=200,threshold=204,received=208),
                inferred_target_handles=0,new_inputs=0,new_sync_records=0)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("old","prior","latest","text","output"):
        cli.add_argument(key,type=Path)
    args = vars(cli.parse_args())
    out = args.pop("output")
    receipt = verify(**args)
    with out.open("xb") as f:
        f.write((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
    print(receipt["checks"],len(receipt["sites_as_rvas"]))
