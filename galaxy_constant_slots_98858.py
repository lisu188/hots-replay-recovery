"""Account for native Galaxy string objects separately from script trigger identifiers."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import re
from struct import unpack_from

from command_creator_98858 import locate, structure
from dispatch_layout_98858 import LATEST, TEXT
from lift_protocol_98785 import OLD_PE, Image, pinned
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest
from first_sync_game import game
from sound_live_globals_98858 import (CLASSES, LIBS, assignments, definition, load_sources,
                                     stable_timers, typed_native)
from sound_object_registry import ObjectRegistry
from sound_startup_98858 import original_native
from verify_dispatch_group_native import TEXT_RVA
from verify_sound_registry import verify as registry

SITES=dict(constants=0xaeeaa0,set_callback=0x830f80,invoke=0x1ff25cc,register=0xaee9e0,
           store=0x200f460,create=0x1ff6b50,box=0x1ff73c0,allocate=0x1ff7240,trigger=0x20dc850,
           pool=0xabfcd0,string=0x1ff6be0)
NAMES=(0x26b5208,203155,"084f21ea51ade4557c5e45d7ca46d105c15ef894954717c1e4a657252c60552e")
# Half-open RVA ranges checked instruction by instruction against the static IDA output.
WINDOWS = (
    (0x229e50,0x229ece,"ee95d5ae97475d330a9bf03b3b902db2b5b9ac37a77a292636ccc96d85c98356"),
    (0x830f80,0x830fac,"6711386382c85d0f0db8f5483ed772cff2d6346b60e98a18e5a277fe6db380ff"),
    (0x1ff3300,0x1ff3308,"be73b9af1103df58897ae864cd83074ff12afcdf74c55d06836bcbb125b07b22"),
    (0x1ff25cc,0x1ff262d,"ec3839befa826ece4021a6c69783ecab9b85b6329ad26ea146466f639b528bd3"),
    (0xaee9e0,0xaeea38,"ebe25b58bf2007bc46f93c485606cee9cd895ba0ee636b3637488e13d64dd6bd"),
    (0xaeea40,0xaeea98,"15828dc9e5e60939f5ca9752346692300bb1d71ad1f4e8fceb11e6a9ef03642d"),
    (0xaeeaa0,0xb0d7d0,"383f8ba0d24b8540fcdc4955faeebaa3ff1ab6cad77c411d49b3b0d76eef46a5"),
    (0x200f460,0x200f4f3,"e6fe1ac9f115c4b41b5618900ef10619538a0c3f16e42ede6f7273e8bb6e6b41"),
    (0x1ff6b50,0x1ff6bd8,"1c31fe2eb7e47449d5655e6bb5e6f37ae9c5cad35ddea83c9e742c57a52191b8"),
    (0x1ff73c0,0x1ff7424,"8ce83e9c5be6dca3f66645583a2cf0a1f3720b33565c3cc27ae8eb4bea483c8f"),
    (0x1ff7240,0x1ff7314,"57c28f2e97ae3f04c423227036d7cc5867de12745d23ce6cfe15bb34e639ead8"),
    (0xae8110,0xae8116,"22954e48ba4d89914bc8c4663a473a80db700de51e9090145042da6fcbabdf10"),
    (0x23651a,0x236528,"09a321025050c005d0ddae535ef3601817bda5c98db4f1c7f65629f2b809b2c5"),
    (0x20048d2,0x20048e6,"2eb964c22f61a913be3f4c83cb31255b479e0acc5f17f7ea5b2df57929cd439b"),
    (0x20dc850,0x20dc8ef,"c475d9f37bb697b084ecf30e400555fd608160e69f74015c4018466ff60dc7d5"),
    (0xac11a0,0xac11e0,"893410c38f8c9c5e6d0c3a1720db9f99becc92e524ec5ca6d7f75971a9c61a96"),
    (0xabfcd0,0xabfe7b,"b1f96c72e6eab16e4674f7f959099d17445f57402b024aa44f59b7f4084adcea"),
    (0x1ff6be0,0x1ff6ca3,"9337607ab423accbd29079163cd39781febca5871991c3549064378c1bcd62e1"),
)


def direct_triggers(candidate,files):
    """Expand only the direct InitTriggers calls in the actual adapted map."""
    prefixes={"nativelib":"Ntve",**LIBS}
    libs={p:files[k+".galaxy"] for k,p in prefixes.items()}
    keys=("Ntve","Core","Game","MapM","AIAI","UIUI","StEx","Sond","GDHL","Sprt")
    special={"Game":"gf_HistoricalGame","MapM":"gf_HistoricalCamp"}
    def init(k):
        return special[k]+"InitLib" if k in special else "lib"+k+"_InitLib"
    def trigger(k):
        return special[k]+"InitTriggers" if k in special else "lib"+k+"_InitTriggers"
    def statements(src,name):
        body=definition(src,"void",name)
        return [s.strip() for s in body.splitlines()[1:-1] if s.strip()]
    check(statements(candidate,"InitMap")==["InitLibs();","InitTriggers();"],"Map entry")
    check(statements(candidate,"InitLibs")==[init(k)+"();" for k in keys],"Map libraries")
    handlers={}
    for source in [candidate,*libs.values()]:
        for m in re.finditer(r"^void (\w+) \(\) \{\n(.*?)\n\}",source,flags=re.M|re.S):
            check(m[1] not in handlers,"Duplicate definition")
            handlers[m[1]]=m[2]
    direct=[]
    counts=Counter()
    for k in (*keys,"Map"):
        if k!="Map":
            src=candidate if k in special else libs[k]
            lib=statements(src,init(k))
            check(lib[-1]==trigger(k)+"();" and lib.count(lib[-1])==1,"Library trigger order")
            body=statements(src,trigger(k))
        else:
            body=statements(candidate,"InitTriggers")
        for statement in body:
            m=re.fullmatch(r"(\w+)\(\);",statement)
            check(m and m[1] in handlers,"Indirect registration")
            hook=handlers[m[1]]
            created=re.findall(r'^(?: +)(\w+) = TriggerCreate\("(\w+)"\);',hook,flags=re.M)
            check(len(created)==hook.count("TriggerCreate(")==1 and
                  not re.search(r"\b(if|while|return|for|TriggerDestroy)\b",hook),"Branched registration")
            direct.append((*created[0],hook))
            counts[k]+=1
    check(len(direct)==len({n for n,fn,body in direct})==1202,"Trigger inventory")
    return direct,counts


def registered_scripts(candidate,files):
    direct,counts=direct_triggers(candidate,files)
    expanded=[(n,fn) for n,fn,body in direct]
    countdown=expanded.index(("libGame_gt_AnnounceCountdown","libGame_gt_AnnounceCountdown_Func"))
    return dict(calls=len(expanded),groups=dict(counts),countdown_zero_based=countdown,
                ordered_sha256=digest(json.dumps(expanded,separators=(",",":")).encode()))



def string_bindings(pe,new,code):
    def read(rva,n):
        return code[rva-TEXT_RVA:rva-TEXT_RVA+n]
    def relative(rva):
        return rva+4+unpack_from("<i",read(rva,4))[0]
    def literal(rva):
        chunk=pe.read(rva,160)
        check(b"\0" in chunk,"Unterminated constant")
        return chunk.split(b"\0",1)[0]
    for lo,hi,pin in WINDOWS:
        check(digest(read(lo,hi-lo))==pin,"Changed static code at "+hex(lo))
    for instruction,dest in ((0x830f9f,0xaeeaa0),(0x830fa8,0x1ff3300),(0x1ff3303,0x3b8c910),
                             (0x1ff25cf,0x3b8c910),(0xaeea34,0x200f460),(0x200f47c,0x1ff6b50),
                             (0x1ff6b69,0x1ff73c0),(0x1ff73f6,0x26b4fa0),(0x1ff740e,0x1ff7240),
                             (0x200f483,0x4020970),(0x229e7c,0x4020980),(0x229e8e,0x4020970),
                             (0x1ff725f,0x4020980),(0x23651d,0x29ab800),(0x236524,0x4120b50+1414*24),
                             (0x20048d6,0x20dc850),(0x20dc85d,0xac11a0),(0x20dc885,0x1ff6be0),
                             (0xac11ae,0x2f71858),(0xac11b3,0xabfcd0),(0xabfd10,0x3673d40)):
        check(relative(instruction)==dest,"Relative target changed at "+hex(instruction))
    check(unpack_from("<I",read(0x200accc+1414*4,4))[0]==0x20048d2 and
          literal(0x29ab800)==b"TriggerCreate" and literal(0x26b51f0)==b"TriggerConstants","VM names")
    check(unpack_from("<Q",pe.read(0x26b4fa0+32,8))[0]==pe.base+0xae8110
          and read(0xae8110,6)==bytes.fromhex("b811000000c3"),"String class")
    start,size,expected=NAMES
    names=pe.read(start,size)
    check(digest(names)==expected and new.read(start+0x3000,size)==names,"Constant inventory changed")
    matching=[]
    for match in re.finditer(rb"\xe8",read(0xaeeaa0,0xb0d7d0-0xaeeaa0)):
        site=0xaeeaa0+match.start()
        if relative(site+1)!=0xaee9e0:
            continue
        if site==0xaeeb03:
            n,v,length=relative(0xaeeaf6),relative(0xaeeada),0x11
        else:
            check(read(site-19,3)==b"\x4c\x8d\x05" and read(site-12,1)==b"\xba" and
                  read(site-7,3)==b"\x48\x8d\x0d","Unexpected string arguments")
            n,v=relative(site-4),relative(site-16)
            length=unpack_from("<I",read(site-11,4))[0]
        key,value=literal(n),literal(v)
        check(start<=n and n+length<start+size and len(key)==length and key.startswith(b"c_")
              and value,"Missing name or nonempty argument")
        matching.append((key,value))
    check(len(matching)==len({k for k,v in matching})==2396 and
          len({v for k,v in matching})==2187,"String call census")
    return matching


def apply_strings(state,bindings):
    """Advance a supplied ordinary registry in native call order. Never merge equal text values."""
    refs={}
    for name,value in bindings:
        check(name not in refs and value and b"\0" not in value,"Bad or duplicate string binding")
        word=state.allocate(17)
        check(word!=0,"String registry exhausted")
        refs[name]=word
    return refs


def projected_state(bindings,trace):
    # This isolated contribution omits all unclassified startup work.
    state=ObjectRegistry()
    refs=apply_strings(state,bindings)
    check(len(set(refs.values()))==len(bindings),"Aliased constant slots")
    check(CLASSES==dict(playergroup=11,unitgroup=22,timer=19,soundlink=16),"Constructor classes")
    seen=set()
    for name,kind in trace:
        if kind=="soundlink":
            continue
        check(name not in seen and state.allocate(CLASSES[kind]),"Missing constructor or alias")
        seen.add(name)
    size=len(state.live)
    check(size==len(bindings)+len(seen),"Live object mismatch")
    return dict(string_slots=len(refs),non_audio_globals=len(seen),conditional_live=size,
                first_possible_virgin_slot=size+2,
                minimum_allocations_through_wrapped_generation_one_sound=size+65536)


def first_sound(source):
    codec,raw=game(source,SOURCE,41810)
    check(digest(raw)==SOURCE_GAME_SHA256,"Source event member")
    i,row=next((i,r) for i,r in enumerate(codec.decode_replay_game_events(raw)) if r["_eventid"]==46)
    check((i,row["_gameloop"],row["m_sound"])==(33,68,0x3a0c7b),"Opening report changed")
    return dict(ordinal=i,loop=row["_gameloop"],historical_word=row["m_sound"])


def measure(exe,reference,latest,root,index,wells,source):
    pe=Image(pinned(exe,OLD_PE))
    new=Image(pinned(latest,LATEST))
    bindings=string_bindings(pe,new,pinned(reference,TEXT))
    known=registry(exe,reference)
    check(known["pool"]=="0x4020980" and known["first_slot"]==2,"Different registry")
    current=locate(structure(exe,OLD_PE,0),structure(latest,LATEST,0x3000),SITES)
    original_native(exe,reference)
    typed_native(exe,reference)
    candidate,files=load_sources(root,index,wells)
    hooks=registered_scripts(candidate,files)
    paths,by_library,trace=assignments(files)
    stable=stable_timers(candidate,files,paths)
    check(stable["fixed_target_cells"]==109 and len(trace)==2106,"Global census")
    model=projected_state(bindings,trace)
    return dict(first_report=first_sound(source),native_build=98348,latest=98858,name_block_sha256=NAMES[2],name_block_bytes=NAMES[1],
                name_value_sha256=digest(b"".join(n+b"\0"+v+b"\0" for n,v in bindings)),
                distinct_values=len(set(v for n,v in bindings)),model=model,direct_registrations=hooks,
                native_candidates={k:hex(v) for k,v in current.items()},verified_instruction_bytes=sum(b-a for a,b,h in WINDOWS),
                verified_live_instructions=False,ten_startup_state_known=False,ten_sound_word=None,
                complete_inputs_added=0,verified_sync=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("exe","reference","latest","root","index","wells","source"):
        cli.add_argument(name,type=Path)
    print(json.dumps(measure(**vars(cli.parse_args())),sort_keys=True,indent=2))
