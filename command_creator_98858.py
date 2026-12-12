"""Check 98348 paired command creation and compare immutable PE metadata across builds."""
import argparse
from bisect import bisect_right
from collections import defaultdict
import json
from pathlib import Path
from struct import pack, unpack_from

from command_listener_98785 import ROLES
from dispatch_layout_98858 import LATEST
from pool_unwind_98785 import OLD, NEW, load
from verify_command_manager import verify as old_listener
from verify_dispatch_group_native import TEXT, TEXT_RVA, pinned

SITES = dict(ROLES, seed_start=0x6d2060, key_seed=0x6d20ba, create_key=0x6d3d00,
             increment=0x6d3d32, first_use=0x6d3d98, second_use=0x6d3dac,
             paired_cleanup=0x6d415c, high_water=0x20316f1, manager_copy=0x2031bd3,
             cleanup=0x2031ea0, owner_gate=0x2031c20, factory=0x6d1020,
             constructor=0x2031590, state_slot=0x2031620, target_slot=0x20320c0)


def check(test, why):
    if not test:
        raise ValueError(why)


def verify_code(code):
    def match(rva, expected):
        b = bytes.fromhex(expected)
        i = rva-TEXT_RVA
        check(code[i:i+len(b)] == b, f"98348 instruction mismatch at {rva:#x}")

    def edge(rva, prefix, dest):
        match(rva, prefix)
        end = rva + len(bytes.fromhex(prefix)) + 4
        displacement, = unpack_from("<i",code,end-4-TEXT_RVA)
        check(end+displacement == dest, f"Unexpected 98348 reference at {rva:#x}")

    # Copy two manager fields from the source after walking the entries.
    match(0x2031a50,"40554154415541564883ec38488b01488bea4c8bf1ff5008")
    match(0x2031bd3,"8b4520418946208b452441894624")
    first, second = 0x2f36d58, 0x2f36d30
    edge(0x6d2071,"488d0d",second)
    edge(0x6d2078,"e8",0x2031a50)
    edge(0x6d207d,"488d15",second)
    edge(0x6d2084,"488d0d",first)
    edge(0x6d208b,"e8",0x2031a50)
    edge(0x6d2090,"488d0d",first)
    edge(0x6d2097,"e8",0x20315d0)
    edge(0x6d20a3,"8b05",first+0x20)
    match(0x6d20a9,"0f970555edcc02c70582edcc0200000000")
    edge(0x6d20ba,"8905",0x33a0e40)
    # Increment before allocation. The stack copy supplies both lookups.
    edge(0x6d3d2c,"8b05",0x33a0e40)
    match(0x6d3d32,"ffc0")
    edge(0x6d3d34,"8905",0x33a0e40)
    match(0x6d3d3a,"89442468e8ede7c90033ed4c8bf04885c00f842f010000896808")
    edge(0x6d3d54,"488d0d",first)
    edge(0x6d3d5b,"488d05",0x2657ef8)
    match(0x6d3d62,"4889bc24a0000000498906498d7e1048892f33c048896f0848c747101000000041884628"
          "8b4424688bd04189462c49896e3049896e38")
    edge(0x6d3d98,"e8",0x2031640)
    match(0x6d3d9d,"418b562c")
    edge(0x6d3da1,"488d0d",second)
    match(0x6d3da8,"49894630")
    edge(0x6d3dac,"e8",0x2031640)
    match(0x6d3db1,"498b5e30488d54242049894638488bcb488b03ff5008")
    # Find-or-create fast path bypasses insertion. After insertion use unsigned max.
    match(0x2031640,"48895c241848897424208954241041564883ec30488b41088bda488b5110488bf1"
          "48c1e2044803d0483bc2741d0f1f00488b084885c974093959500f8498000000"
          "4883c010483bc275e6488b06488d542420448bc348897c2440488bceff5038488bd0488d4e08")
    edge(0x20316a7,"e8",0x2032290)
    match(0x20316e5,"8b5c2448395e20488b7c24400f435e20895e20")
    # Manager slot +38 receives the key in R8D, constructor gets it in EDX.
    match(0x6d103e,"418bd8e89ada84018bd3488bc8488bf0")
    edge(0x6d104e,"e8",0x2031590)
    match(0x6d1053,"33db488937")
    edge(0x6d1058,"488d05",0x2657a68)
    match(0x6d105f,"488906")
    match(0x2031590,"48895c2408574883ec20488d0577656200488bf94889018bda4883c108e83e95ffff"
          "c7475800000000488bc7895f50")
    match(0x2031620,"837958000f95c03ac2750332c0c30fb6c2894158b001c3")
    match(0x20320db,"488d7918488bf1488bda488bcfe873bb60fe84c0754ef6432030746e488d4e08"
          "e8708effff84c0743b488d542430488d4e08e89ef6ffff84c07429")
    # Nonzero +58 and the descriptor predicate are both required for states 1/2.
    match(0x6d4548,"33ed4c8bf1488b09")
    edge(0x6d456e,"e8",0x6d57b0)
    match(0x6d4573,"84c0751b")
    match(0x6d4592,"498b06")
    match(0x6d45a4,"488b4830488b01488d7908")
    match(0x6d45d9,"c7401067000300")
    match(0x6d460f,"8b4748894638c6463401498b06488b4830396958744a")
    edge(0x6d4625,"e8",0x2031c20)
    match(0x6d462a,"84c074418b470c488bd7c1e81383e001ffc0894630")
    match(0x6d466f,"896e30")
    for start,manager in ((0x6d4152,first),(0x6d4161,second)):
        match(start,"8b532c")
        edge(start+3,"488d0d",manager)
        edge(start+10,"e8",0x2031ea0)
    match(0x2031ea0,"48895c241848896c242057415641574883ec20488b79084c8d7908498b6f08448bf2"
          "48c1e5044803ef483bfd0f849e000000488b07488d5f1044397050740d")


