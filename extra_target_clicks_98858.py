"""Extend the pinned TEN click stream using an independently recorded target-build match."""
import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from click_controls_98858 import BUILD, ROOT, LIBS, catalog_files
from encoders import encode_game_events as named_encode
from hero_camera_lifetimes import timers
from literal_inputs_98785 import check, digest, native_row, pinned
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_unit_tags import components
from target_clicks_98785 import current_case
from target_clicks_98858 import map_binding
from unit_click_inputs import ID, generate as historical_clicks

REPLAY="d7f881b8a8970faa9db1564af454470bf960e08a0f5739c32b4e6c19722b743c"
BASE="24b7611fa725dba2ea66e3416b25dc4f88ed49e2cc37f7d836d3a611f377afb1"
LEDGER="bb87275aa957e93c7448ca30063980552185e803b0287b2b98541bb0b019bd89"


def generate(source,gate,wells,curve,catalogs,baseline,replay,output):
    p=target_protocol()
    files=catalog_files(catalogs)
    mechanics=files[LIBS+"/mapmechanicslib.galaxy"]
    stock_curve=timers(files[LIBS+"/heroeslib.galaxy"],files[LIBS+"/gamelib.galaxy"])
    binding=map_binding(gate,wells,mechanics,curve,stock_curve)
    pinned(replay,933681,REPLAY)
    with closing(MPQArchive(replay)) as arc:
        header=p.decode_replay_header(arc.header["user_data_header"]["content"])
        check(header["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Wrong native root")
    current,units=current_case((replay,REPLAY,933681,None,mechanics,stock_curve),BUILD)
    archived=pinned(baseline/"game-inputs.private.bin",10529,BASE)
    ordinals=(baseline/"ordinals.private.json").read_bytes()
    check(digest(ordinals)==LEDGER,"Different base ledger")
    old={}
    for (i,t,k),frame in zip(json.loads(ordinals),p.decode_replay_game_events(archived),strict=True):
        check(i not in old and (t,k)==(frame["_gameloop"],frame["_eventid"]) and k==ID,"Corrupt parent projection")
        old[i]=strip(frame)
    check(len(old)==1494,"Different parent count")
    candidates,_,physical=historical_clicks(source,gate,mechanics,curve)
    check(len(candidates)==1702 and old.keys()<=candidates.keys(),"Different historical candidates")
    with closing(MPQArchive(source)) as arc:
        source_rows=load_protocol(41810).decode_replay_tracker_events(read_member(arc,"replay.tracker.events"))
        changes=timeline(source_rows)
    selected={}
    added,remaining=Counter(),Counter()
    for i,r in candidates.items():
        if i in old:
            check(old[i]==strip(r),"Earlier projected click changed")
            continue
        tick=r["_gameloop"]
        life=at(changes[components(r["m_unitTag"],22)],tick)
        check(life and life[0]<tick and life[3],"Unbound TEN lifetime")
        name=life[1]
        if (units[name] and (not name.startswith("Hero") or
                current["exact_ordinary_lives"].get(name) and not current["different_ordinary_lives"].get(name))):
            selected[i]=r
            added[name]+=1
        else:
            remaining[name]+=1
    check(added["HeroTyrande"]==70 and not selected.keys()&old.keys() and
          sum(remaining.values())+len(old)+len(selected)==1702,"Incomplete crosswalk")
    rows=list(selected.values())
    native=[native_row(row,rows[j-1]["_gameloop"] if j else 0,p) for j,row in enumerate(rows)]
    wire=named_encode(rows,p)
    check(wire==native_encode(native) and [r.event for r in iter_game_events(wire)]==native and
          [strip(r) for r in p.decode_replay_game_events(wire)]==[strip(r) for r in rows],"Frame encoding differs")
    ledger=json.dumps([[i,r["_gameloop"],r["_eventid"]] for i,r in selected.items()],separators=(",",":")).encode()
    check(not output.exists(),"Use a fresh private destination")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(ledger)
        stage.rename(output)
    return dict(build=BUILD,root=ROOT,source_sha256=SOURCE,map=binding,baseline_sha256=BASE,
                baseline_ledger_sha256=LEDGER,control=current,added_type_prior_live_clicks={u:units[u] for u in added},
                source_clicks=physical["source"]["frames"],source_candidates=len(candidates),prior_accepted=len(old),
                added=len(rows),added_by_type=added,accepted_total=len(rows)+len(old),remaining_by_type=remaining,
                overlap=0,bytes=len(wire),wire_sha256=digest(wire),ledger_sha256=digest(ledger),
                conditional_assumptions=["TEN opening allocation","TEN placement lifetimes and modeled ordinary hero life histories"])


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("source","gate","wells","curve","catalogs","baseline","replay","output"):
        cli.add_argument(key,type=Path)
    cli.add_argument("--report",type=Path,required=True)
    a=cli.parse_args()
    report=generate(a.source,a.gate,a.wells,a.curve,a.catalogs,a.baseline,a.replay,a.output)
    a.report.write_bytes((json.dumps(report,indent=2)+"\n").encode())
