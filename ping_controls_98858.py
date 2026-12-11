"""Verify physical game-ping shapes, target-unit splits and bounds in actual 98858 matches."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from click_controls_98858 import CONTROLS as FIRST_SIX
from extra_target_clicks_98858 import REPLAY
from literal_inputs_98785 import check, digest
from mpq_reader import MPQArchive
from native_controls_98858 import BUILD, ROOT
from opening_birth_wire import target_protocol
from ping_cue_controls_98785 import measure
from predict_camp_captures import SOURCE

REFERENCES={**FIRST_SIX,REPLAY:933681,
            "dab7290da3e39a7e74b8ff5a356ddcaba81b7f77863911afb440a9b909a9489e":1750066,
            "cf8c4408bdbb199efc8d9e9a7c2275d102af6c1bc5e5f938a7e2e5a689e923e0":1219814}


def verify(case):
    path,h,size,build=case
    if build==BUILD:
        p=target_protocol()
        with closing(MPQArchive(path)) as arc:
            header=p.decode_replay_header(arc.header["user_data_header"]["content"])
        check(header["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Wrong native root")
    return measure((path,h,size,build),BUILD)


def cohort(source,paths):
    cases={}
    for path in paths:
        h=digest(path.read_bytes())
        check(h in REFERENCES and h not in cases,"Unknown or repeated control")
        cases[h]=(path,h,REFERENCES[h],BUILD)
    check(cases.keys()==REFERENCES.keys(),"Missing reference")
    with ProcessPoolExecutor(max_workers=2) as pool:
        return list(pool.map(verify,[(source,SOURCE,635140,41810),*[cases[h] for h in sorted(cases)]]))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    cli.add_argument("controls",nargs=len(REFERENCES),type=Path)
    cli.add_argument("--out",type=Path,required=True)
    a=cli.parse_args()
    a.out.write_bytes((json.dumps(cohort(a.source,a.controls),indent=2)+"\n").encode())
