"""Verify physical click frames, unit life histories and counted opening births on 98858."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from hashlib import md5
import json
from pathlib import Path

from hero_camera_lifetimes import timers
from literal_inputs_98785 import check, digest, pinned
from mpq_reader import MPQArchive
from native_controls_98858 import BUILD, ROOT, EXPECTED
from opening_birth_wire import target_protocol
from opening_inputs_98858 import KAEL
from target_clicks_98785 import current_case

STOCK = "f557190f8aaab160789272ce086b8b69d6a8037b152de150332603dae3dc098f"
LIBS = "mods/heroesdata.stormmod/base.stormdata/triggerlibs"
CONTROLS = {**EXPECTED,KAEL:1246978}


def catalog_files(directory):
    manifest=json.loads((directory/"members.json").read_bytes())
    check(manifest["version"]=="2.57.1.98858" and manifest["root_md5"]==ROOT,"Unexpected CASC root")
    files={}
    for r in manifest["members"]:
        name=r["casc_path"]
        path=directory/"members.private"/name
        data=pinned(path,r["bytes"],r["sha256"])
        check(name not in files and md5(data).hexdigest()==r["casc_content_md5"],"CASC member differs")
        files[name]=path
    return files


def analyze(catalogs,stock,paths):
    files=catalog_files(catalogs)
    mechanics=files[LIBS+"/mapmechanicslib.galaxy"]
    curve=timers(files[LIBS+"/heroeslib.galaxy"],files[LIBS+"/gamelib.galaxy"])
    p=target_protocol()
    results={}
    sums=Counter()
    for path in paths:
        identity=digest(path.read_bytes())
        check(identity in CONTROLS and identity not in results,"Unknown or repeated recording")
        with closing(MPQArchive(path)) as arc:
            h=p.decode_replay_header(arc.header["user_data_header"]["content"])
        check(h["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Wrong native root")
        r,units=current_case((path,identity,CONTROLS[identity],stock,mechanics,curve),BUILD,EXPECTED)
        r["strict_prior_live_clicks_by_type"]=dict(sorted(units.items()))
        results[identity]=r
        sums.update(units)
    check(results.keys()==CONTROLS.keys(),"Incomplete native cohort")
    return dict(build=BUILD,root=ROOT,controls=[results[k] for k in sorted(results)],
                prior_live_by_type=dict(sorted(sums.items())))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("catalogs",type=Path)
    cli.add_argument("stock",type=Path)
    cli.add_argument("replays",nargs=6,type=Path)
    cli.add_argument("--report",type=Path,required=True)
    a=cli.parse_args()
    a.report.write_bytes((json.dumps(analyze(a.catalogs,a.stock,a.replays),indent=2)+"\n").encode())
