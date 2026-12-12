"""Source callable inventory for the pinned adapted map. No native ordinals."""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass,replace
import json
from pathlib import Path
import re

from galaxy_constant_slots_98858 import direct_triggers
from literal_inputs_98785 import check,digest
from sound_live_globals_98858 import load_sources

ROOT = "MapScript.galaxy"
LEX = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\[^\n]|[^"\\\n])*"',re.S)
SIGNATURE = re.compile(r'(?:(native)\s+)?(\w+)\s+(\w+)\s*\(([^()\n]*)\)\s*(;|\{)')
INCLUDE = re.compile(r'include\s+"triggerlibs/(\w+)"',re.I)
CREATION = re.compile(r'(\w+)\s*=\s*TriggerCreate\("(\w+)"\);')
CONTROL = {"if","for","while","return"}


@dataclass(frozen=True)
class Declaration:
    name: str
    kind: str
    result: str
    parameters: str
    source: str
    line: int
    role: str = "ordinary"


@dataclass(frozen=True)
class Creation:
    destination: str
    name: str
    owner: str
    source: str
    line: int


@dataclass(frozen=True)
class Inventory:
    declarations: tuple
    includes: tuple
    callbacks: tuple
    callback_definitions: tuple
    creations: tuple
    external_calls: dict

    @property
    def definitions(self):
        return tuple(d for d in self.declarations if d.kind=="definition")


def expanded(candidate,files,includes):
    """Expand first visits at the statement, leaving later includes as evidence."""
    visited = set()

    def walk(name,text):
        clean = LEX.sub(lambda m:m[0] if m[0][0]=='"' else "\n"*m[0].count("\n")+" ",text)
        for i,line in enumerate(clean.splitlines(),1):
            s = line.strip()
            if not s:
                continue
            m = INCLUDE.fullmatch(s)
            if m:
                target = m[1].lower()+".galaxy"
                check(target in files,"Missing source "+target)
                includes.append((name,i,target,target not in visited))
                if target not in visited:
                    visited.add(target)
                    yield from walk(target,files[target])
            else:
                check(not s.lower().startswith(("include ","#")),"Unsupported directive")
                yield name,i,s

    yield from walk(ROOT,candidate)
    check(visited==set(files),"Unreached member")


def scan(candidate,files):
    includes,entries,creations,calls = [],[],[],Counter()
    depth,body = 0,None
    for source,line,s in expanded(candidate,files,includes):
        clean = LEX.sub('""',s)
        check('"' not in clean.replace('""','') and '/*' not in clean,"Unclosed string or comment")
        if depth==0:
            check(body is None,"Unclosed function")
            sig = SIGNATURE.match(clean)
            if sig:
                native,result,name,args,end = sig.groups()
                check(not args or re.fullmatch(r"\w+ \w+(?:, \w+ \w+)*",args),"Unsupported signature")
                check(not native or end==";","Native body")
                kind = "native" if native else "prototype" if end==";" else "definition"
                entries.append(Declaration(name,kind,result,args,source,line))
                clean = clean[sig.end()-1:]
                if end=="{":
                    body = name
                else:
                    check(clean==";","Trailing declaration")
            else:
                check("(" not in clean or clean.startswith("const "),"Unparsed declaration "+source+":"+str(line))
        if body:
            calls.update(k for k in re.findall(r"\b(\w+)\s*\(",clean) if k not in CONTROL)
            if re.search(r"\bTriggerCreate\s*\(",clean):
                m = CREATION.fullmatch(s)
                check(m,"Indirect or unparsed TriggerCreate")
                creations.append(Creation(m[1],m[2],body,source,line))
        depth += clean.count("{")-clean.count("}")
        check(depth>=0,"Unbalanced scope")
        if not depth:
            body = None
    check(not depth,"Open scope at end")
    return entries,tuple(includes),tuple(creations),calls


def bind(entries,creations,direct):
    by_kind = {k:{} for k in ("native","prototype","definition")}
    for d in entries:
        table = by_kind[d.kind]
        check(d.name not in table,"Duplicate or overloaded "+d.kind)
        table[d.name] = d
    defs,proto,native = (by_kind[k] for k in ("definition","prototype","native"))
    check(not (native.keys()&defs.keys()) and len({k.lower() for k in defs})==len(defs),"Definition collision")
    for name,p in proto.items():
        check(name in defs and (p.result,p.parameters)==(defs[name].result,defs[name].parameters),
              "Prototype without matching definition")
    sites = {s.name:s for s in creations}
    check(len(sites)==len(creations),"Repeated callback literal")
    for name in sites:
        check(name in defs and (defs[name].result,defs[name].parameters)==
              ("bool","bool testConds, bool runActions"),"Unbound or mistyped callback")
    direct_names = tuple(fn for dest,fn,body in direct)
    check(len(set(direct_names))==len(direct_names),"Duplicate direct callback")
    for dest,fn,body in direct:
        check(fn in sites and sites[fn].destination==dest and
              f'{dest} = TriggerCreate("{fn}");' in body,"Different direct callback assignment")
    owners = {s.owner for s in creations}
    direct_set = set(direct_names)

    def role(d):
        if d.kind!="definition":
            return d.kind
        if d.name in direct_set:
            return "direct_callback"
        if d.name in sites:
            return "generated_callback" if d.name.startswith("auto_") else "other_callback"
        if d.name in owners:
            return "creation_owner"
        return "ordinary"

    records = tuple(replace(d,role=role(d)) for d in entries)
    definitions = {d.name:d for d in records if d.kind=="definition"}
    return records,direct_names,tuple(definitions[k] for k in direct_names)


def inventory(candidate,files):
    direct,_ = direct_triggers(candidate,files)
    entries,includes,creations,calls = scan(candidate,files)
    records,names,callbacks = bind(entries,creations,direct)
    defined = {d.name for d in records}
    externals = {name:n for name,n in calls.items() if name not in defined}
    return Inventory(records,includes,names,callbacks,creations,externals)


def fingerprint(rows):
    return digest(json.dumps(rows,ensure_ascii=True,separators=(",",":")).encode())


def audit(root,index,wells):
    result = inventory(*load_sources(root,index,wells))
    first = tuple(dict.fromkeys(d.name for d in result.declarations))
    definitions = tuple(d.name for d in result.definitions)
    counts = Counter(d.kind for d in result.declarations)
    check(counts=={"definition":4605,"prototype":2043},"Different callable inventory")
    check(len(result.callbacks)==1202 and len(result.creations)==1303,"Different callback count")
    check(len(result.includes)==167 and sum(first_visit for *_,first_visit in result.includes)==22,
          "Different source closure")
    proto_positions = {d.name:i for i,d in enumerate(result.declarations) if d.kind=="prototype"}
    check(all(proto_positions.get(d.name,-1)<i for i,d in enumerate(result.declarations)
              if d.kind=="definition"),"Prototype after definition")
    source_callbacks = tuple(d.name for d in result.definitions if d.role=="direct_callback")
    entries = [(d.name,d.kind,d.result,d.parameters,d.source,d.line,d.role) for d in result.declarations]
    registered = set(result.callbacks)
    owners = Counter(s.owner for s in result.creations)
    switched = [s for s in result.creations if s.name in registered and s.name!=s.destination+"_Func"]
    check(len(switched)==5,"Different adapted callbacks")
    return dict(include_directives=len(result.includes),
        first_includes=[name for _,_,name,fresh in result.includes if fresh],
        include_evidence_sha256=fingerprint(result.includes),
        declarations_sha256=fingerprint(entries),definitions=counts["definition"],
        explicit_natives=counts["native"],prototypes_before_matching_definition=len(proto_positions),
        definitions_by_source=Counter(d.source for d in result.definitions),
        definition_roles=Counter(d.role for d in result.definitions),
        first_declaration_names_sha256=fingerprint(first),definition_names_sha256=fingerprint(definitions),
        first_declaration_vs_definition_different_positions=sum(a!=b for a,b in zip(first,definitions,strict=True)),
        all_trigger_create_calls=len(result.creations),distinct_creation_owners=len(owners),
        owners_also_callback=len(set(owners)&{s.name for s in result.creations}),
        direct_callbacks=len(result.callbacks),direct_callback_missing=0,direct_callback_overloads=0,
        direct_callback_signature="bool (bool testConds, bool runActions)",
        direct_names_different_from_destination_plus_suffix=len(switched),
        callback_definition_names_sha256=fingerprint(source_callbacks),
        callback_registration_names_sha256=fingerprint(result.callbacks),
        callback_order_different_positions=sum(a!=b for a,b in zip(source_callbacks,result.callbacks,strict=True)),
        external_names=len(result.external_calls),external_calls=sum(result.external_calls.values()),
        external_counts_sha256=fingerprint(sorted(result.external_calls.items())),
        native_indices_verified=False,compiler_order_verified=False,verified_sync=0,complete_inputs_added=0)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("root","index","wells"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True,indent=2))
