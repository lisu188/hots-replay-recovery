"""Audit Galaxy native signatures against the adapted map and its pinned libraries."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import re
from struct import unpack,unpack_from

from command_creator_98858 import locate, structure
from dispatch_layout_98858 import LATEST, TEXT
from galaxy_callables_98858 import fingerprint, inventory
from galaxy_parser_98858 import tables, tokens
from lift_protocol_98785 import OLD_PE, Image, pinned
from literal_inputs_98785 import check, digest
from sound_live_globals_98858 import load_sources
from verify_dispatch_group_native import TEXT_RVA

WINDOWS = (
    (0x229f30,0x229f91,"aad69c86fb3e79a665e426c026f288c2cfbc597a4de4baf934c73a680e26ae89"),
    (0x235d64,0x235d82,"27fb3fcc1c6a88a19e0b320a560e06adc33d94f4b12d14213564bcb29ca81ea5"),
    (0x235ec7,0x235eea,"e5e0990ba735d682c5ffbc0167c987ec22a69583898882a24052ac9913c4f04f"),
    (0x23650f,0x23658c,"1f406e665bfd65a8d956a0ba19194ca59ec86bae9a2d934e33de2b5b9c47e3aa"),
    (0x1ffa991,0x1ffa9b7,"66772d70e2385526035985afe129bc5d833c7a1b302a51aeb18f52456c7968e4"),
    (0x200e0a0,0x200e0d2,"da85d370a456d86f210c9e524daa702398504e85cbbc87ef157249d912f99116"),
    (0x200e0e0,0x200e11a,"adec964107ed27d94bcde91dde17dc0e347c023b99ddd55d210eb6bd14f862f8"),
    (0x200e120,0x200e162,"c7a3971ea635f98c184af866c8b670797e3f5eb41eb842cc589133b836ce1685"),
    (0x200e170,0x200e1ba,"fe37d1fdf070ee74800c849278e544cdd7ff9e98cad99b679f9bede3408bb2d8"),
    (0x200e1c0,0x200e212,"2d2b0d6680d8c0c2061e82b4f9a9f3241aa0585236f3c5217ac3b1638cee2179"),
    (0x200e220,0x200e27a,"f5525b67363c248cc3c25a8cc12acae772f5e598b86edc341415d9bd0bb70cd6"),
    (0x200e280,0x200e2e2,"ede441992fbb35bf140fb6330c38ca473ac7138cb3a9bbfc98bfe9ecf85cbf49"),
    (0x200e2f0,0x200e35a,"bb9b6fa3617a798a8d92b6bc24db97e59212c527a318074b6239922ee3fcf2da"),
    (0x200e360,0x200e3da,"b87252fa29e5ea7e42bfd2b64facbb123828bef9d18f013240725ba6019ad756"),
    (0x200e3e0,0x200e46d,"b62ad82d13ee965f596d7cda0d36825f454107a1b57b9d626d1b1f827c2db550"),
    (0x200e470,0x200e508,"ee284411f53a3ad8de40ab9438786c1480537216deb87a6bc08e555785c143ea"),
)
START,END = 0x229f30,0x23bbed
HELPERS = (0x200e0a0,0x200e0a0,0x200e0e0,0x200e120,0x200e170,0x200e1c0,0x200e220,
           0x200e280,0x200e2f0,None,0x200e360,None,0x200e3e0,0x200e470)
COUNT = 2016
REGISTRY_SHA = "1ca553d61303639ac335e2db001b3cbfdec8fe4e26761b56d82845c19ce621d4"
JUMP_SHA = "0b3a513b4ab3b5cf26f238391e7339e2409735785806fa604b34e249fa75ad76"


def registrations(raw):
    """Read the entire straight-line initializer. Each call consumes a fresh argument set."""
    check(raw.startswith(bytes.fromhex("4881ec98000000"))
          and raw.endswith(bytes.fromhex("4881c498000000c3")),"Initializer frame")
    fields,results = {},[]
    pos,stop = 7,len(raw)-8
    while pos<stop:
        op = raw[pos:pos+8]
        if op[0]==0xe8:
            fn = START+pos+5+unpack_from("<i",op,1)[0]
            count = fields.get("arity")
            check(count is not None and count<len(HELPERS) and HELPERS[count]==fn,"Signature helper")
            check(fields.keys()=={"literal","descriptor","arity","result",*range(max(1,count))},
                  "Incomplete signature fields")
            check(fields["descriptor"]==0x4120b50+24*len(results),"Noncontiguous descriptor")
            check(count or fields[0]==ord("-"),"Zero-argument placeholder")
            results.append((fields["literal"],chr(fields["result"]),
                            "".join(chr(fields[i]) for i in range(count))))
            fields.clear()
            pos += 5
            continue
        if op[:3] in (b"\x48\x8d\x15",b"\x48\x8d\x0d"):
            field = "literal" if op[2]==0x15 else "descriptor"
            value = START+pos+7+unpack_from("<i",op,3)[0]
            pos += 7
        elif op[:2] in (b"\x41\xb0",b"\x41\xb1"):
            field = "arity" if op[1]==0xb0 else "result"
            value = op[2]
            pos += 3
        elif op[:3]==b"\x45\x33\xc0":
            field,value = "arity",0
            pos += 3
        elif op[:3] in (b"\xc6\x44\x24",b"\xc6\x84\x24"):
            wide = op[1]==0x84
            slot = unpack_from("<I",op,3)[0] if wide else op[3]
            check(32<=slot<=128 and slot%8==0,"Unknown stack argument")
            field,value = (slot-32)//8,op[7 if wide else 4]
            pos += 8 if wide else 5
        else:
            raise ValueError(f"Unknown registration instruction at {START+pos:x}")
        check(field not in fields,"Repeated descriptor argument")
        fields[field] = value
    check(pos==stop and not fields,"Incomplete initialization")
    return results


def call_arities(stream,external):
    prior = None
    depth = []
    calls = Counter()
    for _,_,rule,w in stream:
        if w==b"(":
            # Opening nested parentheses count as content in the outer expression.
            if depth:
                depth[-1][2] = True
            depth.append([prior,0,False])
        elif w==b")":
            name,commas,body = depth.pop()
            if name in external:
                calls[name,commas+int(body)] += 1
        elif depth:
            if w==b",":
                depth[-1][1] += 1
            else:
                depth[-1][2] = True
        prior = w.decode("ascii") if rule==64 else None
    if depth:
        raise ValueError("unclosed argument list")
    return calls

def native(exe,reference,latest):
    old,new = Image(pinned(exe,OLD_PE)),Image(pinned(latest,LATEST))
    text = pinned(reference,TEXT)

    def read(a,n):
        return text[a-TEXT_RVA:a-TEXT_RVA+n]

    for a,b,h in WINDOWS:
        check(digest(read(a,b-a))==h,"Native signature window changed at "+hex(a))
    raw = read(START,END-START)
    check(digest(raw)==REGISTRY_SHA,"Registration stream changed")
    records = registrations(raw)
    check(len(records)==COUNT,"Different registration count")
    jumps = read(0x200accc,4*COUNT)
    check(digest(jumps)==JUMP_SHA,"Native dispatch table changed")
    targets = unpack(f"<{COUNT}I",jumps)
    check(len(set(targets))==COUNT and min(targets)==0x1ffa9b7 and max(targets)==0x20098f1,
          "Native dispatch range")
    sites = dict(initializer=START,dispatch=0x1ffa991)
    hits = locate(structure(exe,OLD_PE,0),structure(latest,LATEST,0x3000),sites)
    shifts = Counter()
    signatures = []
    for idx,(rva,ret,args) in enumerate(records):
        literal = old.read(rva,96).split(b"\0",1)[0]
        check(re.fullmatch(rb"[A-Za-z_][A-Za-z0-9_]{0,94}",literal),"Invalid external name")
        # These are observed string locations only. A 98858 call edge is not implied.
        shift = (0x2dc0 if idx in (223,224,380,382,383,384,390,392,394,1249,1461)
                 else 0x2f90 if idx==1054 else 0x3000)
        check(new.read(rva+shift,len(literal)+1)==literal+b"\0","Missing name at index "+str(idx))
        shifts[hex(shift)] += 1
        signatures.append((literal.decode("ascii"),ret,args))
    check(len({n for n,_,_ in signatures})==COUNT,"Nonunique native name")
    check(fingerprint(signatures)=="72d8008431925068a8b5a2f28afb63217a3ab5dca04f422c7d5b27c26f1b92ce",
          "Changed signature set")
    check(tables(old)==tables(new,0x3000),"Lexer data changed")
    return signatures,targets,hits,shifts,tables(old)


def audit(exe,reference,latest,root,index,wells):
    signatures,jumps,hits,shifts,t = native(exe,reference,latest)
    sources = load_sources(root,index,wells)
    inv = inventory(*sources)
    ids = {n:i for i,(n,_,_) in enumerate(signatures)}
    check(not ({d.name for d in inv.definitions} & ids.keys()),"Conflicting script function")
    check(inv.external_calls.keys()<=ids.keys(),"Unregistered name")
    calls = call_arities(tokens(*sources,t,[],Counter()),ids)
    check({n:count for (n,k),count in calls.items()}==inv.external_calls,
          "Different call counts")
    for (n,arity),count in calls.items():
        check(len(signatures[ids[n]][2])==arity,"Argument count mismatch for "+n)
    check(len(calls)==866 and sum(calls.values())==30790,"Call population")
    features = ("TimerCreate","TriggerCreate","TriggerAddEventTimeElapsed","TriggerExecute",
                "TriggerEnable","TriggerDestroy","TriggerAddEventMapInit","UnitCreate")
    selected = {}
    for n in features:
        if n in inv.external_calls:
            i = ids[n]
            _,ret,args = signatures[i]
            selected[n] = dict(reference_index=i,case_rva=hex(jumps[i]),return_code=ret,
                               parameters=args,calls=inv.external_calls[n])
    return dict(reference=98348,target=98858,registrations=len(signatures),unique_dispatch=len(set(jumps)),
                constructor_bytes=END-START,constructor_sha256=REGISTRY_SHA,
                dispatch_table_sha256=JUMP_SHA,reference_signature_sha256=fingerprint(signatures),
                candidate_sites={n:hex(v) for n,v in sorted(hits.items())},
                literal_rva_shifts=shifts,arity_counts=Counter(len(a) for _,_,a in signatures),
                external_names=len(calls),call_sites=sum(calls.values()),examples=selected,
                ordinal_arity_counts_sha256=fingerprint(sorted((ids[n],k,c) for (n,k),c in calls.items())),
                collisions_with_script_definitions=0,argument_types_checked=False,
                target_instruction_proof=False,verified_callback_indices=0,verified_sync=0,
                complete_inputs_added=0)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("exe","reference","latest","root","index","wells"):
        cli.add_argument(key,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),indent=2,sort_keys=True))
