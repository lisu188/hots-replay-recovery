"""Conditional class sequences from the adapted Galaxy source. No runtime identifiers."""
from argparse import ArgumentParser
from collections import Counter
from itertools import groupby
import json
from pathlib import Path
import re
from struct import pack

from galaxy_constant_slots_98858 import direct_triggers
from galaxy_literal_cache_98858 import LiteralPool,script_sites
from literal_inputs_98785 import check,digest
from sound_live_globals_98858 import (ASSIGN,CLASSES,CTOR,LIBS,LOOP,assignments,definition,
                                     headers,load_sources,locations,number)
from sound_object_registry import ObjectRegistry

ORDER = ("Ntve","Core","Game","MapM","AIAI","UIUI","StEx","Sond","GDHL","Sprt")
SPECIAL = {"Game":"gf_HistoricalGame","MapM":"gf_HistoricalCamp"}
PROOFS = {"sound-live-globals":"5f02de120bd43767d67d6b073b55a609003113d047d667cc1d577b809ba6a948",
          "galaxy-constant-slots":"24339ebe26048b7976495d377d4c45ba5fb55657fc2d635c380e87c5fcd5e5f6",
          "galaxy-literal-cache":"f66228433fb045c931c54c2f130cca06552bc6d153ad0eaae0d5711ade8002b6"}


def statements(text,name):
    return [s.strip() for s in definition(text,"void",name).splitlines()[1:-1] if s.strip()]


def order(candidate,libs):
    """Expand actual variable guards once, and only direct, straight-line library calls."""
    steps,visits = [],Counter()
    for lib in ORDER:
        src = candidate if lib in SPECIAL else libs[lib]
        base = SPECIAL.get(lib,"lib"+lib+"_")
        cmd = statements(src,base+"InitLib")
        gate = "lib"+lib+"_InitLib_completed"
        prefix = "lib"+lib+"_Init"
        expected = [f"if ({gate}) {{","return;","}",gate+" = true;"]
        if lib!="Ntve":
            expected.append(prefix+"Libraries();")
        expected.append(prefix+"Variables();")
        if lib=="AIAI":
            expected.append(prefix+"CustomScript();")
            check(not statements(src,prefix+"CustomScript"),"Unmodeled custom script")
        check(cmd==expected+[base+"InitTriggers();"],"Unexpected startup call")
        calls = [] if lib=="Ntve" else statements(libs[lib],prefix+"Libraries")
        for cmd in calls+[prefix+"Variables();"]:
            m = re.fullmatch(r'lib(\w+)_InitVariables\(\);',cmd)
            check(m and m[1] in libs,"Indirect initialization")
            k = m[1]
            if not visits[k]:
                steps.append(("variables",k))
            visits[k]+=1
        steps.append(("hooks",lib))
    check(set(visits)==set(ORDER),"Missing initializer")
    return steps+[("hooks","Map")],visits


def initializer(lib,src,decls,constants):
    name = "lib"+lib+"_InitVariables"
    lines = statements(src,name)
    guard = name+"_completed"
    start = lines.index(guard+" = true;")+1
    check(lines[start-4:start]==[f"if ({guard}) {{","return;","}",guard+" = true;"],"Missing once guard")
    check(all(re.fullmatch(r"int \w+;",s) for s in lines[:start-4]),"Untracked prologue")
    stack,events = [],[]
    for i,line in enumerate(lines[start:],start):
        if line.endswith("{"):
            m = LOOP.fullmatch(line)
            check(m and m[1] not in dict(x[1:] for x in stack),"Unresolved initializer flow")
            stack.append((i,m[1],(0,number(m[2],constants))))
        elif line=="}":
            stack.pop()
        else:
            check(not re.search(r"\b(return|break|continue|if|while)\b",line),"Unexpected flow")
            a = ASSIGN.fullmatch(line)
            if '"' in line:
                check(a and not any(op in line for op in ("//","/*","?","&&","||")),"Unresolved literal")
                parts = line.split('"')
                check(len(parts)%2==1,"Unclosed literal")
                for j,word in enumerate(parts[1::2]):
                    check("\\" not in word.replace("\\\\",""),"Unresolved escape")
                    val = word.replace("\\\\","\\").encode("ascii")
                    # Lexical first iteration only. Later uses of this site hit the same cache.
                    events.append((tuple((ix,0) for ix,_,_ in stack)+((i,j),),("init",val)))
            if a and a[2] in CTOR:
                loops = {k:v for _,k,v in stack}
                for address,kind,indices in locations(a[1],loops,decls,constants):
                    key = tuple((scope[0],value) for scope,value in zip(stack,indices,strict=True))
                    events.append((key+((i,100),),("global",(address,kind))))
    check(not stack,"Unclosed initializer loop")
    return [event for _,event in sorted(events)]


