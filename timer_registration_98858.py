"""Bind direct timer registrations to verified source constructor ordinals, never runtime handles."""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import asdict,dataclass
import json
from pathlib import Path
import re

from galaxy_constant_slots_98858 import direct_triggers
from galaxy_interleaving_98858 import evidence,trace,wrappers
from literal_inputs_98785 import check,digest
from sound_live_globals_98858 import (LIBS,assignments,components,definition,headers,load_sources,
                                     locations,stable_timers)

CALL = re.compile(r'TriggerAddEventTimer\((\w+), ([^,;]+)\);')
ENABLE = re.compile(r'TriggerEnable\((\w+), (true|false)\);')


@dataclass(frozen=True)
class TimerRegistration:
    registration: int
    trigger: int
    destination: str
    callback: str
    timer: str
    constructor: int
    timer_ordinal: int
    source_event: int
    stable: bool
    may_rebind: bool
    enable_before: bool|None


def resolve(ref,decls,constants):
    def index(m):
        expr = m[1]
        if expr.startswith("(") and expr.endswith(")"):
            expr = expr[1:-1]
        token = constants.get(expr,expr)
        check(token.isdecimal(),"Unresolved index")
        return "["+str(int(token))+"]"
    name = re.sub(r"\[([^\[\]]+)\]",index,ref)
    check(list(locations(name,{},decls,constants))==[(name,"timer",())],"Not a declared timer")
    return name


def hooks(direct):
    for trigger,(dest,callback,body) in enumerate(direct):
        lines = [s.strip() for s in body.splitlines() if s.strip()]
        check(lines[0]==f'{dest} = TriggerCreate("{callback}");',"Missing own trigger creation")
        enabled = None
        for line in lines[1:]:
            check("=" not in line,"Unexpected direct write before a registration")
            if "TriggerEnable(" in line:
                m = ENABLE.fullmatch(line)
                check(m and m[1]==dest,"Unresolved enable call")
                enabled = m[2]=="true"
            if "TriggerAddEventTimer(" in line:
                m = CALL.fullmatch(line)
                check(m and m[1]==dest,"Timer registered on a different trigger")
                yield trigger,dest,callback,m[2],enabled


def path_end(line,start):
    """Read one dotted field path past balanced, possibly indirect array subscripts."""
    parts = []
    while True:
        m = re.match(r"\w+",line[start:])
        check(m is not None,"Malformed field")
        parts.append(m[0])
        start += len(m[0])
        while line[start:start+1]=="[":
            depth = 1
            start += 1
            while depth and start<len(line):
                depth += (line[start]=="[")-(line[start]=="]")
                start += 1
            check(not depth,"Unbalanced index")
        if line[start:start+1]!=".":
            return tuple(parts),start
        start += 1


def rebindings(candidate,files,refs):
    """Find explicit writes to an entire referenced family or an ancestor, outside initialization."""
    families = {components(n) for n in refs}
    roots = re.compile(r"\b(?:"+"|".join(sorted({k[0] for k in families}))+r")\b")
    prefixes = {"nativelib":"Ntve",**LIBS}
    writes = Counter()
    for name,src in dict(files,custom_map=candidate).items():
        lib = prefixes.get(name.removesuffix(".galaxy"))
        if lib:
            src = src.replace(definition(src,"void","lib"+lib+"_InitVariables"),"")
        for raw in src.splitlines():
            if "=" not in raw or not roots.search(raw):
                continue
            line = re.sub(r'"(?:[^"\\]|\\.)*"','""',raw).partition("//")[0]
            for m in roots.finditer(line):
                path,end = path_end(line,m.start())
                if re.match(r"\s*=(?!=)",line[end:]):
                    writes.update(p for p in families if p[:len(path)]==path)
    return writes


def registrations(candidate,files,events):
    """All ordinals zero based. Pass events from galaxy_interleaving_98858.trace."""
    direct,_ = direct_triggers(candidate,files)
    wrappers(files,direct)
    paths,_,prior = assignments(files)
    stable = stable_timers(candidate,files,paths)["named_families"]
    decls,constants = headers(files)
    calls = list(hooks(direct))
    names = [resolve(ref,decls,constants) for _,_,_,ref,_ in calls]
    check(len(calls)==301 and len(set(names))==287,"Timer registration census")
    writes = rebindings(candidate,files,names)
    check(writes=={("libUIUI_gv_killLogItems","lv_timer"):2},"Different explicit rebindings")
    order,timers,callbacks = [],{},[]
    for i,(role,value) in enumerate(events):
        if role=="global":
            name,kind = value
            if kind=="timer":
                check(name not in timers,"Multiple timer initializations")
                timers[name] = (len(order),len(timers),i)
            order.append(value)
        elif role=="callback":
            callbacks.append((value.decode("ascii"),i))
    check(order==prior and len(order)==2106 and len(timers)==713,"Different named constructors")
    check([f for f,i in callbacks]==[f for x,f,b in direct],"Different callback trace")
    result = []
    for reg,((trigger,dest,fn,_,enabled),name) in enumerate(zip(calls,names,strict=True)):
        check(name in timers and timers[name][2] < callbacks[trigger][1],"Missing earlier constructor")
        safe = len(components(name))==1 and components(name)[0] in stable
        result.append(TimerRegistration(reg,trigger,dest,fn,name,*timers[name],safe,
                                        bool(writes[components(name)]),enabled))
    return result


def audit(root,index,wells,observations):
    candidate,files = load_sources(root,index,wells)
    events,_,_ = trace(candidate,files,evidence(observations))
    rows = registrations(candidate,files,events)
    columns = [asdict(r) for r in rows]
    uses = Counter(r.timer for r in rows)
    repeated = {k:v for k,v in uses.items() if v>1}
    check(repeated=={"libGame_gv_openTheGatesTimer":15},"Unexpected repeated binding")
    stable = [r for r in rows if r.stable]
    check(not any(r.may_rebind for r in stable),"Stability conflict")
    return dict(registrations=len(rows),triggers=len(set(r.trigger for r in rows)),
                trigger_range=[rows[0].trigger,rows[-1].trigger],distinct_cells=len(uses),
                registrations_per_cell=Counter(uses.values()),eligible_timer_constructors=713,
                owner_libraries=Counter(r.timer.split("_")[0] for r in rows),
                stable_occurrences=len(stable),stable_cells=len(set(r.timer for r in stable)),
                potential_rebindings=sum(r.may_rebind for r in rows),
                explicit_trigger_disable_before=sum(r.enable_before is False for r in rows),
                associations_sha256=digest(json.dumps(columns,sort_keys=True,separators=(",",":")).encode()),
                actual_handles_known=False,listener_enabled_known=False,verified_sync=0,complete_inputs_added=0)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("root","index","wells","observations"):
        cli.add_argument(name,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True,indent=2))
