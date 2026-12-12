"""Identify the Galaxy writers of eight fast checksum flags and inspect the map startup calls."""
from argparse import ArgumentParser
from contextlib import closing
from hashlib import md5, sha256
import json
from pathlib import Path
import re
from struct import pack, unpack_from
from zlib import crc32

from command_creator_98858 import structure, locate, OLD, LATEST
from first_sync_state_98858 import galaxy, NEW_INDEX
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from pool_unwind_98785 import load
from verify_script_sync_words import script_closure, raw_word
from verify_sync_history_cadence import native
from verify_sync_vector_source import TEXT_BASE, need
from verify_world_startup_flags import witnesses, SOURCE, MASK, native as option_setters
from well_resources_98785 import WELLS

# Bit, native ID, Galaxy name, registration, switch case, adapter, setter.
SETTERS = (
    (0,640,"GameTimeOfDayPause",0x22fb2e,0x1fff67d,0x209c6f0,0x989a00),
    (1,701,"GameSetSpeedLocked",0x2303ee,0x1fffd0f,0xacd4c0,0x989f30),
    (2,714,"GameSetAbsoluteTimeRemainingPaused",0x230579,0x1fffe3a,0xacd0f0,0x989e80),
    (9,716,"GamePauseAllCharges",0x2305b5,0x1fffe5a,0xaccbf0,0x979170),
    (10,717,"GamePauseAllCooldowns",0x2305d3,0x1fffe6d,0xaccc00,0x979660),
    (11,692,"GameSetMissionTimePaused",0x2302e0,0x1fffc88,0xacd110,0x98a260),
    (16,750,"GameSetPauseable",0x2309e8,0x20000de,0x9863e0,0x9863e0),
    (17,695,"GameSetReplayKeyframesEnabled",0x23033a,0x1fffcb4,0xacd490,0x98a2b0),
)


