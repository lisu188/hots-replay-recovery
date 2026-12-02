"""Test recorded mod words on matched content chains and check the serialized history hypothesis."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
from struct import unpack_from
from zlib import crc32

from literal_inputs_98785 import DRAGON, ROOT_KEY, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_resource_checksums import mod_checksum
from opening_birth_wire import target_protocol
from project_resource_setup_98785 import CONTROLS
from setup_resource_crc import template

EXTRA = {
    "b00e19355789b907882858a13b8fcf980f859088e5a07ed6f84c9ce0051def18":1191738,
    "23a579ac18ca28ef7db51ea7eaa54da0aec0259391bed59de99d90134025b5cb":1574655,
    "4b7533cf38861a0990586a1dfcbf03d87a5473cd4d05d7eb956021e0000e4f7d":666294,
    "43fcbbf825cfa696a3247895f0076dd86dfd0d0c5d0bdccea9966b043a0a4093":1235078,
    "52ce5ee255383b6d7c36919d2bc0cded5a6b0a785b8149aa4bcee7c3b03ee734":1081143,
    "9c4428f2fee3e1195a40001a52c77efde024220353e977b14c9064d5cff5c1aa":1351155,
}
EARLY_DRAGON = "5a7b05f4a75bc229dbbd74e6cc09e3b411129fc731874cfaa9217432fb85e7dc"
BLAST = "7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79"
OLD_KEYS = "ca4c2bcae3cb545be438a919be07da1e66b7428603fd38a60b6ca64cccc5c1e0"


def scan(raw, word):
    tried = hits = 0
    before_crc = word.to_bytes(4,"big")
    offset = raw.find(b"\x48")
    while 0 <= offset <= len(raw)-289:
        tried += 1
        # Native 98348 type 815 contains a count, that many big-endian words,
        # and a separate last zero DWORD in its checksum calculation.
        if crc32(bytes(4),crc32(raw[offset:offset+289])) == word:
            hits += 1
        offset=raw.find(b"\x48",offset+1)
    return tried,hits,raw.count(before_crc)


def sample(path, key, build, probe=None):
    profile, named, _, checks=template(path,key,build)
    check(checks["canonical_bytes_equal_recorded"],"Setup differs from both serializers")
    d=named["m_syncLobbyState"]["m_gameDescription"]
    handles=tuple(d["m_cacheHandles"])
    mod=d["m_modFileSyncChecksum"]
    with closing(MPQArchive(path)) as arc:
        header=profile.decode_replay_header(arc.header["user_data_header"]["content"])
        root=header["m_ngdpRootKey"]["m_data"].hex()
        details=profile.decode_replay_details(read_member(arc,"replay.details"))
        if probe is not None:
            check(root==ROOT_KEY and all(h[:8]==b"s2ma\x00\x00EU" and len(h)==40 for h in handles),
                  "Current control region or content root differs")
            names=read_member(arc,"(listfile)").decode("ascii").splitlines()
            check(len(names)==len(set(names))==12 and "replay.sync.history" in names,"Unexpected directory")
            for name in names:
                raw=arc.read_file(name)
                check(isinstance(raw,bytes),"Missing member")
                tries, hits, copies=scan(raw,mod)
                p=probe[name]
                p["bytes"]+=len(raw); p["candidate_vectors"]+=tries; p["mod_crc_hits"]+=hits
                p["recordings_with_big_endian_mod_literal"]+=bool(copies)
    # Hero names and RNG are compared for distinctness only and never emitted.
    heroes=tuple(sorted(p["m_hero"] for p in details["m_playerList"]))
    return dict(key=key,build=build,root=root,title=details["m_title"].decode(),refs=handles,
                map=d["m_mapFileSyncChecksum"],mod=mod,seed=d["m_randomValue"],heroes=heroes)


def resource_key(row):
    return row["build"],row["root"],row["refs"],row["map"]


def run(legacy_manifest,legacy_keys,early_dragon,blast,details,controls):
    sizes=CONTROLS|EXTRA
    inputs={digest(p.read_bytes()):p for p in controls}
    check(len(controls)==len(inputs)==14 and inputs.keys()==sizes.keys(),"Wrong current controls")
    probe=defaultdict(Counter)
    rows=[]
    for key,path in sorted(inputs.items()):
        check(path.stat().st_size==sizes[key],"Current replay length differs")
        rows.append(sample(path,key,98785,probe))
    expected=0xaabbccdd
    words=[expected]+[0]*71
    wire=bytes([72])+expected.to_bytes(4,"big")+bytes(284)
    check(scan(b"test"+wire,mod_checksum(words))[:2]==(1,1),"Positive type-815 scan failed")
    grouped=defaultdict(list)
    for row in rows:
        grouped[resource_key(row)].append(row)
    groups=[]
    for (_,root,refs,mapword),rs in grouped.items():
        mods={r["mod"] for r in rs}
        check(len(mods)==1,"Exact current stock resources have divergent mod words")
        groups.append(dict(map=rs[0]["title"],root=root,map_word=mapword,mod_word=mods.pop(),
                           ordered_handles=[r.hex() for r in refs],
                           replay_sha256=sorted(r["key"] for r in rs),
                           distinct_random_values=len({r["seed"] for r in rs}),
                           distinct_unordered_hero_rosters=len({r["heroes"] for r in rs})))
    trained={resource_key(r):r["mod"] for r in rows if r["key"] in CONTROLS}
    holdout=[r for r in rows if r["key"] in EXTRA]
    comparable=[r for r in holdout if resource_key(r) in trained]
    check(len(comparable)==4 and all(trained[resource_key(r)]==r["mod"] for r in comparable),
          "Held-out stock comparison failed")
    published=json.loads(pinned(legacy_keys,5965,OLD_KEYS))
    older=json.loads(legacy_manifest.read_bytes())
    check(set(older)=={r["replay_sha256"] for r in published["references"]} and len(older)==24,
          "Wrong older controls")
    before=[sample(Path(path),key,98348) for key,path in older.items()]
    def content_key(row):
        return tuple(h[8:] for h in row["refs"]),row["map"]
    matched=[]
    for rs in grouped.values():
        row=rs[0]
        old=[r for r in before if content_key(r)==content_key(row)]
        if old:
            oldmods={r["mod"] for r in old}
            check(len(oldmods)==1,"Different previous mod words in same group")
            oldmod=oldmods.pop()
            matched.append(dict(map=row["title"],previous_word=oldmod,current_word=row["mod"],
                                delta_xor=oldmod^row["mod"],old_count=len(old),current_count=len(rs),
                                old_regions=sorted({h[6:8].decode() for r in old for h in r["refs"]}),
                                whole_handle_matches=sum(r["refs"]==row["refs"] for r in old)))
    check(len(matched)==len({r["delta_xor"] for r in matched})==6,"Different patch-delta controls")
    pinned(early_dragon,124915,EARLY_DRAGON)
    eu=sample(early_dragon,EARLY_DRAGON,98285)
    dragon=next(r for r in rows if r["key"]==DRAGON)
    check(eu["refs"]==dragon["refs"] and eu["map"]==dragon["map"] and eu["mod"]!=dragon["mod"],
          "No independent full-handle cross-build counterexample")
    pinned(blast,2226033,BLAST)
    raw=pinned(details,1165,"4557dfa4ca9d3c84daf3e52246f1ad1f21df44866313626d77653897dfdc2292")
    custom=tuple(target_protocol().decode_replay_details(raw)["m_cacheHandles"])
    check(len(custom)==5 and custom[:-1]==dragon["refs"][:4] and custom[-1]==b"s2ma\x00\x00EU"+bytes.fromhex(BLAST)
          and all(len(r["refs"][:-1])>4 and r["refs"][:4]==custom[:4] for r in rows),
          "Different custom dependency boundary")
    with closing(MPQArchive(blast)) as arc:
        custom_word=unpack_from("<I",read_member(arc,"DocumentHeader"),28)[0]
    check(probe["replay.sync.history"]["bytes"]==0 and all(p["mod_crc_hits"]==0 for p in probe.values()),
          "Possible serialized history entry requires review")
    return dict(target_build=98785,current_recordings=len(rows),groups=sorted(groups,key=lambda g:g["map"]),
                held_out=dict(prior_controls=len(CONTROLS),new_controls=len(holdout),
                              repeated_resource_stacks=len(comparable),exact_predictions=len(comparable)),
                cross_build_matched_content=sorted(matched,key=lambda r:r["map"]),
                identical_six_full_eu_handles=dict(early_dragon_replay=EARLY_DRAGON,
                    early_root=eu["root"],early_build=98285,early_mod_word=eu["mod"],
                    current_recordings=len(grouped[resource_key(dragon)]),current_mod_word=dragon["mod"],
                    common_map_word=eu["map"]),
                counted_72_word_scan=dict(recorded_members={k:dict(p) for k,p in sorted(probe.items())},
                    positive_fixture=True,assumed_serialization_build=98348),
                custom=dict(package=BLAST,map_checksum=custom_word,ordered_handles=[h.hex() for h in custom],
                            physical_current_controls_with_same_premap_stack=0,resolved_mod_word=None))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("legacy_manifest","legacy_keys","early_dragon","blast","details"):
        cli.add_argument(name,type=Path)
    cli.add_argument("controls",type=Path,nargs=14)
    print(json.dumps(run(**vars(cli.parse_args())),indent=2))
