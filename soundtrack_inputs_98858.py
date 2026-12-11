"""Rebuild TEN's intro-track completion messages from source timing and native 98858 role evidence."""
import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from encoders import encode_game_events
from literal_inputs_98785 import check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames
from sonya_spear_98785 import ROOT_98858, WELL_98858
from soundtrack_done import DRAGON, EVIDENCE, MUSIC, NAME, OLD, STOCK, intro

DATASET = "10501fec572550788bc8c89cd3d5c97de0b327331ea7c295cb2d42ba96f47d13"
CATALOGS = {
    "mods/core.stormmod/base.stormdata/gamedata/soundtrackdata.xml":
        "6a1d9c02750d0085e20485e26c9df29b22bb4543407eb4117638c9add12b8bdd",
    "mods/heroesdata.stormmod/base.stormdata/gamedata/gameuidata.xml":
        "38dac422ff9f52487a1c4ec9ec7ad9189d5fb4bb337a5a06a6623f9d56102ae2",
    "mods/heroesdata.stormmod/base.stormdata/gamedata/soundtrackdata.xml":
        "15b6a50e5f1cf96b2bc4b19999d3f5f51171421f07689d4e64cb2973825126ea",
    "mods/heroesdata.stormmod/base.stormdata/triggerlibs/heroeslib.galaxy":
        "15f0314a1c48a0391e76e22360847e7ef0c91b12a29da15d79453045c175a683",
    "mods/heroesdata.stormmod/base.stormdata/triggerlibs/soundlib.galaxy":
        "d59cddc1401cb067ed269e8c9f86fd0dd0e9ddb9309b0b6b505a643bddeb671e",
}


def verify_catalogs(folder):
    receipt=json.loads((folder/"members.json").read_bytes())
    check(receipt["root_md5"]==ROOT_98858 and receipt["version"]=="2.57.1.98858" and
          {v["casc_path"]:v["sha256"] for v in receipt["members"]}==CATALOGS,"Different current catalogs")
    files={k:(folder/"members.private"/k).read_bytes() for k in CATALOGS}
    check(all(digest(v)==CATALOGS[k] for k,v in files.items()),"Changed catalog bytes")
    core, ui, heroes, heroeslib, soundlib = files.values()
    play = b"libSond_gf_SoundtrackPlayMapIntroSoundtrackForAllPlayers();"
    actions = (b"lv_soundtrack = libCore_gv_mAPMapSoundtrack[0];",
               b"SoundtrackPlay(PlayerGroupAll(), c_soundtrackCategoryMusic, lv_soundtrack,",b"SoundtrackWait(lv_soundtrack);")
    check(heroeslib.count(play)==1 and all(soundlib.count(a)==1 for a in actions) and
          list(map(soundlib.index,actions))==sorted(map(soundlib.index,actions)),"Different intro playback route")
    hero_tree=ET.fromstring(heroes)
    dragon=hero_tree.find(f"CSoundtrack[@id='{DRAGON}']")
    check(dragon.get("parent")=="Music" and dragon.find("CueArray/MasterLayer").get("Sound")==DRAGON and
          dragon.find("Flags[@index='Continuous']").get("value")=="0","Different intro soundtrack")
    names={}
    def add(s):
        if s:names.setdefault(s,len(names))
    for node in ET.fromstring(core).findall("CSoundtrack"):
        add(node.get("id"))
    for node in ET.fromstring(ui).findall("./CGameUI/*"):
        if node.tag in MUSIC:add(node.get("value"))
    for node in hero_tree.findall("CSoundtrack"):
        add(node.get("id"))
        for nxt in node.findall("Next"):
            add(nxt.get("value"))
    return names


def rows(path):
    key=digest(path.read_bytes())
    old=key==SOURCE
    p=load_protocol(41810) if old else target_protocol()
    build=41810 if old else 98858
    with closing(MPQArchive(path)) as arc:
        header=p.decode_replay_header(arc.header["user_data_header"]["content"])
        version=header["m_version"]
        check((version["m_build"],version["m_baseBuild"],header["m_dataBuildNum"])==(build,)*3 and
              (old or header["m_ngdpRootKey"]["m_data"].hex()==ROOT_98858),"Wrong build")
        handles=p.decode_replay_details(read_member(arc,"replay.details"))["m_cacheHandles"]
        lobby=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]
        check(handles==lobby["m_gameDescription"]["m_cacheHandles"],"Different map stack")
        raw=read_member(arc,"replay.game.events")
    material=[]
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        if r["_eventid"]==64:
            check(r["_event"]==NAME and set(k for k in r if not k.startswith("_"))=={"m_soundtrack"} and
                  encode_physical(p,r,prev)==frame and (old or native_encode([native_row(strip(r),prev,p)])==frame),
                  "Physical soundtrack frame differs")
            material.append((i,strip(r),len(frame)))
    check(material,"Missing soundtrack acknowledgement")
    return key,handles[-1][8:].hex(),material


