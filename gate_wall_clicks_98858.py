"""Rebuild original Dragon Shire gate and wall click attempts on the 98858 well map."""
import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from click_controls_98858 import BUILD, ROOT, LIBS, catalog_files
from encoders import encode_game_events
from hero_camera_lifetimes import timers
from literal_inputs_98785 import check, digest, native_row, pinned
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from target_clicks_98858 import map_binding
from unit_click_inputs import ID, generate as historical_clicks, clicks

BASE="e6a87dd955103410f78303729ef589bce7919e2d8cfa95544e8a177a17ae451a"
CONTROLS={
    "2b50eb34c9c090401330c699a3a89662bcc24eaab3e10c33a95dd56e04936172":1195277,
    "dab7290da3e39a7e74b8ff5a356ddcaba81b7f77863911afb440a9b909a9489e":1750066,
}
TYPES={"TownGateL3VerticalRightVisionBlocked","TownGateL3BRULTRVisionBlocked","TownWallRadial4L2","TownWallRadial18L3"}


def witness(path):
    p=target_protocol()
    key=digest(path.read_bytes())
    pinned(path,CONTROLS[key],key)
    with closing(MPQArchive(path)) as arc:
        h=p.decode_replay_header(arc.header["user_data_header"]["content"])
        check([h["m_version"]["m_build"],h["m_version"]["m_baseBuild"],h["m_dataBuildNum"]]==[BUILD]*3 and
              h["m_ngdpRootKey"]["m_data"].hex()==ROOT,"different native root")
        raw=read_member(arc,"replay.game.events")
        tr=timeline(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    counts=Counter()
    for _,previous,r,frame in clicks(p,raw):
        state=at(tr.get(divmod(r["m_unitTag"],1<<22),()),r["_gameloop"])
        if state and state[0]<r["_gameloop"] and state[3] and state[1] in TYPES:
            check(native_encode([native_row(r,previous,p)])==frame,"native click bytes")
            counts[state[1]]+=1
    return key,counts


def run(source,gate,wells,curve,catalogs,baseline,output,controls):
    p=target_protocol(); files=catalog_files(catalogs); mechanics=files[LIBS+"/mapmechanicslib.galaxy"]
    binding=map_binding(gate,wells,mechanics,curve,timers(files[LIBS+"/heroeslib.galaxy"],files[LIBS+"/gamelib.galaxy"]))
    native=dict(witness(path) for path in controls)
    check(set(native)==set(CONTROLS) and len(controls)==len(native) and set().union(*native.values())==TYPES,"missing native control")
    base=json.loads(pinned(baseline,368371,BASE))
    prior={r[0] for r in base}
    check(len(base)==len(prior)==22368,"wrong previous coverage")
    inputs,_,old=historical_clicks(source,gate,mechanics,curve)
    with closing(MPQArchive(source)) as arc:
        states=timeline(load_protocol(41810).decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    items=[]; index=[]; names=Counter()
    for i,r in inputs.items():
        t=r["_gameloop"]
        life=at(states[divmod(r["m_unitTag"],1<<22)],t)
        if life[1] not in TYPES:continue
        check(life[0]<t and life[3] and i not in prior and r["_eventid"]==ID,"source lifetime or overlap")
        items.append(strip(r));index.append([i,t,ID]);names[life[1]]+=1
    check(len(inputs)==1702 and old["source"]["frames"]==2756 and set(names)==TYPES and not output.exists(),"coverage or destination")
    wire=encode_game_events(items,p)
    frames=[native_row(r,items[j-1]["_gameloop"] if j else 0,p) for j,r in enumerate(items)]
    check(native_encode(frames)==wire and [f.event for f in iter_game_events(wire)]==frames and
          [strip(r) for r in p.decode_replay_game_events(wire)]==items,"target click codec")
    ledger=json.dumps(index,separators=(",",":")).encode()
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"inputs";stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(ledger)
        stage.rename(output)
    return dict(build=BUILD,root=ROOT,map_sha256=binding["map_sha256"],source_clicks=2756,baseline=22368,
                baseline_ledger_sha256=BASE,typed_physical_clicks=native,added_types=names,count=len(items),
                game_bytes=len(wire),game_sha256=digest(wire),ledger_bytes=len(ledger),ledger_sha256=digest(ledger),
                overlap=0,sync_added=0)

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("source","gate","wells","curve","catalogs","baseline","output","report"):cli.add_argument(key,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    args=vars(cli.parse_args());report=args.pop("report")
    report.write_bytes((json.dumps(run(**args),indent=2)+"\n").encode())
