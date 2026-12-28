"""Recover the Galaxy function queue from a pinned, expanded source closure."""
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import re
from struct import calcsize, unpack

from command_creator_98858 import locate, structure
from dispatch_layout_98858 import LATEST, TEXT
from galaxy_callback_rank_98858 import native as rank_evidence
from galaxy_callables_98858 import ROOT, fingerprint, inventory
from lift_protocol_98785 import OLD_PE, Image, pinned
from literal_inputs_98785 import check, digest
from sound_live_globals_98858 import load_sources
from verify_dispatch_group_native import TEXT_RVA

WINDOWS = (
    (0x2016610,0x20169a9,"39afe6933a2a34169c1e61a44337bbda510da004e424b8b87929db5085f5b466"),
    (0x20177e3,0x2017852,"c5afd0bc0fbb676f876dbf01f712fa9c20058a23ed34562a90477434b8214c53"),
    (0x2018f06,0x2018fe8,"01d152520c972b2c908e5ae487e24c7c1f9c72667166d4a06c84c1b584afc577"),
    (0x2013000,0x201399c,"eb1b71ae16f2d312f21bbd487948680d8aa2991c4e6b95b547488637831b35a9"),
    (0x200f9b0,0x200fa04,"8b0fe4ec835f10a745183be941e1bab254f1c0ee66bb8d5a9ae2ca21f8f1dc21"),
    (0x200fb90,0x200fc47,"553a1a1b60393b4afcac2d821e10f71dbf9f66006b69ac7ef3c7af3b9b912b63"),
    (0x20128e0,0x2012aac,"7df3101d943c8588367a6ad2efcee810708406c6f36153913e2355c6b944d4d5"),
    (0x2012c50,0x2012ec4,"3e947a512d981e4a1dd5367cbd52c44c3b73835c8db9cb255433eb3859a5aee0"),
    (0x2010880,0x2010935,"e680b934fc9ca3d1b132eba8bcaafbe8d8dc52226d9f5c8ddf154cca79b31917"),
    (0x1ff2d60,0x1ff3030,"06ee1c94b1aa95cff3c0d6066526e8d2c600af2d4922c6d9945bc20efb4b3a10"),
    (0x1ff5870,0x1ff59e8,"c7fbf02334aa42a655f65de6745ddedbc72078aaa5a776c87acd1e1f76c594fc"),
    (0x1ff1f10,0x1ff20de,"ef96905b7c85619d4381ecaf7fe2a5fd9a6c23cfb1be90750d982aeeaa3d087a"),
    (0x2012760,0x2012885,"727900c65aabebbb3b3326b7f17d3f35b0314e62b0856a72bdac5159c6877eb3"),
    (0x20169a9,0x20177e3,"0c39f38b883b6a9f335053962fdfdccd9654e32b2001a8ea59c54dfe11f8d4bb"),
    (0x1ff51d0,0x1ff53a0,"2634b3e08a4cbaa47e1ab8d465b6654d30c2dc0b013b4d0fc93953d656e8f837"),
    (0x1ff3030,0x1ff3043,"0f05b691d551e14b0391a5ae246819e52893189e31fadb3462f188666afdd566"),
    (0x2012ed0,0x2013000,"72c7c1dc7d57f4721e539a4a31022d69ca798bdd82f191d39a789193c6583098"),
    (0x2018fe8,0x20193cc,"62f43fd6813cb546ee1664993249b62b60ecb2b0c31abae0ca74d0a6bf4768cf"),
    (0x201399c,0x2013b14,"c597159b86042015082bf6492eed013cd453685e2117572e8bc2ea605655946c"),
)
# Table ranges include only referenced entries, without alignment padding.
TABLES = {
    'select':(0x2fa7340,458,'I'), 'accept':(0x2fa7a70,381,'I'),
    'next':(0x2fa8070,1350,'i'), 'check':(0x2fa9590,1350,'i'),
    'default':(0x2faaab0,380,'I'), 'base':(0x2fab0b0,380,'I'),
    'translate':(0x29b1760,349,'B'),'lhs':(0x29b18c0,257,'B'),'width':(0x29b19d0,257,'B'),
    'fallback':(0x29b1ae0,384,'H'),'default_goto':(0x29b1de0,103,'h'),
    'action':(0x29b1eb0,384,'h'),'goto':(0x29b21b0,103,'h'),
    'dispatch':(0x29b2280,867,'h'),'match':(0x29b2950,867,'h')
}


