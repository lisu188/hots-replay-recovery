"""Reconstruct the conditional Galaxy load sequence and CRC of primary slot 46."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from hashlib import md5
import json
import re
from pathlib import Path
from struct import pack, unpack
from xml.etree import ElementTree
from zlib import crc32

from command_creator_98858 import locate, structure
from dispatch_layout_98858 import LATEST, TEXT
from first_sync_state_98858 import NEW_INDEX, galaxy
from galaxy_callables_98858 import ROOT, fingerprint, inventory
from galaxy_parser_98858 import native as parser, parse
from lift_protocol_98785 import OLD_PE, Image, pinned
from literal_inputs_98785 import SOURCE, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from protocol_loader import load_protocol
from sound_live_globals_98858 import load_sources, script
from verify_dispatch_group_native import TEXT_RVA
from verify_script_sync_words import native as script_native, raw_word, script_closure, script_step

PRELUDE = b'include "TriggerLibs/natives"\r\n'
PREFIX = b'include "'
SUFFIX = b'"\r\n'
SITES = dict(triggers=0xac0b40,assemble=0x6ab210,prelude=0x6ab379,libs=0x6ab3b9,
             player=0x6ab730,player_lookup=0x9d5080,tail=0x6ab83f,compile=0x1ff24d0,
             cache=0x1ff2120,reset=0x1ff32a0,file=0x1ff3030,openfile=0x2cce70,
             readfile=0x2cd3c0,suffix=0x2a0350,getext=0x2d00c0,typename=0x33eac3,
             field=0x340254,append=0x285c20,setup=0x1ff24f0,game=0x33e8ab,
             destructor=0x3298c0,stride=0x3336d0,script_input=0x1ff2f03,word=0x1ff1e40,
             player_native=0x20c46a0,player_query=0x9d4e90,constants=0xafb05c,bind=0x232eb7,case=0x2001c40)
WINDOWS = (
    (0x6ab210,0x6abea6,"a460e0d4a65181e0335aacf94403146b9bc528e7b6292787fb4c32039f84cc9c"),
    (0x1ff24d0,0x1ff24ef,"ce1a56c2d6d065a50f19210e2957c6ab283f2da2b34f106c2d9908016153c28c"),
    (0x1ff3030,0x1ff3266,"07955438e3ec1e1ba9759b059b2d16cd6c17ab4fe956f738b9bf3aa46b3f4b0a"),
    (0x2012760,0x2012885,"727900c65aabebbb3b3326b7f17d3f35b0314e62b0856a72bdac5159c6877eb3"),
    (0x986b80,0x986f06,"9c288fc7bc955f280b1b61ca1c06d9ca6aaec9b466be1a14b649e4b5feadb490"),
    (0xac0ab0,0xac0b33,"2945d4b9e7be189e75184a6e59483d6d80ba50a352754962b2879479cdcc2691"),
    (0xac0b40,0xac0d58,"4e6884bc227544e44ca07294c4ced21355f0d146ef2081cb297bc7272531b54d"),
    (0x2ce300,0x2ce312,"3db6127a621f3446026e6d2760a3edf6cc19e2cdd67c94b011818a771ff1eb4d"),
    (0x1ff24f0,0x1ff266b,"c0a94dac2e872726ee61c91d03a1caf0e3ab17cda265fb56c48ef7fc1fe27b18"),
    (0x1ff32a0,0x1ff32e1,"d142e5c8a9ad8b92affce56b20df9225fb953df73fc49791ba6357b7deaf0bce"),
    (0x1938b0,0x193916,"301c4ad92ad7f475d4bb866d4d10e81080bfd4f065ea02b9582ead6672b151e6"),
    (0x1ff2120,0x1ff229a,"85ee53e560acc2d15a5139a4d86f8c9d7e804a68736994e64048400b0f2acc85"),
    (0x9790b0,0x9790e3,"bd709043c6c1c10b94b0e10449ef3c54f28b86ab88729f517f15e676acdfb927"),
    (0x9d5080,0x9d522a,"bb4e5963f76246305c401f026faf6d8197110fd068c5d1b5021ed43c569efdbc"),
    (0x2cd3c0,0x2cd8c1,"411bb447e87f6c632176ce59701c4d52e30003d919334ab22edc9133e9b4e012"),
    (0x285c20,0x285c5c,"d313c54d328dcf59fd6b680f06b9386e001354cf17ff8394d883e3bae800ad34"),
    (0x329850,0x3298b6,"d1aef76c25ffc3567c6153fe8d9ef4df72120102b757c01dc752173dd0f35333"),
    (0x3298c0,0x329991,"d28b88ecad0ca5299becdeeb36908e77a6880fa671a5b33a32fa8d479eee47a2"),
    (0x33e8ab,0x340293,"b036937b61abb99f2e505783d316487df2a728332de2ab3bc2340f653948b785"),
    (0x2a0350,0x2a0506,"7512648a370070c9221d92fcc2716e640f0a2fdfd42e1b17e6ed6219a3c8b66c"),
    (0x2a09c0,0x2a0a3d,"855e09bd8c7403378b0cab28aaabdaac00c71af497fd3eba3e7280ff82db4031"),
    (0x2cfe90,0x2cff2c,"b77f037a798bc5580b6a56a6e563c0fab8b910df3b112a0b8d40fbf1af60e057"),
    (0x2d00c0,0x2d0106,"374f99959ceb9575b983ec14e8e46fedb73d601f8ab8114b234558272b3f17d2"),
    (0x2829d0,0x282c28,"7cbbd6ec58f094fe55b059dc094e108e1bf1546e7fb75fa1eab8d46f2d2ac383"),
    (0x3336d0,0x333716,"b79cfedeeeeb9517d94a3420f77a7c89d8e6528f815008ea1dd7fd7b68e07f09"),
    (0x281010,0x281042,"b03a1f1a4a769746e4f440176bd16b7834833432557e8591b8f80c437cceb94e"),
    (0x280150,0x280196,"c088ed19f220ea1c6efeb017bf93404be7c340d6997ccd2496ca71a92af15bd6"),
    (0x1ff2d60,0x1ff3030,"06ee1c94b1aa95cff3c0d6066526e8d2c600af2d4922c6d9945bc20efb4b3a10"),
    (0x1ff51d0,0x1ff53a0,"2634b3e08a4cbaa47e1ab8d465b6654d30c2dc0b013b4d0fc93953d656e8f837"),
    (0x232eb7,0x232eca,"686aaecd715106ba806a79d878c6a1c8559e8e3e4c34c781b5220396ec9ff90d"),
    (0x2001c40,0x2001c54,"17514d73f1acd7b2565a5ba16d2d12951a7c2dede72ea8fd7ac76331c4befa04"),
    (0x20c46a0,0x20c46ce,"8c01f6d4c9026d7e0a837e62d053a25fb895915bdb5d6737348c8e3d20eb16cd"),
    (0x9d4e90,0x9d503a,"188b5eab0d71d32b48dc472ddff58049789ca472cebc565ad851b0daabd6c688"),
    (0xafb02c,0xafb099,"f91777dd3c06b1a2eb8b75e42f950eb91e68ed508ee74e23167ad9d055d8a770"),
    (0xaeea40,0xaeea98,"15828dc9e5e60939f5ca9752346692300bb1d71ad1f4e8fceb11e6a9ef03642d"),
)


def native(exe,reference,latest):
    old = Image(pinned(exe,OLD_PE))
    code = pinned(reference,TEXT)
    new = Image(pinned(latest,LATEST))

    def read(address,width):
        i = address-TEXT_RVA
        check(i>=0 and i+width<=len(code),"Outside reference")
        return code[i:i+width]

    def edge(address,opcode,target):
        prefix = bytes.fromhex(opcode)
        end = address+len(prefix)
        check(read(address,len(prefix))==prefix and
              end+4+int.from_bytes(read(end,4),"little",signed=True)==target,"Reference edge "+hex(address))

    for lo,hi,h in WINDOWS:
        check(digest(read(lo,hi-lo))==h,"Loader window "+hex(lo))
    for address,target in ((0x986dbd,0xac0b40),(0xac0b6e,0x6ab210),(0xac0abf,0x1ff32a0),
                           (0x6ab366,0x2cc120),(0x6ab398,0x281010),(0x6ab39d,0x9790b0),
                           (0x6ab5b0,0x2cc120),(0x6ab736,0x9d5080),(0x6ab83f,0x285c20),
                           (0x6ab8b7,0x1ff24d0),(0x1ff24d6,0x1ff24f0),(0x1ff2516,0x1ff2120),
                           (0x1ff2614,0x2012760),(0x201286d,0x1ff51d0),(0x1ff2628,0x2016610),
                           (0x1ff2dd9,0x2a09c0),(0x1ff2df9,0x2a0350),(0x2a0433,0x2cfe90),
                           (0x2a0453,0x2d00c0),(0x1ff2ef6,0x1ff3030),(0x1ff316a,0x2cce70),
                           (0x1ff317f,0x2ce300),(0x1ff3206,0x2cd3c0),(0x1ff2fc7,0x1ff51d0)):
        edge(address,"e8",target)
    for address,opcode,target in ((0x1938b4,"488d05",0x26ab058),(0x1938d6,"488d0d",0x35d39e0),
            (0x986db6,"488d0d",0x35d39e0),(0x6ab379,"488d05",0x2656fa8),
            (0x6ab3ce,"4c8d25",0x2656fc8),(0x6ab71f,"4c8d25",0x2656fd0),
            (0x6ab716,"488d1d",0x2656fdc),(0x1ff32a8,"891d",0x3b8c900),
            (0x1ff2eaf,"488b05",0x3b8c908),(0x33e8ab,"488d15",0x2b9f3f0),
            (0x33eac3,"4c8d05",0x3336d0),(0x33eaca,"488d05",0x2b9f650),
            (0x340258,"488d0d",0x2ba0428),(0x6ab4ff,"488d15",0x2f70020)):
        edge(address,opcode,target)
    check(unpack("<16I",read(0x9d522c,64))==tuple(0x9d50ea+20*i for i in range(16)),
          "Unexpected player slot table")
    players(read,old,new,edge)
    edge(0x3401b0,"488d05",0x2ba03f8)
    check(old.read(0x2ba03f8,3)==new.read(0x2ba35f8,3)==b"AI\0","Different AI name")
    for addr,value in ((0x2656fa8,PRELUDE),(0x2656fc8,b"Lib"),(0x2656fd0,PREFIX),
                       (0x2656fdc,SUFFIX),(0x26a5f28,b".galaxy"),(0x26ab058,ROOT.encode()),
                       (0x2b9f650,b"STriggerLib"),(0x2b9f6c8,b"CGame"),(0x2ba0428,b"TriggerLibs")):
        shift = 0x3200 if addr>=0x2b9f650 else 0x3000
        check(old.read(addr,len(value)+1)==new.read(addr+shift,len(value)+1)==value+b"\0",
              "Name or fragment differs")
    for image,delta in ((old,0),(new,0x3000)):
        check(unpack("<QI",image.read(0x2f70020+delta,12))==(image.base+0x26a5f28+delta,7),
              "Extension descriptor")
        d = 0x3200 if delta else 0
        check(unpack("<QI",image.read(0x2b9f3f0+d,12))==(image.base+0x2b9f6c8+d,5),
              "Game descriptor")
    table = script_native(exe,reference)
    check(unpack("<1024I",new.read(0x264b210,4096))==table,"Different CRC table")
    hits = locate(structure(exe,OLD_PE,0),structure(latest,LATEST,0x3000),SITES)
    return table,{name:hex(a) for name,a in sorted(hits.items())}


def players(read,old,new,edge):
    # The ID registration and the switch live at separate sites.
    edge(0x232eb7,"488d15",0x26a83b8)
    edge(0x232ebe,"488d0d",0x4120b50+0x406*24)
    edge(0x232ec5,"e8",0x200e0a0)
    check(int.from_bytes(read(0x200accc+4*0x406,4),"little")==0x2001c40,"Wrong native switch")
    edge(0x2001c43,"e8",0x20c46a0)
    edge(0x20c46b4,"e8",0x9d4e90)
    edge(0xafb05c,"488d0d",0x26c8958)
    edge(0xafb089,"488d0d",0x26c8988)
    for call in (0xafb067,0xafb094):
        edge(call,"e8",0xaeea40)
    for address,literal in ((0x26a83b8,b"PlayerType"),(0x26c8958,b"c_playerTypeUser"),
                            (0x26c8988,b"c_playerTypeComputer")):
        check(old.read(address,len(literal)+1)==new.read(address+0x3000,len(literal)+1)==literal+b"\0",
              "Different native name")
    check(read(0xafb057,5)==bytes.fromhex("ba10000000") and read(0xafb063,4)==bytes.fromhex("448d42f1")
          and read(0xafb084,5)==bytes.fromhex("ba14000000") and read(0xafb090,4)==bytes.fromhex("448d42ee"),
          "Player constants changed")
    check(read(0x20c46be,4)==bytes.fromhex("0fbe401d") and read(0x6ab747,4)==bytes.fromhex("80781d02"),
          "Player type byte changed")

    def normalize(start):
        code = bytearray(read(start,0x1aa))
        for index in (0x1e,0x24,0x2e,0x34,0x46,0x59,*range(0x70,0x1aa,20)):
            rel = int.from_bytes(code[index:index+4],"little",signed=True)
            code[index:index+4] = pack("<I",start+index+4+rel)
        check(unpack("<I",code[0x61:0x65])[0]==start+0x1ac,"Player dispatch pointer")
        table = unpack("<16I",read(start+0x1ac,64))
        check(tuple(a-start for a in table)==tuple(0x6a+20*i for i in range(16)),"Player destinations")
        code[0x61:0x65] = pack("<I",0x1ac)
        return code

    check(normalize(0x9d4e90)==normalize(0x9d5080),"Player lookups differ after relocation")


def control_rows(path,protocol,latest):
    with closing(MPQArchive(path)) as ar:
        if latest:
            header = protocol.decode_replay_header(ar.header["user_data_header"]["content"])
            version = header["m_version"]
            check((version["m_build"],version["m_baseBuild"],header["m_dataBuildNum"])==(98858,)*3,
                  "Non-current control")
        setup = protocol.decode_replay_initdata(read_member(ar,b"replay.initData"))
        slots = setup["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        stream = protocol.decode_replay_tracker_events(read_member(ar,b"replay.tracker.events"))
        records = []
        for event in stream:
            if event["_gameloop"]>0:
                break
            if event["_event"].endswith(".SPlayerSetupEvent"):
                records.append(event)
    check(Counter((s["m_control"],s["m_userId"] is not None) for s in slots)==
          {(2,True):10,(0 if latest else 1,False):6},"Different unused controls")
    return player_alignment(records,slots)


def player_alignment(records,slots):
    check(len(records)==10 and len(slots)==16 and {r["m_playerId"] for r in records}==set(range(1,11))
          and len({r["m_userId"] for r in records})==10 and len({r["m_slotId"] for r in records})==10,
          "Incomplete player coverage")
    for row in records:
        i = row["m_slotId"]
        check(type(i) is int and 0<=i<len(slots) and row["m_userId"] is not None
              and slots[i]["m_userId"]==row["m_userId"] and slots[i]["m_control"]==2
              and row["m_type"]==1,"Unexpected controller join")
    return len(records)


def quickmatch(earlier):
    from public_qm_fixtures import CASES
    from opening_birth_wire import target_protocol
    check(len(earlier)==2 and {digest(f.read_bytes()) for f in earlier}=={h for n,h,url in CASES[:2]},
          "Unexpected earlier queue controls")
    builds = {}
    for path in earlier:
        with closing(MPQArchive(path)) as ar:
            header = target_protocol().decode_replay_header(ar.header["user_data_header"]["content"])
            build = header["m_version"]["m_build"]
            check(build in (75589,95301),"Wrong older build")
            protocol = load_protocol(build)
            setup = protocol.decode_replay_initdata(read_member(ar,b"replay.initData"))
            check(setup["m_syncLobbyState"]["m_gameDescription"]["m_gameOptions"]["m_ammId"]==50001,
                  "Unexpected earlier queue")
        builds[build] = control_rows(path,protocol,False)
    check(len(builds)==2,"Repeated build")
    return builds


def control_check(ten,controls):
    from bounded_point_sequences_98858 import EXPECTED, EXTRA
    from opening_birth_wire import target_protocol
    from validate_point_sequences_98858 import CONTROLS
    observed = {digest(f.read_bytes()) for f in controls}
    check(len(controls)==len(observed)==17 and observed==set(EXPECTED)|EXTRA|CONTROLS,
          "Different setup controls")
    protocol = target_protocol()
    return dict(control_replays=len(observed),control_users=sum(control_rows(f,protocol,True) for f in controls),
                historical_users=control_rows(ten,load_protocol(41810),False),
                lobby_control=2,tracker_type=1,native_user=1,native_computer=2,
                unused_slots_per_recording=6,unused_source_control=1,unused_tournament_control=0,
                native_type_at_load_verified=False)


def catalog_paths(index):
    raw = index.read_bytes()
    check(digest(raw)==NEW_INDEX,"Different scoped index")
    data = {}
    for line in raw.decode("utf-8-sig").splitlines():
        name,key,size = line.split("\t")
        if name.startswith('mods/') and name.split("/")[1] in ("core.stormmod","heroesdata.stormmod","heromods") and name.endswith("/gamedata.xml"):
            check(name not in data,"Different catalog path count")
            data[name] = (key,int(size))
    check(len(data)==39 and sum(n for k,n in data.values())==43899,"Different GameData scope")
    return data


def catalog(index,xml,ten,root):
    check(ten.stat().st_size==635140 and digest(ten.read_bytes())==SOURCE,"Other player setup")
    with closing(MPQArchive(ten)) as ar:
        setup = load_protocol(41810).decode_replay_initdata(read_member(ar,b"replay.initData"))
    slots = setup["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    roster = [s["m_hero"].decode("ascii").lower() for s in slots if s["m_hero"]]
    codes = Counter(s["m_control"] for s in slots)
    check(len(slots)==16 and len(roster)==10 and codes=={2:10,1:6},"Different source roster")
    controls = []
    libraries = {}
    for path,expected in catalog_paths(index).items():
        body = (xml/path).read_bytes()
        check((md5(body).hexdigest(),len(body))==expected,"Different GameData member")
        document = ElementTree.fromstring(body)
        for ent in document.iter("AI"):
            controls.append((path,ent.attrib.get("Id"),ent.attrib.get("File")))
        for game in document.iter("CGame"):
            for lib in game.findall("TriggerLibs"):
                name = lib.attrib["Id"]
                check(name not in libraries and set(lib.attrib)=={"Id"} and game.get("id")=="Dflt",
                      "Different trigger catalog")
                libraries[name] = path
    check(controls==[("mods/core.stormmod/base.stormdata/gamedata/gamedata.xml","Comp","TriggerLibs/Computer")],
          "Different AI declaration")
    check(len(libraries)==37 and libraries["HHUP"]=="mods/heroesdata.stormmod/base.stormdata/gamedata/gamedata.xml"
          and libraries["HGEN"]=="mods/heroesdata.stormmod/base.stormdata/gamedata/heroes/genndata/gamedata.xml",
          "Different shared declarations")
    games = galaxy(index,NEW_INDEX)
    matches = {k:[p for p in games if p.endswith("/lib"+k.lower()+".galaxy")] for k in libraries}
    check([k for k,v in matches.items() if not v]==["HHUP"],"Different optional library coverage")
    check("genji" not in roster and matches["HGEN"]==["mods/heromods/genji.stormmod/base.stormdata/libhgen.galaxy"],
          "HGEN owner changed")
    extras = {}
    for name in ("libhgen.galaxy","libhgen_h.galaxy","computer.galaxy"):
        path, = [p for p in games if p.endswith("/"+name)]
        body = (root/path).read_bytes()
        check((md5(body).hexdigest(),len(body))==games[path],"Different optional library")
        extras[name] = body
    check(extras["computer.galaxy"]==b"\r\n","Different computer script")
    return extras,dict(control_counts=codes,scoped_xml=39,scoped_xml_bytes=43899,
                       distinct_ids=len(libraries),unmatched=["HHUP"],scoped_galaxy=len(games),
                       genji_in_ten=False,genji_member_from_genn_declaration=True,
                       mounted_libraries_verified=False,control_to_native_player_kind_verified=False)


def map_sources(wells):
    with closing(MPQArchive(wells)) as ar:
        paths = read_member(ar,b"(listfile)").splitlines()
        source_paths = [p for p in paths if p.lower().endswith(b".galaxy")]
        check(source_paths==[b"MapScript.galaxy"],"Unexpected map scripts")
        xml = [read_member(ar,p) for p in paths if p.lower().endswith(b".xml")]
        info = ElementTree.fromstring(read_member(ar,b"DocumentInfo"))
    dependencies = [v.text for v in info.findall("./Dependencies/Value")]
    check(len(dependencies)==1 and dependencies[0].endswith("file:Mods/HeroesData.StormMod"),
          "Different map dependencies")
    check(len(xml)==17 and sum(map(len,xml))==287568,"Unexpected map XML scope")
    for body in xml:
        check(not any(item.tag in ("CGame","TriggerLibs") for item in ElementTree.fromstring(body).iter()),
              "Map changes trigger libraries")
    return dict(listed_scripts=len(source_paths),listed_xml=len(xml),listed_xml_bytes=sum(map(len,xml)),
                trigger_library_declarations=0,dependencies=["HeroesData.StormMod"])


def wrapper(hgen,computers):
    check(type(hgen) is bool and type(computers) is int and 0<=computers<=16,"Invalid wrapper branch")
    def include(name):
        return PREFIX+name+SUFFIX
    return (PRELUDE+(include(b"LibHGEN.galaxy") if hgen else b"")+
            include(b"TriggerLibs/Computer")*computers+include(ROOT.encode("ascii")))


def reference_walk(top,files):
    """Second pass on the unmodified buffers, limited to whole directive lines."""
    included = set()
    result = []
    def visit(owner,body):
        for i,line in enumerate(body.splitlines(),1):
            m = re.fullmatch(rb'\s*include\s+"([^"]+)"\s*',line)
            if not m:
                continue
            path = m[1].decode("ascii").lower().removeprefix("triggerlibs/")
            key = path.removesuffix(".galaxy")+".galaxy"
            if key==ROOT.lower():
                key = ROOT
            check(key in files,"Unresolved directive")
            result.append((owner,i,key,key not in included))
            if key not in included:
                included.add(key)
                visit(key,files[key])
    visit("<wrapper>",top)
    return tuple(result)


def acceptance_order(scripts,expanded):
    keys = [name for _,_,name,fresh in expanded if fresh]
    check(len(set(keys))==len(keys) and set(keys)==set(scripts),"Missing or repeated loader source")
    seen = set()
    for _,_,name,fresh in expanded:
        check(name in scripts and fresh==(name not in seen),"Conflicting cache history")
        seen.add(name)
    return keys


def compose(table,order,raw,initial=0):
    check(type(initial) is int and 0<=initial<2**32,"Invalid loader seed")
    check(len(set(order))==len(order) and set(order)==set(raw),"Invalid acceptance order")
    value = initial
    updates = []
    for key in order:
        block = raw[key]
        check(0<len(block)<=0x4000000,"Unsupported empty or oversized scripted input")
        value = script_step(table,value,block)
        updates.append((key,len(block),crc32(block),value))
    standard = crc32(b"".join(pack("<I",entry[2]) for entry in updates),initial)
    check(value==standard,"Ordered checksum mismatch")
    slot = raw_word(table,0xffffffff,value)^0xffffffff
    check(slot==crc32(pack("<I",value)),"Unexpected slot reduction")
    return dict(script=f"{value:08x}",word=f"{slot:08x}",trace_sha256=fingerprint(updates))


def norm(body):
    check(b"\0" not in body and b"\r" not in body.replace(b"\r\n",b""),"Unexpected text")
    return body.decode("utf-8-sig").replace("\r","")


def variant(ordinary,extras,t,kinds,table,expected,hgen,computers):
    selected = (["libhgen.galaxy","libhgen_h.galaxy"] if hgen else [])+(["computer.galaxy"] if computers else [])
    files = {**ordinary,**{n:extras[n] for n in selected}}
    synthetic = wrapper(hgen,computers)
    libraries = {k:norm(v) for k,v in files.items() if k!=ROOT}
    entries,expanded,counts,sizes,_ = parse(norm(files[ROOT]),libraries,t,kinds,norm(synthetic))
    check(reference_walk(synthetic,files)==expanded,"Raw walk disagrees with parser")
    order = acceptance_order(files,expanded)
    check(order[:2]==["natives.galaxy","ai.galaxy"] and order.count(ROOT)==1,"Wrong prefix")
    check(tuple(e for e in entries if e[2] not in selected)==expected,"Original declaration order changed")
    check(counts[102]==4605+40*hgen and counts[99]==2043+7*hgen,"Declaration counts")
    check(sum(n=="computer.galaxy" for _,_,n,_ in expanded)==computers,"Missing player directives")
    check(sum(n=="computer.galaxy" for n in order)==int(computers>0),"Repeated AI acceptance")
    normalized = {k:norm(v).encode() for k,v in files.items()}
    return dict(hgen=hgen,computer_directives=computers,wrapper_bytes=len(synthetic),
                directives=len(expanded),fresh=len(order),map_position=order.index(ROOT),
                accepted_bytes=sum(map(len,files.values())),large_buffers=sum(len(s)>0x96000 for s in files.values()),
                order=order,source_traversal_sha256=fingerprint(expanded),declarations_sha256=fingerprint(entries),
                definitions=counts[102],prototypes=counts[99],tokens=sum(sizes.values())-1,
                verbatim=compose(table,order,files),lf_alternative=compose(table,order,normalized))


def audit(exe,reference,latest,root,index,wells,xml,ten,earlier,controls):
    table,hits = native(exe,reference,latest)
    t,kinds,_ = parser(exe,reference,latest)
    source,libs = load_sources(root,index,wells)
    extras,scope = catalog(index,xml,ten,root)
    scope["map"] = map_sources(wells)
    witnesses = control_check(ten,controls)
    witnesses["earlier_quick_match_users"] = quickmatch(earlier)
    witnesses["unused_quick_match_control"] = 1
    sources = {}
    named = galaxy(index,NEW_INDEX)
    for key in libs:
        parts, = [name for name in named if name.endswith("/triggerlibs/"+key)
                  and name.split("/")[1] in ("core.stormmod","heroesdata.stormmod")]
        sources[key] = (root/parts).read_bytes()
    ordinary = {ROOT:script(wells),**script_closure(script(wells),sources)}
    check(sum(map(len,ordinary.values()))==6012468 and norm(ordinary[ROOT])==source
          and all(norm(ordinary[k])==libs[k] for k in libs),"Different input closure")
    original = inventory(source,libs)
    expected = tuple((d.name,d.kind,d.source,d.line) for d in original.declarations)
    versions = [variant(ordinary,extras,t,kinds,table,expected,h,c) for h in (False,True) for c in (0,1)]
    bare = compose(table,list(ordinary),ordinary)
    check(len({row["verbatim"]["word"] for row in versions}|{bare["word"]})==5,
          "Unexpected checksum collision")
    return dict(reference=98348,target=98858,reference_window_bytes=sum(b-a for a,b,h in WINDOWS),
                players=witnesses,
                candidate_sites=hits,ten_source=SOURCE,catalog=scope,ordinary_declarations_sha256=fingerprint(expected),
                first_two=compose(table,["natives.galaxy","ai.galaxy"],
                                  {k:ordinary[k] for k in ("natives.galaxy","ai.galaxy")}),
                unwrapped_map_first=bare,branches=versions,target_instruction_proof=False,
                accepted_byte_identity_verified=False,branch_selected=False,verified_ten_slot46=None,
                original_markers=308,verified_target_markers=0,complete_inputs_added=0,playback_verified=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("exe","reference","latest","root","index","wells","xml","ten"):
        cli.add_argument(key,type=Path)
    cli.add_argument("earlier",nargs=2,type=Path)
    cli.add_argument("controls",nargs=17,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),indent=2,sort_keys=True))
