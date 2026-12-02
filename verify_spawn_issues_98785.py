"""Independently compare selected point-ability issues with own tracker births and competing commands."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from encoders import encode_game_events, encode_tracker_events
from literal_inputs_98785 import CURRENT, ROOT_KEY, check, native_row
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol


CONTROLS = {
    "9d043256a861b99564b0ae5bd80da495a1141144d2f0b2c698bd194f403abce1":971815,
    "4b7533cf38861a0990586a1dfcbf03d87a5473cd4d05d7eb956021e0000e4f7d":666294,
    "b00e19355789b907882858a13b8fcf980f859088e5a07ed6f84c9ce0051def18":1191738,
}
# The following proposed mapping is tested on all point links, source ordinals and output fields.
ROUTES = {"Abathur":("AbathurToxicNest",173,154,34603264),"Nova":("NovaHoloClone",244,521,1048832)}


def projected(row,hero):
    _,_,link,flags=ROUTES[hero]
    return {**row,"m_abil":{**row["m_abil"],"m_abilLink":link},"m_cmdFlags":flags,"m_vector":None}


def strip(row):
    return {k:v for k,v in row.items() if not k.startswith("_") or k in ("_gameloop","_eventid","_userid")}


def audit(path,digest,build):
    body=path.read_bytes()
    check(sha256(body).hexdigest()==digest and len(body)==(635140 if build==41810 else CONTROLS[digest]),"Bad replay identity")
    p=load_protocol(41810) if build==41810 else target_protocol()
    with closing(MPQArchive(path)) as arc:
        header=p.decode_replay_header(arc.header["user_data_header"]["content"])
        ver=header["m_version"]
        check((ver["m_build"],ver["m_baseBuild"],header["m_dataBuildNum"])==(build,)*3 and
              (build==41810 or header["m_ngdpRootKey"]["m_data"].hex()==ROOT_KEY),"Build differs")
        gm,tr=map(arc.read_file,["replay.game.events","replay.tracker.events"])
    setup={}
    heroes={}
    births=defaultdict(list)
    off=prev=0
    for r in p.decode_replay_tracker_events(tr):
        size,rem=divmod(r["_bits"],8)
        check(not rem and size>0,"Malformed tracker row")
        eid=r["_eventid"]
        tick=r["_gameloop"]
        if eid==9 and r.get("m_userId") is not None:
            setup[r["m_userId"]]=r["m_playerId"]
        if eid==1:
            owner=r["m_controlPlayerId"]
            unit=r["m_unitTypeName"].decode()
            if tick<=82 and unit.startswith("Hero") and unit[4:] in ROUTES:
                check(owner not in heroes,"Ambiguous hero owner")
                heroes[owner]=unit[4:]
            if unit in ("AbathurToxicNest","NovaHoloClone","NovaHoloCloneCloaked"):
                check(encode_tracker_events([dict(r,_gameloop=tick-prev)],p)==tr[off:off+size],"Native birth mismatch")
                births[owner,tick,r["m_x"],r["m_y"]].append(unit)
        prev=tick
        off+=size
    check(off==len(tr),"Trailing tracker bytes")
    issues=defaultdict(list)
    events=defaultdict(list)
    points=Counter()
    off=prev=0
    for i,r in enumerate(p.decode_replay_game_events(gm)):
        size,rem=divmod(r["_bits"],8)
        check(not rem and size>0,"Malformed game row")
        owner=setup.get(r["_userid"]["m_userId"])
        tick=r["_gameloop"]
        if owner in heroes and r["_eventid"] in (27,104):
            point=r["m_data"].get("TargetPoint") if r["_eventid"]==27 else r["m_target"]
            if point:
                xy=(point["x"]//4096,point["y"]//4096)
                points[owner,tick,*xy]+=1
            if r["_eventid"]==27:
                events[owner,tick].append(i)
                if point and r["m_abil"]:
                    check(encode_game_events([dict(r,_gameloop=tick-prev)],p)==gm[off:off+size],"Physical point issue mismatch")
                    if build==CURRENT:
                        check(native_encode([native_row(r,prev,p)])==gm[off:off+size],"Native point issue mismatch")
                    issues[owner].append((i,r,xy))
        prev=tick
        off+=size
    check(off==len(gm),"Trailing game bytes")
    selected={}
    info={}
    for owner,rows in issues.items():
        hero=heroes[owner]
        unit,old,new,flags=ROUTES[hero]
        linked,neighbors,anchors,competing=Counter(),Counter(),Counter(),Counter()
        for i,r,xy in rows:
            tick=r["_gameloop"]
            link=r["m_abil"]["m_abilLink"]
            key=owner,tick,*xy
            ordinary=(births.get(key)==[unit] and points[key]==1)
            if ordinary: anchors[link]+=1
            if link != (old if build==41810 else new): continue
            # The direct comparison rejects extra index/options or unhandled fields on any identified link.
            check(r["m_cmdFlags"]==(256 if build==41810 else flags) and
                  r["m_abil"]["m_abilCmdIndex"]==0 and r["m_abil"]["m_abilCmdData"] is None and
                  r["m_otherUnit"] is None and r["m_unitGroup"] is None and r.get("m_vector") is None,
                  "Additional shape on identified link")
            label="ordinary" if ordinary else ("cloaked" if "NovaHoloCloneCloaked" in births.get(key,[]) else "unmatched")
            linked[label]+=1
            if ordinary and len(events[owner,tick])!=1:
                competing["same_loop_other_explicit_issue"]+=1
            for d in (-1,1):
                if unit in births.get((owner,tick+d,*xy),()): neighbors[d]+=1
            if build==41810 and (hero=="Abathur" or ordinary):
                selected[i]=strip(projected(r,hero))
        check(list(anchors)==[old if build==41810 else new],"Other point links account for same-cell births")
        info[str(owner)]=dict(hero=hero,matched_link=next(iter(anchors)),linked=dict(linked),neighbor_loop_births=dict(neighbors),
                              ordinary_with_competing_commands=dict(competing))
    return info,selected


def map_catalog_scope(package,catalogs):
    check(sha256(package.read_bytes()).hexdigest()=="7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79",
          "Unexpected map")
    edits={}
    cards={}
    direct_ids={"AbathurToxicNest","AbathurToxicNestInitialSet","ToxicNestCreateUnit","NovaHoloDecoy",
                "NovaHoloDecoyInitialSet","NovaHoloCloneCreateUnit","NovaHoloClone","NovaGhostProtocol","NovaGhostProtocolSet"}
    with closing(MPQArchive(package)) as arc:
        names=read_member(arc,"(listfile)").decode("ascii").splitlines()
        for name in names:
            if not (name.lower().startswith("base.stormdata\\gamedata\\") and name.lower().endswith(".xml")):
                continue
            for record in ET.fromstring(read_member(arc,name)):
                unit=record.get("id")
                check(unit not in direct_ids,"Map override of a direct ability route")
                if record.tag.startswith("CAbil"):
                    edits[unit]=record.tag
                if unit in ("HeroNova","HeroAbathur") and record.tag.startswith("CUnit"):
                    cards[unit]=record.tag
        script=read_member(arc,"MapScript.galaxy").decode("utf-8-sig")
        check(not any(k in script for k in direct_ids|{"CatalogFieldValueSet","CatalogFieldValueModify"}),
              "Map script names a spawn route or catalog write requiring reinspection")
    expected={"GreymaneGoForTheThroat":"genn","GreymaneGilneanCocktail":"genn","AnubarakLocustSwarm":"anubarak"}
    stocks={"genn":"9747189f1c71e3fa92b0ee8ab7f9ce582d208a46cfa8241da9ee16fdfe4046df",
            "anubarak":"dc93090a22364084ffdbdfe1186af51efa5bca6fa0bec9ee6b98705a753acd9f"}
    check(edits.keys()==expected.keys() and not cards,"Unexpected map ability or caster unit edit")
    for k,hero in expected.items():
        file,=catalogs.rglob(hero+"data.xml")
        check(sha256(file.read_bytes()).hexdigest()==stocks[hero],"Different stock hero catalog")
        records=ET.parse(file).getroot()
        check(records.find(edits[k]+"[@id='"+k+"']") is not None,"Map declares a different ability type")
    return dict(map_sha256=sha256(package.read_bytes()).hexdigest(),existing_ability_overrides=sorted(edits),
                direct_spawn_route_overrides=0,explicit_caster_unit_overrides=0)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("candidate",type=Path)
    parser.add_argument("controls",nargs=3,type=Path)
    parser.add_argument("--package",type=Path,required=True)
    parser.add_argument("--catalog-dir",type=Path,required=True)
    args=parser.parse_args()
    info,selected=audit(args.source,SOURCE,41810)
    native={}
    for f in args.controls:
        h=sha256(f.read_bytes()).hexdigest()
        check(h in CONTROLS and h not in native,"Unexpected control")
        native[h],_=audit(f,h,CURRENT)
    source_order=sorted(selected)
    rows=[selected[n] for n in source_order]
    ledger=json.loads((args.candidate/"ordinals.private.json").read_text())
    raw=(args.candidate/"game-inputs.private.bin").read_bytes()
    p=target_protocol()
    check(ledger==[[n,selected[n]["_gameloop"],27] for n in source_order] and len(rows)==65
          and [strip(r) for r in p.decode_replay_game_events(raw)]==rows and encode_game_events(rows,p)==raw,
          "Output ordinals, retained fields, deltas or bytes differ")
    print(json.dumps(dict(source=info,controls=native,map_catalog_scope=map_catalog_scope(args.package,args.catalog_dir),
                          verified_source_ordinals=len(rows),sparse_sha256=sha256(raw).hexdigest()),indent=2))


if __name__=="__main__":
    main()