TABLE_SHA = "1fb1747784cee638d3cc9af016b15b90cbc44725f2c38efe23482272b70bb50d"
# Rule number -> address of its native action in the reference image.
EVENTS = {4:0x20169db, 7:0x2016a0b, 8:0x2016a21, 99:0x20173d4, 102:0x201742f}
IDENTIFIERS = tuple(range(0x102,0x10e))
INCLUDE = re.compile(rb'"TriggerLibs/([A-Za-z0-9_]+)"')


def tables(image,shift=0):
    result,blocks = {},[]
    for name,(addr,n,kind) in TABLES.items():
        fmt = f"<{n}{kind}"
        raw = image.read(addr+shift,calcsize(fmt))
        blocks.append(raw)
        result[name] = unpack(fmt,raw)
    check(digest(b"".join(blocks))==TABLE_SHA,"Unexpected Galaxy table data")
    return result


def native(exe,reference,latest):
    old,new = Image(pinned(exe,OLD_PE)),Image(pinned(latest,LATEST))
    code = pinned(reference,TEXT)

    def read(a,n):
        return code[a-TEXT_RVA:a-TEXT_RVA+n]

    def word(a):
        return unpack("<I",read(a,4))[0]

    for a,b,h in WINDOWS:
        check(digest(read(a,b-a))==h,"Parser window changed at "+hex(a))
    for a,b in ((0x20167e8,0x2013000),(0x2013647,0x200f9b0),(0x201366d,0x200fb90),
                (0x20138cc,0x2012c50),(0x20169de,0x1ff2d60),(0x1ff2e50,0x1ff5870),
                (0x1ff2ea5,0x1ff1f10),(0x1ff2fc7,0x1ff51d0),(0x2016a17,0x1ff2100),
                (0x2016a2d,0x1ff20e0),(0x2017514,0x200f800)):
        check(read(a,1)==b"\xe8" and a+5+unpack("<i",read(a+1,4))[0]==b,
              "Parser edge changed at "+hex(a))
    t = tables(old)
    check(t==tables(new,0x3000),"Different language tables")
    check(old.read(0x26a5f28,8)==new.read(0x26a8f28,8)==b".galaxy\0","Include suffix")
    check(max(t["select"])==94,"Unsupported lexical trailing context")
    for rule,addr in EVENTS.items():
        check(word(0x2018fe8+4*(rule-2))==addr,"Unexpected reduction action")
        # These productions all run without fetching any additional lookahead.
        states = [i for i,r in enumerate(t["fallback"]) if r==rule]
        check(len(states)==1 and t["action"][states[0]]==-318 and -rule not in t["dispatch"],
              "Unexpected event lookahead")
    kinds = {65:0x103,66:0x103,67:0x103,68:0x105,70:0x10c}
    for r in (*range(1,64),*range(71,89)):
        a = word(0x201399c+4*(r-1))
        if r in (27,40,52,56,60):
            continue
        check(read(a,1)==b"\xb8" and 270<=word(a+1)<=348,"Keyword action changed")
        kinds[r] = word(a+1)
    sites = dict(parser=0x2016610,lexer=0x2013000,symbol=0x200fb90,
                 member=0x200f9b0,include=0x1ff2d60,lookup=0x1ff5870,
                 remember=0x1ff1f10,push=0x1ff51d0,parse_init=0x2012760,
                 callback_queue=0x2016a21,close=0x201742f,program=0x1ff266b)
    hits = locate(structure(exe,OLD_PE,0),structure(latest,LATEST,0x3000),sites)
    return t,kinds,hits


