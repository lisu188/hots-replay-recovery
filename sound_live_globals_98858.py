"""Reconstruct retained Galaxy initializer handles and test the resulting ordinary slot bound."""
import argparse
from collections import Counter
from hashlib import md5, sha256
from itertools import product
import json
from pathlib import Path
import re
import struct
from xml.etree import ElementTree
from zipfile import ZipFile

from audit_loadout_98858 import XML
from build_gate_order_map import definition
from dragon_announcer_default_map import script
from first_sync_state_98858 import NEW_INDEX, galaxy
from dispatch_layout_98858 import TEXT
from lift_protocol_98785 import Image, OLD_PE, check, pinned
from sound_object_registry import ObjectRegistry
from sound_startup_98858 import LIBS, LOOP, original_native
from verify_dragon_announcer_producer import ordered
from verify_script_sync_words import script_closure
from well_resources_98785 import WELLS


CTOR={"PlayerGroupEmpty()":"playergroup","UnitGroupEmpty()":"unitgroup","TimerCreate()":"timer",
      'SoundLink("EditorDefaultSound", -1)':"soundlink"}
CLASSES={"playergroup":11,"soundlink":16,"timer":19,"unitgroup":22}
FIELD=re.compile(r"(\w+)((?:\[\w+\])*)")
DECL=re.compile(r"\s*(\w+)((?:\[[^\]]+\])*)\s+(\w+);")
LHS=r"\w+(?:\[\w+\])*(?:\.\w+(?:\[\w+\])*)*"
ASSIGN=re.compile(rf"({LHS}) = (.+);")
CORE_CALLS={"AbilityCommand","UnitFilter","CatalogFieldValueGetAsInt","IntToString","GameMapPath",
            "SoundLink","UserDataGetInt","Color","GameCheatsEnabled","StringExternal",
            "TimerCreate","PlayerGroupEmpty","UnitGroupEmpty"}


def headers(files):
    decls,constants={},{}
    for lib,raw in files.items():
        if not lib.endswith("_h.galaxy"):
            continue
        struct_name=""
        for line in raw.splitlines():
            constant=re.fullmatch(r"const int (\w+) = ([^;]+);",line)
            if constant:
                constants[constant[1]]=constant[2]
            begin=re.fullmatch(r"struct (\w+) \{",line)
            if begin:
                struct_name=begin[1]
                continue
            if line.strip() in ("}","};"):
                struct_name=""
                continue
            m=DECL.fullmatch(line)
            if m:
                key=struct_name,m[3]
                value=m[1],re.findall(r"\[([^\]]+)\]",m[2])
                check(key not in decls or decls[key]==value,"Inconsistent type declarations")
                decls[key]=value
    return decls,constants


def number(expr,constants):
    parts=[]
    for term in expr.split("+"):
        term=term.strip()
        val=term if term.isdecimal() else constants[term]
        check(val.isdecimal(),"Unresolved array length "+term)
        parts.append(int(val))
    return sum(parts)


def locations(lhs,loops,decls,constants):
    owner=""
    offsets=[]
    for field in lhs.split("."):
        m=FIELD.fullmatch(field)
        check(m is not None,"Invalid lvalue")
        owner,dims=decls[owner,m[1]]
        args=re.findall(r"\[(\w+)\]",m[2])
        check(len(dims)==len(args),"Index rank differs: "+lhs)
        for arg,extent in zip(args,dims):
            low,high=loops[arg] if not arg.isdecimal() else (int(arg),int(arg))
            check(0<=low<=high<number(extent,constants),"Index outside "+lhs)
        offsets.append((m[1],args))
    keys=list(loops)
    for index in product(*(range(loops[k][0],loops[k][1]+1) for k in keys)):
        binding=dict(zip(keys,index))
        name=".".join(field+"".join("["+str(binding[a] if a in binding else int(a))+"]" for a in args)
                      for field,args in offsets)
        yield name,owner,index