def wrappers(files,direct):
    refs = Counter(n for _,_,body in direct for n in re.findall(r"\b(lib\w+)\(",body))
    targets = {}
    consts = {}
    for src in files.values():
        for key,value in re.findall(r'^const string (\w+) = "([^"]*)";',src,re.M):
            check(key not in consts,"Duplicate constant")
            consts[key] = value
        for match in re.finditer(r"^void (lib\w+) \(trigger t\) \{\n(.*?)\n\}",src,re.M|re.S):
            fn,body = match.groups()
            if fn not in refs:
                continue
            expr = [s.strip() for s in body.splitlines() if s.strip() and not s.strip().startswith("//")]
            m = re.fullmatch(r"TriggerAddEventGeneric\(t, (\w+)\);"," ".join(expr))
            check(m and fn not in targets,"Different event wrapper")
            targets[fn] = m[1]
    check(targets.keys()==refs.keys() and len(refs)==55 and sum(refs.values())==175,"Wrapper inventory")
    result = {fn:consts[n].encode("ascii") for fn,n in targets.items()}
    check(len(set(result.values()))==55 and all(result.values()),"Shared or empty wrapper value")
    return result


def trace(candidate,files,proofs):
    direct,groups = direct_triggers(candidate,files)
    refs = wrappers(files,direct)
    libs = {p:files[k+".galaxy"] for k,p in {"nativelib":"Ntve",**LIBS}.items()}
    phases,visits = order(candidate,libs)
    _,_,expected = assignments(files)
    decls,constants = headers(files)
    events,marks = [],[]
    pos = 0
    for role,lib in phases:
        marks.append((role,lib,len(events)))
        if role=="variables":
            events.extend(initializer(lib,libs[lib],decls,constants))
            continue
        for name,fn,body in direct[pos:pos+groups[lib]]:
            sites = iter(script_sites([(name,fn,body)]))
            for line in body.splitlines():
                for _ in line.split('"')[1::2]:
                    own,value = next(sites)
                    events.append(("callback" if own else "hook",value))
                for callee in re.findall(r"\b(lib\w+)\(",line):
                    check(re.fullmatch(rf"{callee}\({name}\);",line.strip()),"Nested wrapper")
                    events.append(("event",refs[callee]))
            check(next(sites,None) is None,"Unmatched sites")
        pos += groups[lib]
    check(pos==len(direct),"Unvisited hook")
    globals_ = [v for k,v in events if k=="global"]
    hooks = [(k=="callback",v) for k,v in events if k in ("callback","hook")]
    check(globals_==expected and hooks==script_sites(direct),"Order disagrees with prior analyses")
    assignment = digest(("\n".join(f"{n} {k}" for n,k in expected)+"\n").encode())
    literals = digest(b"".join(bytes([own])+v+b"\0" for own,v in hooks))
    check(assignment==proofs["sound-live-globals"]["ordered_assignment_sha256"]
          and literals==proofs["galaxy-literal-cache"]["literal_order"],"Trace pin")
    check(proofs["galaxy-constant-slots"]["model"]["string_slots"]==2396,"Constant count")
    return events,marks,visits


def sequence(events,roles,links,share=False):
    """Synthetic fresh registry. Constants are separate from caches, even for equal contents."""
    state = ObjectRegistry()
    pool = LiteralPool(state,1)
    cached,steps = {},[]
    for i in range(2396):
        state.allocate(17)
    for i,(role,value) in enumerate(events):
        if role=="global":
            cls = CLASSES[value[1]]
            if cls==16 and not links:
                continue
            state.allocate(cls)
        elif role in roles and value:
            key = value if share or role=="event" else i
            if key in cached:
                offset,word = cached[key]
                check(pool.touch(offset)==word,"Cache hit mismatch")
                continue
            offset = pool.append(value)
            word = pool.touch(offset)
            check(pool.touch(offset)==word,"Second use changed")
            cached[key] = offset,word
        else:
            continue
        steps.append((i,role))
    check(len(state.live)==2396+len(steps),"Allocation loss")
    return bytes(state.live.values()),steps


