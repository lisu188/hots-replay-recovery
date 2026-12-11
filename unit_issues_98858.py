"""Rebuild independent source-bound unit target commands for the 98858 TEN well-map candidate."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from click_controls_98858 import BUILD, ROOT, LIBS, catalog_files
from encoders import encode_game_events as named_encode
from extra_target_clicks_98858 import REPLAY
from hero_camera_lifetimes import timers
from literal_inputs_98785 import check, digest, native_row
from mpq_reader import MPQArchive
from native_controls_98858 import EXPECTED
from native_game_events import encode_game_events as native_encode,iter_game_events
from opening_birth_wire import target_protocol
from ping_controls_98858 import REFERENCES
from point_sessions_98785 import strip
from predict_camp_captures import SOURCE
from target_clicks_98858 import map_binding as wells_binding
from unit_issues_98785 import IMPLICIT,gather,map_binding,project,references
from well_resources_98785 import WELLS

EXTRA={
    "a89abbacc66e7e3af95b221e0c728c8270a22b2ed93cba7e1675ae86c5a4f621":987803,
    "7419ed4915d7e5212383239721923fa31be2bd9f9f5f2d8904642ed4a66017c5":1059900,
    "ba284ffc26a961d55723e67302a040b04c8d776bc81de4639538a58e64edfb36":907876,
    "98186e9a3511794a9b9ee2f1e85451ab160b7be1f5389a7672bdfdd4ded5c1b5":1327267,
    "0a6580361c326ab91001e221d2ca1ce94ef36ed5d9136bcf8ec261c73bf183e2":939784,
    "dc3d6545812d8566745026d8e4fa8474d20d77b2c6735afdcd2fa1a7d92fffb4":1086747,
    "111471de14fec653217a19f7e985324ff4948f4cfc249b440fd81bbcafb9f99f":1156659,
    "23094c5a9e42b543758cef251aa732b3d718852c8c3270af1502bd891f162447":974659,
}
PINS={**REFERENCES,**EXTRA}


def scan(case):
    p=target_protocol()
    path,h,size,stock=case
    with closing(MPQArchive(path)) as arc:
        header=p.decode_replay_header(arc.header["user_data_header"]["content"])
        check(header["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Wrong native root")
    return gather(path,h,size,BUILD,stock,target_build=BUILD,dragon_controls=EXPECTED)


def generate(source,gate,wells,curve,catalogs,stock,baseline,paths,output):
    files=catalog_files(catalogs)
    mechanics=files[LIBS+"/mapmechanicslib.galaxy"]
    curves=timers(files[LIBS+"/heroeslib.galaxy"],files[LIBS+"/gamelib.galaxy"])
    binding=wells_binding(gate,wells,mechanics,curve,curves)
    abathur,=[v for k,v in files.items() if k.endswith("/abathurdata.xml")]
    current_geometry=map_binding(gate,wells,abathur,package=(2240899,WELLS),identical_unit_data=False)
    refs={}
    for path in paths:
        h=digest(path.read_bytes())
        check(h in PINS and h not in refs,"Wrong or repeated control")
        refs[h]=(path,h,PINS[h],stock)
    check(refs.keys()==PINS.keys(),"Missing reference")
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=list(pool.map(scan,[refs[h] for h in sorted(refs)]))
    links,counts,spells=references(cases,heldout=REPLAY,allow_missing_spell=True)
    admitted,details,source_stats=project(source,gate,mechanics,curve,links,cases)
    old_ledger=baseline.read_bytes()
    check(digest(old_ledger)=="9502352a3c6fda64899c75cbb121773c2cc00f08c5c4cee21d65cac7429b47ba",
          "Different comparison projection")
    used={i for i,t,k in json.loads(old_ledger)}
    before=len(admitted)
    overlap=sorted(used & admitted.keys())
    added={i:r for i,r in admitted.items() if i not in used}
    rows=list(added.values())
    p=target_protocol()
    native=[native_row(r,rows[j-1]["_gameloop"] if j else 0,p) for j,r in enumerate(rows)]
    wire=named_encode(rows,p)
    check(len(added)==before-len(overlap) and rows and native_encode(native)==wire and
          [f.event for f in iter_game_events(wire)]==native and [strip(r) for r in p.decode_replay_game_events(wire)]
          ==[strip(r) for r in rows],"Additive stream differs")
    ordinals=json.dumps([[i,r["_gameloop"],r["_eventid"]] for i,r in added.items()],separators=(",",":")).encode()
    evidence=[entry for entry in details if entry["ordinal"] in added]
    check(len(evidence)==len(added) and all(added[r["ordinal"]]==r["event"] for r in evidence),"Wrong source ledger")
    type_counts=Counter((d["kind"],d["unit"]) for d in evidence)
    type_refs={}
    for (_kind,name) in type_counts:
        signature=(name,links[name],IMPLICIT[1],111,0,True)
        type_refs[name]=dict(type_link=links[name],matched_implicit_issues=sum(c["signatures"][signature] for c in cases),
                             distinct_issue_replays=sum(c["signatures"][signature]>0 for c in cases),
                             native_link_reference=counts[name], independent_heldout_recordings=0)
    for held in cases:
        training=[c for c in cases if c["sha"]!=held["sha"]]
        predicted,_,_=references(training,heldout=training[0]["sha"],allow_missing_spell=True)
        for name,stats in type_refs.items():
            label=predicted.get(name)
            if label is not None and held["signatures"][(name,label,IMPLICIT[1],111,0,True)]:
                check(label==stats["type_link"],"Held-out type link differs")
                stats["independent_heldout_recordings"]+=1
    check(not output.exists(),"Use a fresh destination")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(ordinals)
        (stage/"additions.private.json").write_bytes(json.dumps(evidence,separators=(",",":")).encode())
        stage.rename(output)
    return dict(build=BUILD,root=ROOT,source_sha256=SOURCE,map=binding,physical_geometry=current_geometry,
                controls=sorted(refs),confirmed_source_snapshot_types=type_refs,physical_symbiote_matches=spells,
                source=source_stats,comparison_ledger_sha256=digest(old_ledger),base_ordinals=len(used),
                admissible=before,already_present=overlap,additional_ordinals=len(added),
                additions_by_class_and_target={f"{kind}/{name}":n for (kind,name),n in sorted(type_counts.items())},
                bytes=len(wire),wire_sha256=digest(wire),ledger_sha256=digest(ordinals),target_sync_verified=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","curve","catalogs","stock","baseline"):
        cli.add_argument(name,type=Path)
    cli.add_argument("replays",nargs=len(PINS),type=Path)
    cli.add_argument("--private-output",type=Path,required=True)
    cli.add_argument("--report",type=Path,required=True)
    a=cli.parse_args()
    receipt=generate(a.source,a.gate,a.wells,a.curve,a.catalogs,a.stock,a.baseline,a.replays,a.private_output)
    a.report.write_bytes((json.dumps(receipt,indent=2)+"\n").encode())