def components(lhs):
    return tuple(re.sub(r"\[\w+\]","",piece) for piece in lhs.split("."))


def load_sources(root,index,map_path):
    check(sha256(map_path.read_bytes()).hexdigest()==WELLS,"Wrong map")
    candidate=script(map_path)
    data=galaxy(index,NEW_INDEX)
    members={}
    for path in root.rglob("*.galaxy"):
        name=path.relative_to(root).as_posix().lower()
        if not any(name.startswith(f"mods/{pack}.stormmod/base.stormdata/triggerlibs/") for pack in ("core","heroesdata")):
            continue
        value=path.read_bytes()
        check((md5(value).hexdigest(),len(value))==data[name],"Different current Galaxy member")
        check(path.name not in members,"Repeated basename")
        members[path.name]=value
    deps=script_closure(candidate,members)
    text={k:v.decode("utf-8-sig").replace("\r","") for k,v in deps.items()}
    return candidate.decode("utf-8-sig").replace("\r",""),text


def assignments(files):
    """Keep actual index bindings; rule out later writes to a selected leaf or its ancestors."""
    decls,constants=headers(files)
    prefixes={"nativelib":"Ntve",**LIBS}
    bodies={k:definition(files[k+".galaxy"],"void","lib"+p+"_InitVariables") for k,p in prefixes.items()}
    typed={components(m[1]) for body in bodies.values() for line in body.splitlines()
           if (m:=ASSIGN.fullmatch(line.strip())) and m[2] in CTOR}
    by_name,events={},[]
    per_lib={}
    actual_order=["nativelib","gamelib","mapmechanicslib","ailib","uilib",
                  "startingexperiencelib","soundlib","gamedatahelperlib","supportlib","heroeslib"]
    for lib in actual_order:
        body=bodies[lib]
        prefix="lib"+prefixes[lib]+"_InitVariables"
        ordered(body,"if ("+prefix+"_completed)","return;",prefix+"_completed = true;")
        check(set(re.findall(r"\b(\w+)\(",body))<=CORE_CALLS,"Unanalyzed initializer callee")
        scopes,block_lines=[],[]
        counts=Counter()
        for line_no,raw_line in enumerate(body.splitlines()[1:-1]):
            line=raw_line.strip()
            if line.endswith("{"):
                m=LOOP.fullmatch(line)
                scopes.append((m[1],(0,number(m[2],constants))) if m and
                              (m[2].isdecimal() or constants.get(m[2],"").isdecimal()) else None)
                block_lines.append(line_no)
            elif line=="}":
                scopes.pop()
                block_lines.pop()
            elif m:=ASSIGN.fullmatch(line):
                lhs,rhs=m.groups()
                chain=components(lhs)
                if not any(k[:len(chain)]==chain for k in typed):
                    continue
                check(rhs in CTOR,"Overlapping nonconstructor write or ancestor write: "+lhs)
                check(None not in scopes and len(dict(scopes))==len(scopes),"Unresolved initializer condition or loop index")
                for address,datatype,indices in locations(lhs,dict(scopes),decls,constants):
                    check(datatype==CTOR[rhs] and address not in by_name,"Mistyped or overwritten global: "+address)
                    by_name[address]=datatype
                    counts[datatype]+=1
                    order=tuple(zip(block_lines,indices))+((line_no,0),)
                    events.append((actual_order.index(lib),order,address,datatype))
            elif "=" in line and any(root[0] in line for root in typed):
                check(False,"Unparsed write involving a selected global: "+line)
        check(not scopes,"Unclosed initializer")
        per_lib[lib]=counts
    return by_name,per_lib,[(name,kind) for _,_,name,kind in sorted(events)]