def scan(text,t):
    offset=0
    size=len(text)
    bases,owners,goto,default,accept,select=[t[s] for s in ('base','check','next','default','accept','select')]
    while offset<size:
        state=0
        i=offset
        last=None
        while i<size:
            c=text[i]
            while state!=380:
                n=bases[state]+c
                if n<=0x545 and owners[n]==state:
                    state=goto[n]
                    break
                state=default[state]
            if state==380:
                break
            i+=1
            q=accept[state]
            if q<accept[state+1]:
                last=(i,select[q])
        if last is None:
            raise ValueError(f"No token at {offset}")
        i,rule=last
        check(i-offset<=0x800,"Token over reference buffer bound")
        yield offset,rule,text[offset:i]
        offset=i

class Grammar:
    """A syntax-only parser. Never invoke the original semantic actions."""
    def __init__(self,t):
        self.__dict__.update(t)

    def advance(self,stack,token):
        terminal = self.translate[token]
        events = []
        for _ in range(512):
            state = stack[-1]
            pos = self.action[state]+terminal
            if self.action[state]!=-318 and 0<=pos<=866 and self.match[pos]==terminal:
                d = self.dispatch[pos]
                if d>0:
                    if d==2:
                        check(token==0,"Early accept")
                        return (),tuple(events)
                    return stack+(d,),tuple(events)
                if d in (0,-210):
                    return None
                r = -d
            else:
                r = self.fallback[state]
                if not r:
                    return None
            if r in EVENTS:
                events.append(r)
            n = self.width[r]
            if n:
                stack = stack[:-n]
            nt = self.lhs[r]-116
            pos = self.goto[nt]+stack[-1]
            dest = (self.dispatch[pos] if 0<=pos<=866 and self.match[pos]==stack[-1]
                    else self.default_goto[nt])
            stack = stack+(dest,)
        raise ValueError("Too many reductions before shift")


def tokens(candidate,files,t,includes,hist,wrapper=None):
    seen = set()

    def visit(name,src):
        pending = None
        line = 1
        check("\0" not in src and "\r" not in src,"Need normalized source")
        for _,rule,word in scan(src.encode("utf-8"),t):
            here = line
            line += word.count(b"\n")
            hist[rule] += 1
            if rule in (0,89):
                continue
            yield name,here,rule,word
            if pending is None:
                if rule==54:
                    pending = here
                continue
            m = INCLUDE.fullmatch(word)
            if name=="<wrapper>" and word==b'"MapScript.galaxy"':
                check(rule==70 and ROOT not in files,"Ambiguous map source")
                key = ROOT
            else:
                if wrapper is not None and m is None:
                    m = re.fullmatch(rb'"(Lib[A-Za-z0-9_]+)(?:\.galaxy)?"',word)
                check(rule==70 and m,"Unsupported include")
                key = m[1].decode("ascii").lower()+".galaxy"
                check(key in files,"Unknown library")
            includes.append((name,pending,key,key not in seen))
            pending = None
            if key not in seen:
                seen.add(key)
                yield from visit(key,candidate if key==ROOT else files[key])
        check(pending is None,"Missing include path")

    if wrapper is None:
        yield from visit(ROOT,candidate)
    else:
        yield from visit("<wrapper>",wrapper)
        check(ROOT in seen,"Map not included")
        seen.remove(ROOT)
    check(seen==set(files),"Unreached library")
    yield ROOT,0,-1,b""


def alternatives(r,w,kinds):
    if r==64:
        return IDENTIFIERS
    if r==-1:
        return (0,)
    if r==94:
        check(len(w)==1 and 0<w[0]<128,"Non-ASCII punctuation")
        return (w[0],)
    check(r in kinds,"Unsupported lexical action "+str(r))
    return (kinds[r],)


