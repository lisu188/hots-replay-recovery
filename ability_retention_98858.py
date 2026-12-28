"""Verify the post-dispatch retention test and its command-specific callbacks offline."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack, unpack_from

from command_creator_98858 import OLD, NEW, LATEST, TEXT, TEXT_RVA, check, locate, structure
from lift_protocol_98785 import Image
from verify_dispatch_group_native import pinned


CLASSES = (
    "CAbil", "CAbilEffect", "CAbilQueueable", "CAbilRedirect",
    "CAbilArmMagazine", "CAbilAttack", "CAbilAugment",
    "CAbilBehavior", "CAbilEffectInstant", "CAbilEffectTarget",
    "CAbilMorph", "CAbilMorphPlacement", "CAbilMove",
    "CAbilQueue", "CAbilRedirectInstant", "CAbilRedirectTarget",
    "CAbilRevive", "CAbilStop", "CAbilTransport",
)
# Each class has a reflected definition in descending order and an independent name table.
TABLES = {
    98348: (0x2ba1050, 0x2bda018),
    98785: (0x2ba0c80, 0x2bd9c48),
    98858: (0x2ba4250, 0x2bdd218),
}
COUNTS = (0, 0, 0, 0, 20, 3, 1, 2, 2, 4, 2, 2, 5, 2, 1, 1, 30, 6, 5)
# Direct edge to the registrar, command count load and edge to A27530 per concrete type.
REGISTRATIONS = (
    (0xa5204e, 0xbb61d0, 0xbb61e4, 0xbb61e9), (0xa5216d, 0xb91d80, 0xb91d8a, 0xb91d8f),
    (0xa5228c, 0xc03a40, 0xc03a50, 0xc03a55), (0xa523ab, 0xc07050, 0xc07064, 0xc07069),
    (0xa524ca, 0xba9920, 0xba993f, 0xba9944), (0xa52536, 0xba9a40, 0xba9a5f, 0xba9a64),
    (0xa525a2, 0xbc15f0, 0xbc1604, 0xbc1609), (0xa5260e, 0xbc16c0, 0xbc16d4, 0xbc16d9),
    (0xa5267a, 0xb996f0, 0xb996fa, 0xb996ff), (0xa526e6, 0xbc7ad0, 0xbc7ada, 0xbc7adf),
    (0xa52752, 0xc09730, 0xc09740, 0xc09745), (0xa527be, 0xc09790, 0xc097a0, 0xc097a5),
    (0xa5282a, 0xc0bb40, 0xc0bb4a, 0xc0bb4f), (0xa52896, 0xc0ee20, 0xc0ee2a, 0xc0ee2f),
    (0xa52902, 0xbd0630, 0xbd063a, 0xbd063f),
)
# The last two writes are tail calls.
ASSIGNMENTS = {
    5: (0xb91ea6, 0xb91e98, 0xb905a0),
    9: (0xba9b3d, 0xba9b31, 0xba6210),
    12: (0xb9982d, 0xb99817, 0xb9a4a0),
    15: (0xc0982e, 0xc0981d, 0xc09d80),
}
CALLBACKS = {5:(0,1,2), 9:(0,), 12:(0,), 15:(0,)}
WRITERS = {
    0xa27490, 0xa274a0, 0xa274b0, 0xa274c0, 0xa274d0, 0xa27510, 0xa27530, 0xa276e0,
    0xa276f0, 0xa27700, 0xa27710, 0xa27720, 0xa27730, 0xa27740, 0xa27750, 0xa27760,
    0xa27770, 0xa27780, 0xa277a0, 0xa277c0, 0xa277d0, 0xa277f0, 0xa27800, 0xa27810,
}

# Contiguous instruction ranges reviewed in IDA, hashed together with their boundaries.
SPANS = (
    (0x25f5b9, 0x25f5d6), (0x5e48d0, 0x5e4920), (0x5f06a0, 0x5f06d9), (0x97db00, 0x97dbe5),
    (0xa27370, 0xa27394), (0xa27430, 0xa2744e), (0xa27490, 0xa274a0), (0xa274a0, 0xa274b0),
    (0xa274b0, 0xa274c0), (0xa274c0, 0xa274d0), (0xa274d0, 0xa27504), (0xa27510, 0xa27523),
    (0xa27530, 0xa276db), (0xa276e0, 0xa276f0), (0xa276f0, 0xa27700), (0xa27700, 0xa27710),
    (0xa27710, 0xa27720), (0xa27720, 0xa27730), (0xa27730, 0xa27740), (0xa27740, 0xa27750),
    (0xa27750, 0xa27760), (0xa27760, 0xa27770), (0xa27770, 0xa27780), (0xa27780, 0xa27793),
    (0xa277a0, 0xa277b3), (0xa277c0, 0xa277d0), (0xa277d0, 0xa277e3), (0xa277f0, 0xa277f8),
    (0xa27800, 0xa27807), (0xa27810, 0xa27822), (0xa27830, 0xa27833), (0xa50b20, 0xa50b9a),
    (0xa51a70, 0xa51aad), (0xa51b50, 0xa51cd6), (0xa51f10, 0xa51fd4), (0xa51fe0, 0xa52935),
    (0xa52940, 0xa529aa), (0xa93100, 0xa93107), (0xb905a0, 0xb9067c), (0xb91d80, 0xb91ec3),
    (0xb996f0, 0xb99832), (0xb9a4a0, 0xb9a576), (0xba6210, 0xba62e1), (0xba9920, 0xba9a36),
    (0xba9a40, 0xba9c89), (0xbb61d0, 0xbb6280), (0xbc15f0, 0xbc16b5), (0xbc16c0, 0xbc17e3),
    (0xbc7ad0, 0xbc7b89), (0xbd0630, 0xbd0750), (0xbf5a30, 0xbf5bc1), (0xc03a40, 0xc03ad2),
    (0xc07050, 0xc07110), (0xc09730, 0xc0978f), (0xc09790, 0xc09833), (0xc09a50, 0xc09c04),
    (0xc09d80, 0xc09e20), (0xc0bb40, 0xc0bc38), (0xc0ee20, 0xc0ef2e), (0x201d1b0, 0x201d1e8),
    (0x201d230, 0x201d316), (0x201d320, 0x201d3f3), (0x201d410, 0x201d474), (0x202aaf0, 0x202aba0),
    (0x202af70, 0x202afaa), (0x2031750, 0x20317ae), (0x2031850, 0x20318fa), (0x2031c50, 0x2031dc8),
    (0x2031dd0, 0x2031e97),
)
BINDING = "cc3ba07646ea848a5ad2a4e1c1cce141ae9712e58a7cdc1f0d26142e2ba91544"
SITES = {
    "registrar": 0xa51fe0, "copy": 0xa51f10, "grow": 0xa51b50,
    "shrink": 0xa52940, "entries": 0xa50b20, "CAbilArmMagazine": 0xbb61d0,
    "CAbilAttack": 0xb91d80, "CAbilAugment": 0xc03a40, "CAbilBehavior": 0xc07050,
    "CAbilEffectInstant": 0xba9920, "CAbilEffectTarget": 0xba9a40, "CAbilMorph": 0xbc15f0,
    "CAbilMorphPlacement": 0xbc16c0, "CAbilMove": 0xb996f0, "CAbilQueue": 0xbc7ad0,
    "CAbilRedirectInstant": 0xc09730, "CAbilRedirectTarget": 0xc09790, "CAbilRevive": 0xc0bb40,
    "CAbilStop": 0xc0ee20, "CAbilTransport": 0xbd0630, "setter": 0xa27530,
    "lookup": 0x2031750, "select": 0x2031dd0, "post": 0xbf5a30,
    "checking": 0x202af70, "form": 0x2031c50, "user": 0x2031850,
    "driver": 0x97db00, "redirect": 0xc09a50, "CAbilAttack_keep": 0xb905a0,
    "CAbilEffectTarget_keep": 0xba6210, "CAbilMove_keep": 0xb9a4a0, "CAbilRedirectTarget_keep": 0xc09d80,
}
UNMATCHED = {"inner":0x201d410, "source1":0x201d230, "source2":0x201d320}


def class_layout(pe, build):
    first, names = TABLES[build]
    sizes = []
    for i, expected in enumerate(CLASSES):
        code, address, length = unpack("<QQQ", pe.read(names + 24*i, 24))
        check((code, length) == (i, len(expected)), "Wrong enumeration entry")
        check(pe.read(address-pe.base, length+1) == expected.encode()+b"\0", "Wrong class name")
        desc = pe.read(first - 96*i, 96)
        check(unpack_from("<QQ", desc) == (address, length), "Wrong definition pointer")
        family, total, kind, size, _, abstract = unpack_from("<IIIIII", desc, 72)
        check((family, total, kind, abstract) == (0, 19, i, int(i<4)) and size>0,
              "Definition does not match enumeration")
        sizes.append(size)
    check(unpack("<Q", pe.read(names+24*19,8))[0] == 0xffffffff, "Wrong enum boundary")
    return sizes


def binding(code):
    h = sha256()
    for a,b in SPANS:
        h.update(pack("<II",a,b))
        h.update(code[a-TEXT_RVA:b-TEXT_RVA])
    return h.hexdigest()


def validate(code):
    check(binding(code) == BINDING, "98348 retention code changed")

    def get(a,n):
        return code[a-TEXT_RVA:a-TEXT_RVA+n]

    def relative(end):
        return end+unpack("<i",get(end-4,4))[0]

    for src,dst in ((0x25f5d1,0x97db00), (0x97db04,0xa51fe0),
                    (0xbf5b3a,0x2031dd0), (0x2031de1,0x202af70), (0x2031e39,0xa93100),
                    (0x2031e55,0x2031750), (0x2031e66,0xa27370), (0x2031776,0xa51a70),
                    (0x203178a,0xa27430), (0x20318c3,0xa27370), (0xc09dc8,0xa27370)):
        check(get(src,1)==b"\xe8" and relative(src+5)==dst, "Different retention call")
    mask, table = relative(0xa51a90), relative(0xa51aa6)
    check(table == 0x3602d60+0x1530 and mask==0x3602d60+0x32360, "Different registry")
    default = relative(0xa2762f)
    check(default==0xa27830 and get(default,3)==b"\x32\xc0\xc3", "Wrong default predicate")
    check(get(0xa2762f,8)==bytes.fromhex("48898c1a88000000") and
          get(0xa27388,8)==bytes.fromhex("488b840a88000000") and
          get(0xa277aa,8)==bytes.fromhex("4c89840a88000000"), "Wrong predicate slot")
    ends = dict(SPANS)
    transfers = {}
    overrides = {}
    for kind,(edge,init,size,call) in enumerate(REGISTRATIONS,4):
        check(get(edge,1)==b"\xe8" and relative(edge+5)==init==SITES[CLASSES[kind]], "Registrar mismatch")
        check(get(size,2)==bytes([0xb2,COUNTS[kind]]) and get(call,1)==b"\xe8"
              and relative(call+5)==0xa27530, "Wrong command count")
        if kind<8:
            flag = edge + 0xc7
            check(get(flag,2)==b"\x80\x0d" and relative(flag+6)+1==mask
                  and get(flag+6,1)==bytes([1<<kind]), "Wrong inlined registration")
        else:
            check(get(edge+10,5)==b"\xba"+pack("<I",kind) and relative(edge+22)==0x3602d60
                  and relative(edge+27)==0xa51f10, "Wrong class insertion")
        for a in range(init,ends[init]-4):
            if get(a,1) not in (b"\xe8",b"\xe9"):
                continue
            dst = relative(a+5)
            if dst not in WRITERS:
                continue
            transfers[a] = dst
            if dst==0xa277a0:
                check(kind in ASSIGNMENTS and kind not in overrides, "Unexpected override")
                write,lea,fn = ASSIGNMENTS[kind]
                check(a==write and get(lea,3)==b"\x4c\x8d\x05" and relative(lea+7)==fn,
                      "Changed callback assignment")
                overrides[kind]=fn
    check(len(transfers)==211 and set(transfers.values())==WRITERS
          and overrides.keys()==ASSIGNMENTS.keys(), "Incomplete registrar review")
    return dict(spans=len(SPANS), byte_count=sum(b-a for a,b in SPANS), binding=BINDING,
                transfers=len(transfers), writers=len(WRITERS), default=hex(default),
                callback_writes={CLASSES[k]:hex(v) for k,v in overrides.items()})


def decision(flags, kind, slot, *, active=True, usable=True, enabled=None,
             context_bit=None, second=None, redirect_result=None):
    """Return keep or retire plus any callback output byte. None means unresolved.

    kind=None denotes a null ability. usable includes the handle, catalog and slot
    sentinel checks for a non-null ability. context_bit includes successful lookup
    of the required typed object. A redirected result must be supplied separately.
    """
    check(0<=flags<=0xffffffff and 0<=slot<=255, "Out of range")
    if not flags & 0x18 and (kind is None or not usable or slot==255):
        return False, None
    if flags & 8 and not active:
        return False, None
    if flags & 0x80000:
        return True, None
    if flags & 8 and kind is None:
        return True, 3
    if flags & 0x40:
        return True, None
    if kind is None or not usable or kind not in CALLBACKS or slot not in CALLBACKS[kind]:
        return False, None
    if enabled is False:
        return False, None
    if kind==15:
        if redirect_result is None or (enabled is None and redirect_result[0]):
            return None, None
        return redirect_result
    if context_bit is False or (kind==12 and second is not None and second>2):
        return False, None
    if enabled is None or context_bit is None or (kind==12 and second is None):
        return None, None
    return True, (3 if kind==5 and slot==0 else 2)


def inspect(old, prior, latest, text):
    stages = [(98348,old,OLD,0),(98785,prior,NEW,0),(98858,latest,LATEST,0x3000)]
    images = {}
    for build,path,pin,_ in stages:
        block = pinned(path,pin)
        images[build] = dict(bytes=len(block),sha256=pin[1],
                             sizes=class_layout(Image(block),build),
                             tables=[hex(v) for v in TABLES[build]])
    check(images[98348]["sizes"]==images[98785]["sizes"]==images[98858]["sizes"],
          "Different class layouts")
    from_98348 = Image(pinned(old,OLD))
    check(from_98348.read(0x26a8718,1)==b"\xff", "Different command index sentinel")
    code = validate(pinned(text,TEXT))
    a,b,c = [structure(path,pin,shift) for _,path,pin,shift in stages]
    middle, now = locate(a,b,SITES), locate(a,c,SITES)
    check(locate(b,c,middle)==now, "Non-transitive metadata match")
    return dict(images=images,text98348=TEXT,code=code,
                registration=[dict(index=k, name=nm, capacity=COUNTS[k],
                                   custom=list(CALLBACKS.get(k,()))) for k,nm in enumerate(CLASSES)],
                sites={k:[hex(x[k]) for x in (SITES,middle,now)] for k in SITES},
                excluded_helpers={k:hex(v) for k,v in UNMATCHED.items()},
                instruction_builds=[98348], metadata_only=[98785,98858],
                catalog_state_verified=False, redirect_resolved=False,
                historical_manager_verified=False, promoted_inputs=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("old","prior","latest","text","output"):
        cli.add_argument(name,type=Path)
    args=vars(cli.parse_args())
    out=args.pop("output")
    receipt=inspect(**args)
    with out.open("xb") as f:
        f.write((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
    print(receipt["code"],len(receipt["sites"]))