def verify_setters(text, read):
    def code(a,n):
        return text[a-TEXT_BASE:a-TEXT_BASE+n]
    def rel(a,op):
        b = bytes.fromhex(op)
        need(code(a,len(b))==b, f"Bad relative operand {a:x}")
        return a+len(b)+4+unpack_from("<i",code(a+len(b),4))[0]
    for bit,idx,name,reg,case,adapter,setter in SETTERS:
        need(rel(reg,"488d0d")==0x4120b50+24*idx and
             read(rel(reg-7,"488d15"),len(name)+1)==name.encode()+b"\0","Wrong Galaxy name")
        need(unpack_from("<I",code(0x200accc+4*idx,4))[0]==case and
             code(case,4)==bytes.fromhex("0fb64ffc") and rel(case+4,"e8")==adapter,"Wrong native switch")
        if bit==1:
            need(code(adapter,9)==bytes.fromhex("40534883ec200fb6d9") and rel(adapter+9,"e8")==setter,
                 "Speed adapter")
            need(code(0xd01fd1,2)==b"\xb1\x01" and rel(0xd01fd3,"e8")==setter,"Speed caller")
        elif adapter!=setter:
            need(rel(adapter,"e9")==setter,"Wrong setter")
        # Same split world pointer as the verified fast-vector reader.
        for off,op,dest in ((0,"8b05",0x34f01d0),(6,"3305",0x32c4880),(12,"8b15",0x32c2130),
                            (22,"8b05",0x34f01d4)):
            need(rel(setter+off,op)==dest,"Different world pointer")
        need(code(setter+18,4)==bytes.fromhex("89442410"),"Low pointer half")
        op = "05fcfa6a6d03d0895424144c8b442410418b50048bc2"
        if bit<3:
            op += f"83e0{255^(1<<bit):02x}83ca{1<<bit:02x}"
        else:
            op += f"0fbaf0{bit:02x}0fbaea{bit:02x}"
        op += "84c90f44d041895004c3"
        need(code(setter+28,len(op)//2)==bytes.fromhex(op),"Wrong set/clear flags")
    return {name:dict(bit=bit,id=idx,registration=hex(reg),case=hex(case),adapter=hex(adapter),
                      setter=hex(setter)) for bit,idx,name,reg,case,adapter,setter in SETTERS}


def scripts(index,libraries,map_file):
    keys = galaxy(index,NEW_INDEX)
    sources = {}
    for f in libraries.rglob("*.galaxy"):
        name = f.relative_to(libraries).as_posix().lower()
        body = f.read_bytes()
        need((md5(body).hexdigest(),len(body))==keys[name] and f.name.lower() not in sources,
             "Unexpected Galaxy source")
        sources[f.name.lower()] = body
    need(sha256(map_file.read_bytes()).hexdigest()==WELLS,"Wrong map")
    with closing(MPQArchive(map_file)) as archive:
        root = read_member(archive,"MapScript.galaxy")
    src = {"root":root,**script_closure(root,sources)}
    expected = {"root":{891:"libGame_gt_InitializeGameSystems_Init();",
                        1289:"TriggerExecute(libCore_gt_InitializeStormMod, true, true);",
                        1298:'gt_InitializeMap = TriggerCreate("gt_InitializeMap_Func");',
                        1299:"TriggerAddEventMapInit(gt_InitializeMap);"},
                "heroeslib.galaxy":{4915:"GameSetSpeedLocked(true);",
                                    4923:"TriggerExecute(libGame_gt_InitializeGameSystems, true, false);",
                                    4992:'libCore_gt_InitializeStormMod = TriggerCreate("libCore_gt_InitializeStormMod_Func");'},
                "gamelib.galaxy":{12747:"GameTimeOfDayPause(true);",
                                  12753:'libGame_gt_InitializeGameSystems = TriggerCreate("libGame_gt_InitializeGameSystems_Func");'}}
    for name,points in expected.items():
        lines = src[name].decode("utf-8-sig").splitlines()
        for i,s in points.items():
            need(lines[i-1].strip()==s,"Different initialization action")
    calls = {}
    for _,_,name,*_ in SETTERS:
        rx = re.compile(rb"\b"+name.encode()+rb"\s*\(")
        calls[name] = {k:[i for i,line in enumerate(v.splitlines(),1) if rx.search(line)]
                       for k,v in src.items() if rx.search(v)}
    return dict(map_sha256=WELLS,root_sha256=sha256(root).hexdigest(),included=len(src)-1,mentions=calls)


def deltas(table):
    results = {}
    for mask in (1,2,3):
        changes = set()
        for x in [0]+[1<<i for i in range(160) if i not in (96,97)]:
            pair = []
            for v in (x,x^(mask<<96)):
                data = v.to_bytes(20,"little")
                seed = 0xffffffff
                for word in unpack_from("<5I",data):
                    seed = raw_word(table,seed,word)
                slot = crc32(data)
                need(slot==seed^0xffffffff,"CRC disagrees with reference table")
                pair.append((slot,crc32(bytes([72])+pack(">I",slot)+bytes(284))))
            changes.add(tuple(hex(a^b) for a,b in zip(*pair)))
        need(len(changes)==1,"Nonconstant affine difference")
        slot,vector = changes.pop()
        results[hex(mask)] = dict(slot0_xor=slot,vector_crc_xor=vector,cases=159)
    return results


def verify(old,text,current,index,libraries,wells,source):
    pin = native(old,text)
    option_setters(old,text)
    _,_,read = load(old,OLD)
    names = verify_setters(text.read_bytes(),read)
    a = structure(old,OLD,0)
    b = structure(current,LATEST,0x3000)
    sites = {name:setter for bit,_,name,_,_,_,setter in SETTERS if bit!=16}
    matches = locate(a,b,sites)
    opts = witnesses(41810,{SOURCE:source})
    table = unpack_from("<1024I",read(0x2648210,4096))
    return dict(reference=a[2]["sha256"],reference_bytes=OLD[0],text_sha256=pin["static_text"],
                current=b[2]["sha256"],current_bytes=LATEST[0],setters=names,
                current_candidates={k:hex(v) for k,v in matches.items()},current_instructions_verified=False,
                scripts=scripts(index,libraries,wells),opening=opts,conditional_flags_mask=hex(MASK|3),
                conditional_flags_value=3,fast_differences=deltas(table),target_sync_verified=0)


if __name__=="__main__":
    cli = ArgumentParser()
    for n in ("old","text","current","index","libraries","wells","source","output"):
        cli.add_argument(n,type=Path)
    args = vars(cli.parse_args())
    out = args.pop("output")
    result = verify(**args)
    with out.open("xb") as f:
        f.write((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    print(result["fast_differences"])
