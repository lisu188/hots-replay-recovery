"""Verify the world-checksum input prefix and the full builder's map-dependent panel word."""
from argparse import ArgumentParser
from contextlib import closing
from hashlib import md5, sha256
import json
from pathlib import Path
import re
from struct import pack, unpack_from
from xml.etree import ElementTree
from zlib import crc32

from dispatch_layout_98785 import fingerprints
from dispatch_layout_98858 import LATEST, OLD_PE
from first_sync_state_98858 import NEW_INDEX, galaxy, options
from lift_protocol_98785 import Image, pinned
from literal_inputs_98785 import SOURCE, check
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from portable_sync_98348 import decode_sync, encode_sync
from protocol_loader import load_protocol
from verify_script_sync_words import HELPER, PANEL, native as panel_reference, script_closure
from verify_sync_history_cadence import native as history_reference
from verify_world_visibility import native as visibility_reference
from well_resources_98785 import WELLS


WINDOWS = (
    (0x9707cd,0x9707e9,"0a28f1fd4fef2c84ee81f24c"),  # seed, slot-2 producer, complement, store
    (0x975540,0x9756f4,"3cf3ceb2a649dac96f4881ae"),  # five DWORDs before the next helper
    (0x983c8f,0x983cae,"4640ffebadb1f3683191054a"),  # call context+C8, read and save DWORD
    (0x97b0ed,0x97b10b,"bc9490c1296fcccaa962d20d"),  # zero clock and scalar
    (0x132ddd2,0x132ddd9,"aa6e3e0d5a3decb05ba58be4"), # increment context+A13BC
    (0x1327bf0,0x1327bf8,"d3a4bac58065a92e3b7ab08c"), # frame getter
    (0x987615,0x98761f,"576080f130ead2d518da5f64"),  # store all-ones sentinel
    (0x975d16,0x975d1c,"552cbd199feaf0f38f7b9d6d"),  # independent frame-field writer
)


def static(prior, latest, text):
    history = history_reference(prior,text)
    panel_reference(prior,text)
    visibility_reference(prior,text)
    before,after = pinned(prior,OLD_PE),pinned(latest,LATEST)
    old,new = Image(before),Image(after)
    locate = fingerprints(prior,latest,OLD_PE,LATEST)
    code = text.read_bytes()
    def at(a,n):
        return code[a-0xba000:a-0xba000+n]
    for start,end,pin in WINDOWS:
        check(sha256(at(start,end-start)).hexdigest().startswith(pin),"Instruction evidence")
    for a,prefix,dst in ((0x9707d3,"e8",0x975540),(0x975559,"8b05",0x2f3d130),
                         (0x983ca8,"890d",0x2f3d130),(0x97b0f9,"8935",0x2f3d130),
                         (0x975d16,"8905",0x2f3d130),(0x9756ef,"e8",0x976640)):
        opcode=bytes.fromhex(prefix)
        check(at(a,len(opcode))==opcode and a+len(opcode)+4+unpack_from("<i",at(a+len(opcode),4))[0]==dst,
              "Cross-reference")
    for a,body in ((0x9707e6,"894710"),(0x9755ce,"448b4b04"),(0x975615,"448b4b08"),
                   (0x97565c,"448b4b0c"),(0x9756a3,"448b4b10"),(0x1327bf0,"488d81bc130a00c3"),
                   (0x985f8c,"894810"),(0x977929,"4889790c")):
        check(at(a,len(bytes.fromhex(body)))==bytes.fromhex(body),"World field location")
    getter = locate(0x1327bf0)[0]
    for image,table,function in ((old,0x27bc518,0x1327bf0),(new,0x27bf518,getter)):
        check(int.from_bytes(image.read(table+0xc8,8),"little")==0x140000000+function,"Context frame getter table")
    anchors = {}
    for field,address,radius,value in (("saved_frame",0x2f3d130,96,0xffffffff),
                                       ("panel_enabled",0x2f7292c,40,1)):
        pattern = old.read(address-radius,2*radius+4)
        check(before.count(pattern)==after.count(pattern)==1,"Ambiguous data anchor")
        kind,rva = new.rva_of(after.index(pattern)+radius,4)
        check(kind==".data" and new.read(rva,4)==pack("<I",value),"File-backed initializer")
        anchors[field] = dict(prior_rva=hex(address),current_rva=hex(rva),bytes=len(pattern),
                              neighborhood_sha256=sha256(pattern).hexdigest(),value=hex(value))
    return dict(prior_pe=history["pe"],current_pe=LATEST[1],static_text=history["static_text"],
                original_data=anchors,slot2_function=locate(0x975540)[1],frame_getter=locate(0x1327bf0)[1],
                panel_helper=locate(0xb17060)[1])


