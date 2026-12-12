"""Verify the implicit descriptor and shadow path on pinned static images. Execute no client code."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from struct import unpack_from

from command_creator_98858 import OLD, NEW, LATEST, TEXT, TEXT_RVA, check, locate, structure
from command_target_writer_98858 import verify
from pool_unwind_98785 import load
from verify_dispatch_group_native import pinned

# Contiguous instruction spans checked against IDA output on the pinned 98348 text.
SPANS = {
    0x202af70:(0x202afaa,"3a5988181c6d5d8b02f513b2029cea9a6d53b42c593952c657aaf1e11342ec3e"),
    0x202b590:(0x202b781,"ee5052f0922c40c57f3350030ae73f879df8f4efe5efaadd7421a638c3594fa4"),
    0x20317b0:(0x2031844,"50785c4082c7d1523a4cf2479edc6d9a21a9cb0e554362003dc37a3c2d54bd52"),
    0x2031900:(0x2031a4a,"21ab232aa59c8e79296330467ca943606a50b45e4dc615483207c5d617618ec2"),
    0x2031c20:(0x2031c49,"9f8dbfa36036b080c2083e279b98477ff45937381d3117cd2382d2d78d8c85fb"),
    0x2031c50:(0x2031dc8,"26273615f87ae5f376988eab22e3d5bb93da1b40970c933d38e16e9b89b9459b"),
    0x20320c0:(0x2032195,"727c457527cd1be53c758aa1061dc91514d835869246301569ca10bd5006b3f0"),
    0x6d0ec0:(0x6d0edb,"6e9f370b8888d289b51326900627aaed2f0e4db70df1add2a731ab03c55f35cf"),
    0x6d0ee0:(0x6d0f30,"bb249f130bc40f93ddf7eb463fee7146229374b9592b8efa22272b0ea6650e29"),
    0xa35360:(0xa35384,"7b55f8c50eee3eb1d8b143c278d3c83a3f744c2d7048957cd74a57c1b946cc04"),
    0xa35390:(0xa3539d,"fd05638ce8474fad39c0728dacbd5f6915654684d7530bd9904e6aea830fc215"),
    0x6d1b00:(0x6d1cd7,"899d46c8449d06ac914ff0733b499146c69746775d1e2e3169905b44fccc3895"),
    0x6d1d6c:(0x6d1da0,"158ba5d398b42c588de771ff7ff5cb18a04a767f776842fa94a35accf65a99d9"),
    0x6d4250:(0x6d4406,"da8cba15c8a2fee23416ed2668d61c41d5607a2b1c9b2c05c2110a65dffbbaf5"),
    0x6d4854:(0x6d488d,"c3a6f9f41b0a6b76ae4d50daf402ad9c514634ada121655d0fd1b4017e23dfad"),
    0x6d460f:(0x6d4672,"4f1e42cd1bac58c4374196825648bc00830baad57b6a4c359835b887cc4a2d09"),
    0x6d55ca:(0x6d55f7,"4e53a1be4d6b6a828916f9e8fa686271d867dd601b16e7fb61d80484955266ca"),
}
SITES = dict(basic=0x202af70,compare=0x202b590,target_class=0x20317b0,install=0x2031900,
             valid=0x2031c20,shape=0x2031c50,assign=0x20320c0,read_ref=0x6d0ec0,
             write_ref=0x6d0ee0,active=0x2031620)
SLOTS = {8:"install",16:"read_ref",24:"write_ref",40:"active",48:"assign"}


def validate_text(code):
    for start,(end,expected) in SPANS.items():
        check(sha256(code[start-TEXT_RVA:end-TEXT_RVA]).hexdigest()==expected,
              f"Different producer instructions at {start:#x}")


def predicate(flags, ability_present, mask):
    """Null ability, descriptor flag 3. Other forms require their own callback paths."""
    if ability_present or not flags & 8:
        return None
    return bool((flags & 0x40000) or (mask & 0x30))


def step(wrapper, shadow_active, primary_mask, shadow_mask, equal):
    """One successful pass at 6D1B00. Both descriptors ordinary, primary active, stable objects."""
    check(primary_mask in (16,32) and shadow_mask in (0,16,32), "Unsupported target")
    check(not equal or primary_mask==shadow_mask, "Inconsistent target comparison")
    flags = 0x80108
    check(predicate(flags,False,primary_mask), "Invalid primary")
    bypass = (wrapper & 5)==4
    if not bypass and not shadow_active:
        return (27,)
    events = []
    if not equal:
        events.append(104 if primary_mask==16 else 105)
        # 20317B0 supplies class 3 to +30 for this descriptor. Copy leaves +58 untouched.
        shadow_mask = primary_mask
    if not (shadow_active and predicate(flags,False,shadow_mask)):
        events.append(103)
    return tuple(events)


def enumerate_shapes():
    results = {}
    for wrapper,active in product((0,1,4,5),(False,True)):
        counts = Counter()
        for primary,shadow in product((16,32),(0,16,32)):
            for equal in ([False,True] if primary==shadow else [False]):
                events = step(wrapper,active,primary,shadow,equal)
                if 103 in events:
                    check(wrapper==4 and not active,"Unexpected state-two route")
                counts["+".join(map(str,events)) or "unchanged"] += 1
        results[f"{wrapper}/{int(active)}"] = counts
    return results


def inspect(old,prior,latest,text):
    writers = verify(old,prior,latest,text)
    validate_text(pinned(text,TEXT))
    inputs = ((old,OLD,0),(prior,NEW,0),(latest,LATEST,0x3000))
    a,b,c = [structure(*args) for args in inputs]
    middle,latest_sites = locate(a,b,SITES),locate(a,c,SITES)
    check(locate(b,c,middle)==latest_sites, "Unstable instruction locations")
    for (path,pin,shift),sites in zip(inputs,(SITES,middle,latest_sites),strict=True):
        image = pinned(path,pin)
        opt = unpack_from("<I",image,60)[0]+24
        base = unpack_from("<Q",image,opt+24)[0]
        read = load(path,pin)[2]
        for offset,name in SLOTS.items():
            ptr = unpack_from("<Q",read(0x2657a68+shift+offset,8))[0]
            check(ptr-base==sites[name],"Vtable pointer disagrees with metadata")
    return dict(images=writers["images"],text98348=TEXT,verified_spans=len(SPANS),slots=SLOTS,
                rvas={k:[hex(v[k]) for v in (SITES,middle,latest_sites)] for k in SITES},
                instruction_builds=[98348],metadata_only=[98785,98858],successful_ordinary=enumerate_shapes(),
                historical_wrapper_known=False,legacy_issue_target_verified=False,promoted_inputs=0)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("old","prior","latest","text","output"):
        cli.add_argument(key,type=Path)
    args = vars(cli.parse_args())
    out = args.pop("output")
    receipt = inspect(**args)
    with out.open("xb") as f:
        f.write((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
    print(receipt["rvas"]["install"],receipt["successful_ordinary"]["4/0"])
