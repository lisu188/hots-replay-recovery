"""Account for original setup fields and target-only fields without emitting their private contents."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import re

from bounded_point_sequences_98858 import EXPECTED, EXTRA
from literal_inputs_98785 import SOURCE, check
from mod_word_98858 import ROOTS
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from project_resource_setup_98785 import render
from protocol_loader import load_protocol
from validate_point_sequences_98858 import CONTROLS


def flatten(value, path=""):
    if isinstance(value,dict):
        for key,child in value.items():
            yield from flatten(child,path+"."+key)
    elif isinstance(value,list):
        yield path+"#length",len(value)
        for i,child in enumerate(value):
            yield from flatten(child,f"{path}[{i}]")
    else:
        yield path,value


def kind(path):
    return re.sub(r"\[\d+\]","[]",path).removeprefix(".m_syncLobbyState.")


def slots(doc):
    return doc["m_syncLobbyState"]["m_gameDescription"]["m_slotDescriptions"]


def compare(original, setup, controls):
    check(sha256(original.read_bytes()).hexdigest()==SOURCE,"TEN fingerprint differs")
    raw = setup.read_bytes()
    check(sha256(raw).hexdigest()=="4e63e4e1ababb24c5d36a052102f2f383f23ba932c7c0d9bbe979afd23a850b7",
          "Different custom setup projection")
    parts = json.loads(raw)
    with closing(MPQArchive(original)) as arc:
        historical = load_protocol(41810).decode_replay_initdata(read_member(arc,"replay.initData"))
    target = target_protocol()
    projected = target.decode_replay_initdata(render(parts,0))
    left = dict(flatten(historical))
    right = dict(flatten(projected))
    mod_key = ".m_syncLobbyState.m_gameDescription.m_modFileSyncChecksum"
    for word in [0xffffffff]+[1<<i for i in range(32)]:
        test = dict(flatten(target.decode_replay_initdata(render(parts,word))))
        check(test.pop(mod_key)==word and test=={k:v for k,v in right.items() if k!=mod_key},
              "Changing the undetermined checksum also changes another field")
    groups,adopted,removed = defaultdict(Counter),defaultdict(Counter),defaultdict(Counter)
    for path in sorted(left.keys()|right.keys()):
        group = kind(path)
        if path==mod_key:
            groups[group]["unresolved_mod_checksum"] += 1
        elif path not in left:
            groups[group]["introduced"] += 1
            adopted[group]["nonempty" if right[path] else "empty_or_zero"] += 1
        elif path not in right:
            groups[group]["removed"] += 1
            removed[group]["nonempty" if left[path] else "empty_or_zero"] += 1
        elif left[path]==right[path]:
            groups[group]["equal"] += 1
        else:
            groups[group]["different"] += 1
    expected_masks = []
    for old,new in zip(slots(historical),slots(projected),strict=True):
        ow,ov = old["m_allowedControls"]
        nw,nv = new["m_allowedControls"]
        check((ow,nw)==(255,10) and ov>>(ow-nw)==nv,"Projected control mask differs from original prefix")
        expected_masks.append((nw,nv))
    paths = {sha256(p.read_bytes()).hexdigest():p for p in controls}
    check(len(paths)==len(controls)==17 and set(paths)==set(EXPECTED)|EXTRA|CONTROLS,"Incorrect controls")
    mode_key = "m_ammId"
    control_counts, control_slots = Counter(),Counter()
    observations = []
    for key,path in sorted(paths.items()):
        with closing(MPQArchive(path)) as arc:
            header=target.decode_replay_header(arc.header["user_data_header"]["content"])
            version=header["m_version"]
            check((version["m_build"],version["m_baseBuild"],header["m_dataBuildNum"])==(98858,)*3 and
                  header["m_ngdpRootKey"]["m_data"].hex()==ROOTS[98858],"Wrong build or content root")
            data=target.decode_replay_initdata(read_member(arc,"replay.initData"))
        options = data["m_syncLobbyState"]["m_gameDescription"]["m_gameOptions"]
        actual = [r["m_allowedControls"] for r in slots(data)]
        control_counts["identical_complete_mask_list"] += actual==expected_masks
        control_counts["same_multiset"] += Counter(actual)==Counter(expected_masks)
        control_slots.update(actual)
        observations.append(dict(sha256=key,amm=options["m_amm"],amm_id=options[mode_key],
                                 slots=len(actual),exact_mask_list=actual==expected_masks))
    return dict(build=98858,source=SOURCE,counts=dict(sum(groups.values(),Counter())),
                field_groups={k:dict(v) for k,v in sorted(groups.items())},introduced_values=dict(adopted),
                removed_values=dict(removed),tested_nonzero_checksums=33,control_mask_matches=dict(control_counts),
                mask_forms=[dict(bits=w,mask=v,count=n) for (w,v),n in sorted(control_slots.items())],
                original_amm=historical["m_syncLobbyState"]["m_gameDescription"]["m_gameOptions"]["m_amm"],
                projected_amm_id=projected["m_syncLobbyState"]["m_gameDescription"]["m_gameOptions"][mode_key],
                controls=observations)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("original","setup","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    a=cli.parse_args()
    result=compare(a.original,a.setup,a.controls)
    with a.output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2)
        out.write("\n")
    print(json.dumps({k:result[k] for k in ("counts","control_mask_matches","mask_forms","original_amm","projected_amm_id")}))