def stable_timers(map_script,files,paths):
    """Only direct scalar/array globals with uses restricted to named non-destructive timer operations."""
    roots={}
    for cell,kind in paths.items():
        if kind=="timer" and "." not in cell:
            root=cell.partition("[")[0]
            roots.setdefault(root,[]).append(cell)
    original=set(roots)
    name_pattern=re.compile(r"\b("+"|".join(map(re.escape,sorted(roots)))+r")\b")
    methods=r"(?:TimerStart|TimerPause|TimerRestart|TimerIsPaused|TimerGetRemaining|TimerGetElapsed|TimerGetDuration)"
    first=re.compile(r"\b"+methods+r"\(\s*$")
    second=re.compile(r"\bTriggerAddEventTimer\(\s*\w+\s*,\s*$")
    for name,source in dict(files,custom_map=map_script).items():
        prefix=({"nativelib":"Ntve",**LIBS}).get(name.removesuffix(".galaxy"))
        if prefix:
            source=source.replace(definition(source,"void","lib"+prefix+"_InitVariables"),"")
        for line in source.splitlines():
            line=line.partition("//")[0]
            declaration=DECL.fullmatch(line)
            if name.endswith("_h.galaxy") and declaration and declaration[1]=="timer":
                continue
            for match in name_pattern.finditer(line):
                key=match[1]
                if key not in roots:
                    continue
                rank=roots[key][0].count("[")
                arg=re.match(r"((?:\[\w+\])*)\s*[,)]",line[match.end():])
                if (not arg or arg[1].count("[")!=rank or
                    not(first.search(line[:match.start()]) or second.search(line[:match.start()]))):
                    del roots[key]
    return dict(named_families={r:len(cells) for r,cells in sorted(roots.items())},
                fixed_target_cells=sum(map(len,roots.values())),direct_families_examined=len(original))


def typed_native(exe,reference):
    pe,code=Image(pinned(exe,OLD_PE)),pinned(reference,TEXT)
    for site,table,method,kind in ((0x20c5e29,0x26b3be0,0xacf6e0,11),(0xc29b69,0x26b4f18,0xae8150,19),
                                 (0xae326e,0x26b4d70,0xae8170,22),(0x20d3b1e,0x26b4bb8,0xae8100,16)):
        off=site-0xba000
        check(code[off:off+3]==bytes.fromhex("48 8d 05") and
              site+7+struct.unpack_from("<i",code,off+3)[0]==table and
              struct.unpack("<Q",pe.read(table+32,8))[0]==pe.base+method and
              code[method-0xba000:method-0xba000+6]==b"\xb8"+struct.pack("<I",kind)+b"\xc3","Class binding")


def counterexample(trace,wanted_slot,prior_generation):
    """Unobserved legal prehistory followed by the same selected named initializations."""
    reg=ObjectRegistry()
    partner=wanted_slot+1
    for slot in range(2,partner+1):
        check(reg.allocate(11)&65535==slot,"Virgin order")
    for _ in range(1,prior_generation):
        reg.retire_slot(wanted_slot)
        check(reg.allocate(11)&65535==wanted_slot,"Isolated scratch reuse")
    for slot in range(2,wanted_slot):
        reg.retire_slot(slot)
    stored={name:reg.allocate(CLASSES[kind]) for name,kind in trace}
    check(len(stored)==len(set(stored.values()))==len(trace) and all(stored.values()),"Global alias")
    for i in range(16):
        key=f"libCore_gv_playerGroupFromPlayer[{i}]"
        previous=stored[key]
        stored[key]=reg.allocate(CLASSES["playergroup"])
        reg.retire_slot(previous&65535)
    default_group=reg.allocate(CLASSES["playergroup"])
    reg.retire_slot(default_group&65535)
    # Release the two opaque objects after the selected startup operations.
    reg.retire_slot(wanted_slot)
    reg.retire_slot(partner)
    link=reg.allocate(16)
    sound=reg.allocate(15)
    check((link&65535)==partner and sound==((prior_generation+1)<<16)|wanted_slot and
          all(reg.live[w&65535]==CLASSES[k] and reg.generations[w&65535]==w>>16
              for n,k in trace for w in (stored[n],)),"Touched retained global")
    return sound


