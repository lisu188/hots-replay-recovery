"""Rebuild TEN's lobby attribute projection using the source and held-out physical layouts."""
import argparse
from collections import defaultdict
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack_from

from battlelobby_attribute_layer import decode_layer
from literal_inputs_98785 import SOURCE, check
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from protocol_loader import load_protocol
from validate_point_sequences_98858 import CONTROLS


def original_values(raw):
    p=load_protocol(41810)
    scopes=p.decode_replay_attributes_events(raw)["scopes"]
    result={}
    for scope,entries in scopes.items():
        for i,assignments in entries.items():
            row,=assignments
            result[row["namespace"],i,scope]=int.from_bytes(row["value"],"big")
    return result


def audit(original, projection, holdouts):
    check(sha256(original.read_bytes()).hexdigest()==SOURCE,"TEN archive differs")
    with closing(MPQArchive(original)) as archive:
        old=original_values(read_member(archive,"replay.attributes.events"))
    paths={sha256(p.read_bytes()).hexdigest():p for p in holdouts}
    check(set(paths)==CONTROLS and len(holdouts)==10,"Different independent target subset")
    layout=None
    expressions=defaultdict(set)
    observed={}
    for key,path in sorted(paths.items()):
        with closing(MPQArchive(path)) as archive:
            data=read_member(archive,"replay.attributes.events")
            layer=decode_layer(read_member(archive,"replay.server.battlelobby"),"observed-11")
        count=int.from_bytes(data[5:9],"little")
        check(len(data)==9+13*count,"Fixed physical layout disagrees")
        current=[unpack_from("<IIB",data,9+13*j) for j in range(count)]
        if layout is None:
            layout=current
        check(layout==current and data[:9]==pack("<BII",0,999,582),"Held-out layout differs")
        observed[key]=[int.from_bytes(data[18+13*j:22+13*j],"little") for j in range(count)]
        for a in layer.attributes:
            expressions[a.namespace,a.identifier].update(a.values)
    new={(999,4043,16):0,(999,4044,16):0x6e6f,(999,4045,16):0,(999,4046,16):0x6e6f}
    new.update({(999,4054,s):0 for s in range(1,11)})
    selected=[(k,old[k]) if k in old else (k,new[k]) for k in layout if k in old or k in new]
    ready=pack("<BII",0,999,len(selected))+b"".join(pack("<IIBI",*k,w) for k,w in selected)
    check(ready==(projection/"qualified-attributes.private.bin").read_bytes(),
          "Original choices and physical layouts did not reproduce the target stream")
    by_key=dict(selected)
    mask=bytearray(b"\xff"*9)
    value=bytearray(pack("<BII",0,999,len(layout)))
    checked=0
    for j,key in enumerate(layout):
        fixed=0xffffffff
        if key in by_key:
            word=by_key[key]
            check(word in expressions[key[:2]],"A source choice is outside a held-out table")
        else:
            choices=expressions[key[:2]]
            union=0
            intersection=0xffffffff
            for candidate in choices:
                union |= candidate
                intersection &= candidate
            fixed=~(union^intersection)&0xffffffff
            word=intersection
            for rows in observed.values():
                check(rows[j]&fixed==word,"Held-out physical word contradicts a fixed bit")
                checked+=1
        mask.extend(b"\xff"*9+fixed.to_bytes(4,"little"))
        value.extend(pack("<IIBI",*key,word))
    check(mask==(projection/"layout-mask.private.bin").read_bytes() and
          value==(projection/"layout-values.private.bin").read_bytes(),"Independent masks differ")
    return dict(source_fields=len(old),projected=len(selected),hidden_fields=len(layout)-len(selected),
                heldout_physical_values_checked=checked,wire_sha256=sha256(ready).hexdigest(),
                known_bits=sum(b.bit_count() for b in mask),total_bits=len(mask)*8)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("original",type=Path)
    cli.add_argument("projection",type=Path)
    cli.add_argument("holdouts",type=Path,nargs="+")
    print(json.dumps(audit(**vars(cli.parse_args()))))