MODELS = {
    "callbacks": (("callback",),False),
    "hook_sites": (("callback","hook"),False),
    "initializer_sites": (("callback","hook","init"),False),
    "wrapper_constants": (("callback","hook","init","event"),False),
    "shared_values": (("callback","hook","init","event"),True),
}


def class_masks(all_links):
    """Union over omission of any class 16 positions. Bit 0 marks a possible missing rank."""
    masks = [0]*len(all_links)
    minimum = 0
    for i,cls in enumerate(all_links):
        check(cls in (11,16,17,19,22),"Unexpected class")
        for j in range(minimum,i+1):
            masks[j] |= 1<<cls
        if cls!=16:
            minimum+=1
    for i in range(minimum,len(masks)):
        masks[i] |= 1
    return masks


def summarize(classes,steps):
    # Compare two permutations with the same set of objects and prior subsequences.
    core = classes[2396:]
    grouped = bytes(v for v in core if v!=17)+bytes([17])*core.count(17)
    check(Counter(core)==Counter(grouped),"Grouped projection changed the class population")
    last_global = max(j for j,(_,role) in enumerate(steps) if role=="global")
    return dict(conditional_live=len(classes),class_counts=Counter(classes),
                ordered_class_sha256=digest(classes),class_runs=sum(1 for _ in groupby(classes)),
                differs_from_globals_first=sum(a!=b for a,b in zip(core,grouped,strict=True)),
                literals_before_last_global=core[:last_global].count(17),
                first_callback_rank=2396+next(i for i,(_,r) in enumerate(steps) if r=="callback"),
                final_global_rank=2396+last_global)


def model(events,roles,share):
    low,s = sequence(events,roles,False,share)
    high,t = sequence(events,roles,True,share)
    check(low==high.replace(b"\x10",b"") and len(high)-len(low)==288,"Not just optional links")
    masks = class_masks(high)
    check(all(masks[i]&(1<<k) for seq in (low,high) for i,k in enumerate(seq)),"Class envelope")
    return dict(no_links=summarize(low,s),all_links=summarize(high,t),
                optional_link_envelope=dict(invariant_class_ranks=sum(m.bit_count()==1 for m in masks),
                    optional_length_ranks=sum(m&1 for m in masks),
                    mask_counts=Counter(hex(m) for m in masks),
                    ordered_mask_sha256=digest(b"".join(pack("<I",m) for m in masks))))


def evidence(folder):
    result = {}
    for key,pin in PROOFS.items():
        raw = (folder/(key+"-98858.json")).read_bytes().replace(b"\r\n",b"\n")
        check(digest(raw)==pin,"Different evidence "+key)
        result[key] = json.loads(raw)
    return result


def audit(root,index,wells,observations):
    proofs = evidence(observations)
    events,marks,visits = trace(*load_sources(root,index,wells),proofs)
    var = [v for k,v in events if k=="init"]
    arg = [v for k,v in events if k in ("callback","hook")]
    wrappers_ = [v for k,v in events if k=="event"]
    check((len(var),var.count(b""),len(set(var)-{b""}),len((set(var)&set(arg))-{b""}))==(75,36,33,3),
          "Unexpected initializer sites")
    check(not (set(arg)|set(var)) & set(wrappers_),"Overlapping wrapper constants")
    results = {k:model(events,*spec) for k,spec in MODELS.items()}
    for key,prior in (("callbacks","callback_names"),("hook_sites","separate_sites")):
        check(results[key]["no_links"]["conditional_live"]==
              proofs["galaxy-literal-cache"]["hypotheses"][prior]["conditional_live"],"Prior model disagreement")
    return dict(models=results,prior_normalized_sha256=PROOFS,variable_calls=visits,
                variable_guard_skips=sum(visits.values())-len(visits),phase_source_offsets=marks,
                source_events=Counter(k for k,_ in events),empty_initializers=var.count(b""),
                initializer_values=len(set(var)-{b""}),initializer_hook_shared_values=3,
                wrapper_constants=len(set(wrappers_)),target_sound_word=None,
                actual_order_known=False,complete_inputs_added=0,verified_sync=0)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("root","index","wells","observations"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True,indent=2))