def generate(source,depot,package,catalogs,prior,output,controls):
    check(not output.exists(),"Use a fresh destination")
    pinned(package,2240899,WELL_98858)
    check(intro(package,WELL_98858)==DRAGON,"Different candidate intro")
    with closing(MPQArchive(package)) as arc:
        for path in read_member(arc,"(listfile)").decode().splitlines():
            if path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml"):
                check(all(not x.tag.startswith(("CSoundtrack","CGameUI")) for x in ET.fromstring(read_member(arc,path))),
                      "Candidate overrides a soundtrack or UI declaration")
    ranks=verify_catalogs(catalogs)
    old_report=json.loads(prior.read_bytes())
    check(digest(json.dumps(old_report,sort_keys=True,separators=(",",":")).encode())==EVIDENCE,
          "Different 98348 physical cohort")
    previous={r["map_sha256"]:r for r in old_report["map_roles"] if r["build"]==98348}
    key,m,original=rows(source)
    check(key==SOURCE and m==OLD and intro(depot/m[:2]/m[2:4]/(m+".s2ma"),m)==DRAGON and
          len(original)==46 and {r["m_soundtrack"] for _,r,_ in original}=={96},"Different original role or events")
    reports={}
    for path in controls:
        key,m,events=rows(path)
        name=intro(depot/m[:2]/m[2:4]/(m+".s2ma"),m)
        check(key not in reports and all(r["_gameloop"]>0 for _,r,_ in events),"Unbound soundtrack")
        reports[key]=dict(map=m,role=name,counts=dict(sorted(Counter(r["m_soundtrack"] for _,r,_ in events).items())),
                          bytes=sum(n for _,_,n in events), relative_rank=ranks.get(name))
    check(digest(("\n".join(sorted(reports))+"\n").encode())==DATASET,"Unknown control cohort")
    dragon=[r for r in reports.values() if r["map"]==STOCK]
    check(len(dragon)==5 and all(r["role"]==DRAGON and len(r["counts"])==1 for r in dragon),"Different Dragon traces")
    observed={n for r in dragon for n in r["counts"]}
    word,=observed
    predictions={}
    for r in reports.values():
        if r["map"]!=STOCK and r["map"] in previous and len(r["counts"])==1:
            native_word,=r["counts"]
            old=previous[r["map"]]
            check(old["role"]==r["role"] and len(old["word_counts"])==1,"Historical anchor differs")
            old_word,=old["word_counts"]
            prediction=old_report["target_word"]+native_word-int(old_word)
            predictions.setdefault(r["role"],set()).add(prediction)
    other=[r for r in reports.values() if r["map"]!=STOCK]
    check(len({r["role"] for r in other})==6 and all(r["role"]!=DRAGON and word not in r["counts"] for r in other),
          "Other maps do not distinguish the observed Dragon intro")
    dst=[{**r,"m_soundtrack":word} for _,r,_ in original]
    ledger=[[i,r["_gameloop"],64] for i,r,_ in original]
    p=target_protocol()
    wire=encode_game_events(dst,p)
    frames=[native_row(r,dst[i-1]["_gameloop"] if i else 0,p) for i,r in enumerate(dst)]
    check(native_encode(frames)==wire and [f.event for f in iter_game_events(wire)]==frames and
          [strip(r) for r in p.decode_replay_game_events(wire)]==dst,"Invalid target stream")
    idx=json.dumps(ledger,separators=(",",":")).encode()
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(idx)
        stage.rename(output)
    return dict(build=98858,root=ROOT_98858, candidate_map_sha256=WELL_98858, source_map_sha256=OLD, role=DRAGON,
                source_word=96,target_word=word,game_bytes=len(wire),game_sha256=digest(wire),ledger_sha256=digest(idx),
                source_rows=len(dst),first_loop=dst[0]["_gameloop"],last_loop=dst[-1]["_gameloop"],
                distinct_source_users=len({r["_userid"]["m_userId"] for r in dst}),
                stock_dragon_rows=sum(sum(r["counts"].values()) for r in dragon),
                previous_dragon_word=old_report["target_word"],current_relative_dragon_rank=ranks[DRAGON],
                previous_relative_dragon_rank=old_report["relative_ranks"]["ui_declarations_next"][DRAGON],
                non_dragon_cross_build_predictions={k:sorted(v) for k,v in sorted(predictions.items())},
                current_recordings=dict(sorted(reports.items())),source_times_retained=True,
                target_audio_completion_times_proven=False,target_sync_records_derived=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("source","depot","package","catalogs","prior","output"):cli.add_argument(key,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    cli.add_argument("--report",type=Path,required=True)
    args=vars(cli.parse_args())
    report=args.pop("report")
    report.write_text(json.dumps(generate(**args),indent=2)+"\n",encoding="utf-8")