def audit(exe,text,root,index,wells,xml):
    original_native(exe,text)
    typed_native(exe,text)
    candidate,files=load_sources(root,index,wells)
    type_docs=files["natives.galaxy"]
    ordered(type_docs,"automatically keeps track of these objects","when nothing in the script references them",
            "playergroup","soundlink","timer","unitgroup")
    ordered(definition(candidate,"void","InitMap"),"InitLibs();","InitTriggers();")
    ordered(definition(candidate,"void","InitLibs"),"libNtve_InitLib();","libCore_InitLib();")
    ordered(definition(files["nativelib.galaxy"],"void","libNtve_InitLib"),
            "libNtve_InitVariables();","libNtve_InitTriggers();")
    ordered(definition(files["heroeslib.galaxy"],"void","libCore_InitLib"),
            "libCore_InitLibraries();","libCore_InitVariables();","libCore_InitTriggers();")
    others=definition(files["heroeslib.galaxy"],"void","libCore_InitLibraries")
    check(re.findall(r"lib(\w+)_InitVariables\(\);",others)==
          ["Ntve","Game","MapM","AIAI","UIUI","StEx","Sond","GDHL","Sprt"],"Different initialization order")
    hooks=definition(files["nativelib.galaxy"],"void","libNtve_InitTriggers")
    names=re.findall(r"\b(libNtve_gt_\w+_Init)\(\);",hooks)
    check(len(names)==4, "Built-in registrations")
    for name in names:
        hook=definition(files["nativelib.galaxy"],"void",name)
        check(set(re.findall(r"(\w+)\(",hook))<={
            "TriggerCreate","TriggerAddEventDialogControl","TriggerEnable","TriggerAddEventUnitProperty"} and
            "_gv_" not in hook,"Built-in registration has additional operations")
    paths,by_lib,trace=assignments(files)
    check(sha256(xml.read_bytes()).hexdigest()==XML,"Wrong target catalogs")
    with ZipFile(xml) as z:
        catalog=ElementTree.fromstring(z.read("mods/core.stormmod/base.stormdata/gamedata/sounddata.xml"))
        row,=catalog.findall("CSound[@id='EditorDefaultSound']")
        check(row.find("AssetArray") is None,"Default descriptor differs")
    counts=Counter(paths.values())
    stable=stable_timers(candidate,files,paths)
    floor=sum(v for k,v in counts.items() if k!="soundlink")
    check(len(paths)==2106 and floor==1818 and stable["fixed_target_cells"]==109,"Reference census differs")
    witness=[counterexample(trace,2,1),counterexample(trace,65533,65532)]
    check(witness[0]^witness[1]==0xffffffff,"Complementary witness pair")
    return dict(by_library=by_lib,distinct_cells_by_type=counts,ordinary_live_lower_bound=floor,
                retained_timer_subset_through_ordinary_play=stable,
                conditional_with_successful_editor_soundlinks=len(paths),
                last_slot_already_issued_by_this_bound=floor+1,virgin_sound_slot_lower_bound=floor+2,
                low_generation_one_words_requiring_reuse_wrap=floor,
                total_allocations_lower_bound_for_a_wrapped_generation_one_word=floor+65536,
                live_timer_plus_link_plus_sound_lower_bound=stable["fixed_target_cells"]+2,
                complementary_modeled_words=witness,ordinary_example_wraps=0,
                ordered_assignment_sha256=sha256(("\n".join(f"{n} {k}" for n,k in trace)+"\n").encode()).hexdigest(),
                sorted_cell_sha256=sha256(("\n".join(f"{p} {paths[p]}" for p in sorted(paths))+"\n").encode()).hexdigest(),
                native_allocator_build=98348,target_sound_word=None)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("exe","text","root","index","wells","xml"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),indent=2,sort_keys=True))