def structure(path, pin, shift):
    data = pinned(path,pin)
    rows, desc, read = load(path,pin)
    opt = unpack_from("<I",data,60)[0]+24
    image, = unpack_from("<Q",data,opt+24)

    def ptr(addr):
        return unpack_from("<Q",read(addr+shift,8))[0]-image

    pair = pack("<Q32x",image+0x2657ac8+shift)*2
    check(read(0x2f36d30+shift,80)==pair and data.count(pair)==1,"Manager pair not unique")
    check(ptr(0x2f73050)==0x26ec238+shift,"Unexpected listener")
    linked = dict(factory=ptr(0x2657ac8+0x38),state_slot=ptr(0x2657a68+0x28),
                  target_slot=ptr(0x2657a68+0x30))
    record = dict(bytes=pin[0],sha256=pin[1],manager_pair_rva=hex(0x2f36d30+shift),
                  listener=hex(ptr(0x26ec238+8)),slots={k:hex(v) for k,v in linked.items()})
    return rows, list(map(desc,rows)), record, linked


def locate(left, right, sites):
    source, sig = left[:2]
    destination, other = right[:2]
    starts = [row[0] for row in source]
    wanted = defaultdict(list)
    for name,rva in sites.items():
        i = bisect_right(starts,rva)-1
        check(3<=i<len(source)-3,"Incomplete source neighborhood")
        wanted[tuple(sig[i-3:i+4])].append((i,name,rva))
    hits = defaultdict(list)
    centers = {k[3] for k in wanted}
    for j in range(3,len(destination)-3):
        if other[j] not in centers:
            continue
        for i,name,rva in wanted.get(tuple(other[j-3:j+4]),()):
            if rva>=source[i][1]:
                check(source[i+1][0]-source[i][1]==destination[j+1][0]-destination[j][1],"Changed gap")
            hits[name].append(destination[j][0]+rva-source[i][0])
    check(set(hits)==set(sites) and all(len(v)==1 for v in hits.values()),"Ambiguous function map")
    return {k:v[0] for k,v in hits.items()}


def verify(old, prior, latest, text):
    old_listener(old,text)
    verify_code(pinned(text,TEXT))
    a,b,c = structure(old,OLD,0),structure(prior,NEW,0),structure(latest,LATEST,0x3000)
    prior_sites = locate(a,b,SITES)
    current = locate(a,c,SITES)
    check(current==locate(b,c,prior_sites),"Different direct and two-step mappings")
    for obj,sites in ((a,SITES),(b,prior_sites),(c,current)):
        check(all(sites[k]==v for k,v in obj[3].items()),"Slot and metadata disagree")
    return dict(images={98348:a[2],98785:b[2],98858:c[2]},text_98348=dict(bytes=TEXT[0],sha256=TEXT[1]),
                sites_as_rvas={k:[hex(t[k]) for t in (SITES,prior_sites,current)] for k in SITES},
                direct_and_two_step_agree=True, generator_instructions_verified=[98348],
                historical_41810_generator_verified=False, current_instructions_verified=False,
                new_inputs=0,new_sync_records=0)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("old","prior","latest","text","output"):
        cli.add_argument(key,type=Path)
    args = vars(cli.parse_args())
    out = args.pop("output")
    receipt = verify(**args)
    with out.open("xb") as f:
        f.write((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
    print(len(SITES),"sites checked")