def scripts(wells,index,members):
    catalog=galaxy(index,NEW_INDEX)
    data={}
    for name,(ckey,size) in catalog.items():
        body=(members/name).read_bytes()
        check(len(body)==size and md5(body).hexdigest()==ckey,"Galaxy content key or size")
        data[name]=body
    check(len(data)==215 and sha256(wells.read_bytes()).hexdigest()==WELLS,"Wrong map or script corpus")
    with closing(MPQArchive(wells)) as archive:
        root=read_member(archive,"MapScript.galaxy")
        info=ElementTree.fromstring(read_member(archive,"DocumentInfo"))
        member_names=read_member(archive,"(listfile)").lower().splitlines()
    check([n for n in member_names if n.endswith(b".galaxy")]==[b"mapscript.galaxy"],"Additional map script")
    deps=[e.text for e in info.findall(".//Dependencies/Value")]
    check(deps==["bnet:Heroes of the Storm (Data Mod)/0.0/999,file:Mods/HeroesData.StormMod"],"Dependency differs")
    libs={n.rsplit("/",1)[1]:b for n,b in data.items() if "/triggerlibs/" in n}
    check(len(libs)==sum("/triggerlibs/" in n for n in data),"Ambiguous script basename")
    closure=script_closure(root,libs)
    pattern=re.compile(rb"\b(?:"+PANEL.encode()+b"|"+HELPER.encode()+rb"2?)\s*\(")
    named=[n for n,b in data.items() if pattern.search(b)]
    check(not pattern.search(root) and not re.search(rb"\bVisEnable\s*\(",root),"Map root has direct case")
    calls={n:len(pattern.findall(b)) for n,b in closure.items() if pattern.search(b)}
    check(calls=={"mapmechanicslib.galaxy":1,"startingexperiencelib.galaxy":5,"startingexperiencelib_h.galaxy":2}
          and all("/triggerlibs/" in n or "/singleplayermaps/startingexperience/" in n or
                  n.startswith("mods/heroesbrawlmods/") for n in named),"Panel callers")
    check(re.search(rb"libStEx_gf_CinematicModeTutorial\(false,",closure["mapmechanicslib.galaxy"]),"Tutorial mode")
    st=closure["startingexperiencelib.galaxy"].decode("utf-8-sig")
    start=st.index("if ((lp_onOff == true)) {",st.index("libNtve_gf_CinematicMode(lp_onOff,"))
    disable=st.index(PANEL+"(false);",start)
    other=st.index("    else {",disable)
    check(start<disable<other<st.index(PANEL+"(true);",other),"Panel control flow")
    vis_calls={n:re.findall(rb"\bVisEnable\s*\(([^)]*)\)",b) for n,b in closure.items()}
    actual={n:args for n,args in vis_calls.items() if args}
    expected=[f"c_visType{kind}, {v}".encode() for v in ("false","true") for kind in ("Mask","Fog")]
    check(actual=={"nativelib.galaxy":expected},"Additional direct visibility writer in map script closure")
    return dict(map_sha256=WELLS,map_script_sha256=sha256(root).hexdigest(),map_script_bytes=len(root),
                direct_map_dependencies=deps,current_casc_scripts=len(data),current_casc_bytes=sum(map(len,data.values())),
                included_scripts=len(closure),included_script_bytes=sum(map(len,closure.values())),
                panel_reference_paths=len(named),included_panel_reference_counts=calls,
                map_script_crc32=hex(crc32(root)),one_script_digest_le32_if_loaded_verbatim=pack("<I",crc32(root)).hex())


def verify(prior,latest,text,wells,index,members,ten):
    native=static(prior,latest,text)
    map_data=scripts(wells,index,members)
    check(ten.stat().st_size==635140 and sha256(ten.read_bytes()).hexdigest()==SOURCE,"TEN input")
    p=load_protocol(41810)
    with closing(MPQArchive(ten)) as archive:
        raw=read_member(archive,"replay.sync.events")
        rows=decode_sync(raw)
        opts=options(p,read_member(archive,"replay.game.events"))
        desc=p.decode_replay_initdata(read_member(archive,"replay.initData"))["m_syncLobbyState"]["m_gameDescription"]
    check(encode_sync(rows)==raw and all(r.event_id==2 and r.words is None for r in rows) and
          len(rows)==308 and rows[0].gameloop==64 and len(opts)==10 and not any(v for _,_,v in opts) and
          desc["m_gameOptions"]["m_fog"]==0,"Original cadence or option differs")
    return dict(native=native,map=map_data,source=dict(sha256=SOURCE,markers=len(rows),first_loop=64,explicit_vectors=0),
                conditional=dict(slot2_input_first_five_le32=["saved_frame","world+4 flags","world+8","world+0xc spatial",
                                                               "world+0x10 native visibility type 0"],
                                 fresh_ordinary_full_sample_at_frame64_byte_ranges={"0..3":"40000000","16..19":"00000000"},
                                 full_panel_slot68_be32=pack(">I",crc32(pack("<I",1))).hex(),
                                 fast_panel_slot68_be32="00000000",selected_record_known=False))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("prior","latest","text","wells","index","members","ten"):
        cli.add_argument(name,type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())),indent=2,sort_keys=True))
