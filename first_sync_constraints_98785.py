"""Verify three held-out Dragon Shire first markers and rank the missing setup-cache input."""

import argparse
from itertools import combinations
import json
from pathlib import Path

from first_sync_dispatch_98785 import CURRENT, check, fingerprint, native
from migrate_replay import SemanticDecoder, SemanticEncoder
from native_setup import decode_setup, encode_setup_values
from opening_birth_wire import target_protocol
from project_resource_setup_98785 import render
from setup_resource_crc import setup_crc, template

TRAINING_DRAGON="5cb124138d8570dc016bb7d40bd8b9b7735b3e9e1e1526b1c37969fba3491436"
HOLDOUT={"43fcbbf825cfa696a3247895f0076dd86dfd0d0c5d0bdccea9966b043a0a4093":1235078,
         "52ce5ee255383b6d7c36919d2bc0cded5a6b0a785b8149aa4bcee7c3b03ee734":1081143,
         "9c4428f2fee3e1195a40001a52c77efde024220353e977b14c9064d5cff5c1aa":1351155}
PARTS="dfd2cfd33f52cb4c74ec9df6aa6cddc40acae7f1cffda29383d7870f8c7a4154"


def rank(columns):
    basis={}
    for col in columns:
        while col:
            leading=col.bit_length()-1
            if leading not in basis:
                basis[leading]=col
                break
            col^=basis[leading]
    return len(basis)


def setup_rank(path):
    body=path.read_bytes()
    check(fingerprint(body)==PARTS,"Unexpected custom setup-parts template")
    parts=json.loads(body)
    protocol=target_protocol()
    def cache(word):
        raw=render(parts,word)
        p=SemanticDecoder(raw,protocol.typeinfos).instance(protocol.replay_initdata_typeid)
        enc=SemanticEncoder(protocol.typeinfos)
        enc.instance(protocol.replay_initdata_typeid,p)
        check(p["m_syncLobbyState"]["m_gameDescription"]["m_modFileSyncChecksum"]==word and
              enc.getvalue()==raw==encode_setup_values(decode_setup(raw).value),"Conditional layout or setup field differs")
        return setup_crc(raw)
    base=cache(0)
    columns=[cache(1<<n)^base for n in range(32)]
    for pattern in (0x12345678,0xdeadbeef,0xffffffff):
        expected=base
        for i,col in enumerate(columns):
            if pattern & (1<<i):expected^=col
        check(cache(pattern)==expected,"Independent compound input is inconsistent with affine CRC")
    return dict(known_setup_parts_sha256=PARTS,setup_bytes=len(render(parts,0)),conditional_zero_parameter_cache_crc=base,
                rank_cache32=rank(columns),rank_fold16=rank([(c>>16)^(c&65535) for c in columns]),
                two_serializer_roundtrips=36)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("parts",type=Path)
    p.add_argument("original_dragon",type=Path)
    p.add_argument("heldout",nargs=3,type=Path)
    args=p.parse_args()
    check(fingerprint(args.original_dragon.read_bytes())==TRAINING_DRAGON,"Unexpected original Dragon control")
    stock=None
    controls=[]
    for f in [args.original_dragon,*args.heldout]:
        h=fingerprint(f.read_bytes())
        if f!=args.original_dragon:
            check(h in HOLDOUT and f.stat().st_size==HOLDOUT[h],"Unexpected held-out recording")
        r=native(f)
        _,named,_,audit=template(f,h,CURRENT)
        check(audit["canonical_bytes_equal_recorded"],"Noncanonical physical setup")
        d=named["m_syncLobbyState"]["m_gameDescription"]
        refs=tuple(d["m_cacheHandles"])
        physical=refs,d["m_mapFileSyncChecksum"],d["m_modFileSyncChecksum"]
        if stock is None:stock=physical
        check(physical==stock,"Stock resource order or checksums differ")
        r["canonical_setup_cache_crc"]=int(audit["canonical_setup_crc"],16)
        controls.append(r)
    check({r["sha256"] for r in controls[1:]}==HOLDOUT.keys(),"Duplicate holdout")
    active=[r for r in controls[1:] if r["tested_shortcuts"]]
    labels=list(active[0]["tested_shortcuts"])
    results={}
    for rule in labels:
        residuals=[r["tested_shortcuts"][rule]["residual"] for r in active]
        results[rule]={"matches":sum(s==0 for s in residuals),"tested":len(active),
                       "constant_correction_matching_pairs":sum(a==b for a,b in combinations(residuals,2)),
                       "constant_correction_pairs":len(list(combinations(residuals,2)))}
    print(json.dumps(dict(heldout=controls[1:],earlier_dragon_observers=controls[0]["observers"],results=results,
                          common_stock_resource_handles=len(stock[0]),same_map_word=stock[1],same_mod_word=stock[2],
                          distinct_canonical_setup_crcs=len({r["canonical_setup_cache_crc"] for r in controls}),
                          custom_setup=setup_rank(args.parts)),indent=2))


if __name__=="__main__":
    main()