def declaration(chunk,definition):
    # The grammar supplies the top-level boundaries and distinguishes declarations.
    name,line = chunk[0][:2]
    check(chunk[-1][3]==(b"}" if definition else b";"),"Function terminator")
    check(len(chunk)>=5 and chunk[1][2]==64 and chunk[2][3]==b"(","Unsupported function header")
    check(chunk[1][:2]==(name,line),"Split signature")
    return chunk[1][3].decode("ascii"),"definition" if definition else "prototype",name,line


def parse(candidate,files,t,kinds,wrapper=None):
    advance = lru_cache(120000)(Grammar(t).advance)
    states = {(0,)}
    hist,counts,sizes = Counter(),Counter(),Counter()
    includes,entries,chunk = [],[],[]
    for name,line,r,w in tokens(candidate,files,t,includes,hist,wrapper):
        options = alternatives(r,w,kinds)
        future,outcomes = set(),set()
        for stack in states:
            for a in options:
                result = advance(stack,a)
                if result is not None:
                    dest,events = result
                    future.add(dest)
                    outcomes.add(events)
        check(future,"No viable parse at "+name+":"+str(line))
        check(len(outcomes)==1,"Ambiguous top-level reductions")
        check(len(future)<=128,"Parser branch cap reached")
        events, = outcomes
        if events:
            check(events in ((4,),(7,),(99,8),(102,8)),"Unexpected reduction chain")
            counts.update(events)
            if events[0]==4:
                check(len(chunk)==2 and chunk[0][2]==54 and chunk[1][2]==70,
                      "Directive boundary mismatch")
            elif events[-1]==8:
                entries.append(declaration(chunk,events[0]==102))
            chunk = []
        if r!=-1:
            chunk.append((name,line,r,w))
        states = future
        sizes[len(states)] += 1
    check(states=={()} and not chunk,"Incomplete parse")
    check(len(includes)==counts[4],"Unconfirmed includes")
    return tuple(entries),tuple(includes),counts,sizes,hist


def audit(exe,reference,latest,root,index,wells):
    t,kinds,hits = native(exe,reference,latest)
    rank_evidence(exe,reference,latest)
    sources = load_sources(root,index,wells)
    entries,includes,counts,sizes,hist = parse(*sources,t,kinds)
    independent = inventory(*sources)
    check(includes==independent.includes,"Library traversal changed")
    check(entries==tuple((d.name,d.kind,d.source,d.line) for d in independent.declarations),
          "Function order or location differs from signature scan")
    queue = tuple(n for n,kind,_,_ in entries if kind=="definition")
    check(len(set(queue))==len(queue)==4605 and counts=={4:167,7:3951,8:6648,99:2043,102:4605},
          "Unexpected reduction counts")
    positions = {n:i for i,n in enumerate(queue)}
    callbacks = tuple(positions[n] for n in independent.callbacks)
    return dict(reference=98348,target=98858,reference_window_bytes=sum(b-a for a,b,_ in WINDOWS),
                tables_bytes=sum(calcsize(f"<{n}{k}") for a,n,k in TABLES.values()),
                tables_sha256=TABLE_SHA,candidate_sites={k:hex(v) for k,v in sorted(hits.items())},
                initial_scanner_state=0,identifier_choices=list(IDENTIFIERS),
                shifted_tokens=sum(sizes.values())-1,frontier_sizes_including_eof=dict(sizes),
                reductions=dict(counts),unique_includes=sum(fresh for *_,fresh in includes),
                comments=hist[0],whitespace=hist[89],identifiers=hist[64],
                declaration_trace_sha256=fingerprint(entries),include_trace_sha256=fingerprint(includes),
                definition_order_sha256=fingerprint(queue),direct_callbacks=len(callbacks),
                callback_definition_ordinals_sha256=fingerprint(callbacks),
                semantic_actions_executed=False,target_instruction_proof=False,
                verified_ten_indices=0,verified_sync=0,complete_inputs_added=0)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("exe","reference","latest","root","index","wells"):
        cli.add_argument(key,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),indent=2,sort_keys=True))
