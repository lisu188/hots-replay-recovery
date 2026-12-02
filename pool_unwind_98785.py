"""Compare PE exception metadata for the old verified unit routines and the installed build."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import iter_unpack, unpack_from


OLD = (53573840, "efdf5a2f13dfe4f66a63f525f4d4ae3c953064232c60da74b4e6540aa534dca9")
NEW = (53571792, "e85cd9bd26746c0404956ccd187595dc5abfcb2c1a12c3c27ea06396ce360255")
TARGETS = {"create":0x996d90,"allocate":0x990af0,"retire":0x9926c0,"drain":0x997400,
           "tick_fragment":0x9859a3,"unit_phase":0x999690}


def load(path, meta):
    p = path.read_bytes()
    if (len(p), sha256(p).hexdigest()) != meta:
        raise ValueError("Unexpected client")
    nt, = unpack_from("<I",p,60)
    optional = nt+24
    table = optional + unpack_from("<H",p,nt+20)[0]
    sections = [unpack_from("<8sIIII", p, table+i*40) for i in range(unpack_from("<H",p,nt+6)[0])]
    def section(rva,n):
        offset, = [raw+rva-start for _,_,start,size,raw in sections if start <= rva <= start+size-n]
        return p[offset:offset+n]
    pdata,n = unpack_from("<II",p,optional+136)
    rows = list(iter_unpack("<III",section(pdata,n)))
    def descriptor(row):
        start,end,xdata = row
        prefix = section(xdata,4)
        codes = section(xdata,4+2*prefix[2])
        return end-start,codes
    return rows, descriptor, section


def compare(old,new):
    left, before, raw_before = load(old,OLD)
    right, after, raw_after = load(new,NEW)
    old_meta = list(map(before,left))
    new_meta = list(map(after,right))
    out = {}
    for role,original in TARGETS.items():
        idx, = [i for i,(start,_,_) in enumerate(left) if start==original]
        signature = old_meta[idx-2:idx+3]
        hits = [j for j in range(2,len(right)-2) if new_meta[j]==signature[2] and
                new_meta[j-2:j+3]==signature]
        if len(hits)!=1:
            out[role]=dict(old_rva=hex(original),matching_neighborhoods=len(hits),new_candidate_rva=None)
            continue
        dest,end,_ = right[hits[0]]
        size = end-dest
        out[role]=dict(old_rva=hex(original),new_candidate_rva=hex(dest),bytes=size,
                       unwind_descriptor_sha256=sha256(signature[2][1]).hexdigest(),
                       stored_body_equal=raw_before(original,size)==raw_after(dest,size))
    return dict(old_sha256=OLD[1],current_sha256=NEW[1],current_bytes=NEW[0],
                old_runtime_functions=len(left),current_runtime_functions=len(right),functions=out,
                current_instruction_identity_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("old",type=Path)
    cli.add_argument("new",type=Path)
    print(json.dumps(compare(**vars(cli.parse_args())),indent=2))
