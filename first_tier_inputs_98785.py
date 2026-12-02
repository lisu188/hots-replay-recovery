"""Reconstruct TEN's ten opening talent inputs against the opt-in 98785 Dragon Shire package."""

import argparse
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_extended_spikes_map import HERO, HISTORICAL, TALENTS, one
from build_gate_order_map import definition
from combined_first_purchases import ALIAS
from encoders import encode_game_events, encode_tracker_events
from initial_talent_tracker import GAME, PREFIX, compare, history, load_case, stat
from literal_inputs_98785 import CONTROLS, CURRENT, ROOT_KEY, check, digest, native_row, pinned, read_case
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from opening_inputs_98785 import MORE
from predict_camp_captures import SOURCE

PACKAGE = "0aecf5c80bce7b34581e0ba4665cd5cbfb76910d9f7bd3f546ef253efa1e4d35"
CATALOGS = "94882d2566c3339031bd04f4928a4eef160142ed78c16fa6c7defcc3c6165f7d"
BASE = "6f62b863c8ed893e37f47ec0ab0288adf1df661a805c3006e338cb992cf2959a"
LEDGER = "d943e2f275eac2a72cbaca8ef9f62cfbdbf0c12f240246c9650ed7fa96cdd6b7"
OPENING = "c50b8e79e9ef5aa20be56dc0abb0df4cfa061b85aeb1c19977e4828b7516380a"
ABATHUR = "9d043256a861b99564b0ae5bd80da495a1141144d2f0b2c698bd194f403abce1"
COORDINATES = [(427,243),(491,244),(844,245),(914,246),(1171,247),(1286,248),
               (1536,250),(1547,251),(3038,317),(6214,464)]


def first_tier(rows):
    tier = {i:r["Talent"] for i,r in enumerate(rows) if r["Tier"]=="1"}
    check(set(tier)==set(range(len(tier))) and len(tier)==len(set(tier.values())) and
          all(int(rows[i]["Column"])==i+1 for i in tier),"Ambiguous first-tier selector")
    return tier


def catalogs(package, manifest, directory, script):
    pinned(package,2206738,PACKAGE)
    with closing(MPQArchive(package)) as arc:
        overrides=ET.fromstring(read_member(arc,HERO))
        custom=ET.fromstring(read_member(arc,TALENTS))
    file_list=json.loads(pinned(manifest,5119,CATALOGS))
    data={}
    for path,spec in file_list.items():
        spec=spec[str(CURRENT)]
        raw=pinned(directory/path,spec["bytes"],spec["sha256"])
        data[path]=ET.fromstring(raw)
    shared,=[doc for path,doc in data.items() if path.endswith("/gamedata/talentdata.xml")]
    stock,patched={},{}
    for path,root in data.items():
        if "/gamedata/heroes/" not in path:continue
        hero,=[e for e in root.findall("CHero") if e.findall("TalentTreeArray")]
        name=hero.attrib["id"]
        rows=[dict(e.attrib) for e in hero.findall("TalentTreeArray")]
        stock["Hero"+name]=first_tier(rows)
        seen=set()
        for item in overrides.findall(f"CHero[@id='{name}']/TalentTreeArray"):
            index=int(item.attrib["index"])
            check(0<=index<=len(rows) and index not in seen and not len(item) and
                  set(item.attrib)<={"index","Talent","Tier","Column"},"Unsupported map override")
            seen.add(index)
            if index==len(rows):rows.append({})
            rows[index].update({k:v for k,v in item.attrib.items() if k!="index"})
        first=first_tier(rows)
        for name_id in first.values():
            path=f"CTalent[@id='{name_id}']"
            check(any(x.find(path) is not None for x in (root,shared,custom)),"Unresolved effective CTalent")
        patched["Hero"+name]=first
    check(len(stock)==8 and stock.keys()==patched.keys(),"Missing TEN hero")
    libs=pinned(script,1179642,GAME).decode("utf-8-sig").replace("\r\n","\n")
    setup=definition(libs,"void","libGame_gf_TalentsSetupTalentChoicesFromHeroDataForPlayer")
    callback=definition(libs,"bool","libGame_gt_TalentsChoiceSelected_Func")
    award=definition(libs,"void","libGame_gf_TalentsChooseTalentForPlayer")
    check(all('"TalentTreeArray[" + IntToString((lv_itTalent - 1)) + "].'+f+'"' in setup
              for f in ("Column","Talent","Tier")) and
          "lv_talentData[lv_column].lv_talentCatalogLink = (lv_talentID);" in setup and
          "TalentTreeGetSelectedHeroTalentTreeColumn(EventPlayer()" in callback and
          'StatEventCreate("TalentChosen")' in award and
          any('"PurchaseName"' in s and "lv_talentData[lp_buttonIndex].lv_talentCatalogLink" in s
              for s in award.splitlines()),"Talent chooser or stat emission differs")
    return stock,patched


def first_choices(p,game,tracker,trees,require_level_one):
    setup,heroes,levels=history(tracker)
    expected={player for uid,(_,player) in setup.items() if player in heroes and heroes[player][1] in trees}
    out={}
    if not expected:return out
    offset=previous=0
    for i,r in enumerate(p.decode_replay_game_events(game)):
        size,rest=divmod(r["_bits"],8)
        check(size>0 and not rest,"Invalid input frame")
        tick=r["_gameloop"]
        uid=r["_userid"]["m_userId"]
        player=setup.get(uid,(None,None))[1]
        if r["_eventid"]==110 and player in expected and player not in out:
            spawn,hero=heroes[player]
            ix=r["m_index"]
            level=[v for t,v in levels[player] if t<=tick][-1]
            check(setup[uid][0]<=spawn<=tick and level>=1 and (not require_level_one or level==1) and
                  ix in trees[hero],f"First choice requires a different state: {hero}, loop {tick}, level {level}, index {ix}")
            actual={k:v for k,v in r.items() if k!="_bits"}
            wire=game[offset:offset+size]
            check(encode_game_events([{**actual,"_gameloop":tick-previous}],p)==wire,"Original physical input differs")
            out[player]=(i,hero,actual,trees[hero][ix])
            if set(out)==expected:break
        offset+=size
        previous=tick
    check(set(out)==expected,"Missing a first selection")
    return out


def control(path,h,size,p,stock):
    raw,_,_,_=read_case(path,h,size,CURRENT,p)
    with closing(MPQArchive(path)) as arc:
        tracker=arc.read_file("replay.tracker.events")
    events=list(p.decode_replay_tracker_events(tracker))
    result=first_choices(p,raw,events,stock,False)
    awards=[stat(row["_gameloop"]+1,player,name) for player,(_,_,row,name) in result.items()]
    # Native controls may postpone an initial pick until a later level. The input field and
    # emitter are tested on observed first-tier selections only.
    ords=compare(awards,events,tracker,p)
    rows=[dict(hero=hero,index=row["m_index"],purchase=talent,input=i,selection_loop=row["_gameloop"],
               award_loop=row["_gameloop"]+1,tracker_ordinal=o)
          for (_, (i,hero,row,talent)),o in zip(result.items(),ords,strict=True)]
    return dict(sha256=h,bytes=size,first_picks=rows)


def stripped(r):
    return {k:v for k,v in r.items() if k!="_bits"}


def generate(source,historical,package,manifest,catalog_dir,script,opening_tracker,baseline,controls,extra,output):
    check(not output.exists(),"Choose a fresh output directory")
    stock,patched=catalogs(package,manifest,catalog_dir,script)
    orig=json.loads(pinned(historical,417280,HISTORICAL))
    old_trees={"Hero"+h["id"]:{i:t["id"] for i,t in enumerate(h["talents"]["1"])}
               for h in orig if "Hero"+h["id"] in stock}
    check(set(old_trees)==set(stock),"Missing historical hero")
    p,game,tracker,events=load_case(source,SOURCE,41810)
    pinned(source,635140,SOURCE)
    first=first_choices(p,game,events,old_trees,True)
    check(len(first)==10,"Source roster is incomplete")
    target=target_protocol()
    setup,heroes,levels=history(target.decode_replay_tracker_events(pinned(opening_tracker,15745,PREFIX)))
    details,selected,awards,original_awards=[],{},[],[]
    for player,(i,hero,row,old) in sorted(first.items(),key=lambda item:item[1][0]):
        tick,uid=row["_gameloop"],row["_userid"]["m_userId"]
        check(setup[uid][1]==player and heroes[player][1]==hero and heroes[player][0]<tick and
              any(level==1 and t<tick for t,level in levels[player]),"Opening target ownership or level differs")
        wanted=ALIAS.get(old,old)
        ix,=[ix for ix,t in patched[hero].items() if t==wanted]
        selected[i]={**row,"m_index":ix}
        original_awards.append(stat(tick+1,player,old))
        awards.append(stat(tick+1,player,wanted))
        details.append(dict(player=player,user=uid,hero=hero,input_ordinal=i,selection_loop=tick,award_loop=tick+1,
                            source_index=row["m_index"],target_index=ix,source_talent=old,target_talent=wanted,
                            stock_slot_matches=stock[hero].get(ix)==wanted))
    ords=compare(original_awards,events,tracker,p)
    earliest={}
    for ordinal,row in enumerate(events):
        if row.get("m_eventName")==b"TalentChosen":
            player,=[kv["m_value"] for kv in row["m_intData"] if kv["m_key"]==b"PlayerID"]
            earliest.setdefault(player,ordinal)
    check(len(earliest)==len(first) and all(earliest[d["player"]]==o for d,o in zip(details,ords,strict=True)),
          "A player has an earlier source award")
    check(list(zip(selected,ords))==COORDINATES,"Different first ten physical source coordinates")
    refs=[control(controls/(h+".StormReplay"),h,n,target,stock) for h,n in sorted(CONTROLS.items())]
    refs.extend(control(extra/(h+".private.StormReplay"),h,n,target,stock)
                for h,n in sorted({**MORE,ABATHUR:971815}.items()))
    for detail,o in zip(details,ords,strict=True):
        detail["source_tracker_ordinal"]=o
        detail["stock_native_same_pick_references"]=[c["sha256"] for c in refs
            if any((w["hero"],w["index"],w["purchase"])==(detail["hero"],detail["target_index"],detail["target_talent"])
                   for w in c["first_picks"])]
    nest,=[d for d in details if d["hero"]=="HeroAbathur"]
    check(ABATHUR in nest["stock_native_same_pick_references"] and any(
          w["hero"]==nest["hero"] and (w["index"],w["selection_loop"],w["award_loop"])==(1,1808,1809)
          for c in refs if c["sha256"]==ABATHUR for w in c["first_picks"]),"Missing native Envenomed Nest")
    base=pinned(baseline/"game-inputs.private.bin",141205,BASE)
    ledger=json.loads(pinned(baseline/"ordinals.private.json",290054,LEDGER))
    by_id={}
    for (i,tick,kind),row in zip(ledger,target.decode_replay_game_events(base),strict=True):
        check(i not in by_id and kind!=110 and [tick,kind]==[row["_gameloop"],row["_eventid"]],"Parent ledger differs")
        by_id[i]=stripped(row)
    check(len(by_id)==17630 and list(by_id)==sorted(by_id) and not by_id.keys()&selected.keys(),"Duplicate input")
    by_id.update(selected)
    order=sorted(by_id)
    rows=[by_id[i] for i in order]
    joined=encode_game_events(rows,target)
    check([stripped(r) for r in target.decode_replay_game_events(joined)]==rows and
          encode_game_events([by_id[i] for i in order if i not in selected],target)==base,"Sparse reparse differs")
    native=[native_row(r,rows[j-1]["_gameloop"] if j else 0,target) for j,r in enumerate(rows)]
    check(native_encode(native)==joined and [x.event for x in iter_game_events(joined)]==native,"Native codec differs")
    head=pinned(baseline/"TEN.game-through-loop65.private.bin",701,OPENING)
    check(joined.startswith(head),"Opening prefix changed")
    ledger_wire=json.dumps([[i,by_id[i]["_gameloop"],by_id[i]["_eventid"]] for i in order],
                           separators=(",",":")).encode()
    award_wire=encode_tracker_events(awards,target)
    check([stripped(r) for r in target.decode_replay_tracker_events(award_wire)]==awards,"Award projection differs")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(joined)
        (stage/"ordinals.private.json").write_bytes(ledger_wire)
        (stage/"first-tier-awards.sparse.private.bin").write_bytes(award_wire)
        stage.rename(output)
    return dict(target_build=CURRENT,target_root_key=ROOT_KEY,source_sha256=SOURCE,map_bytes=2206738,map_sha256=PACKAGE,
                catalog_manifest_sha256=CATALOGS,source_catalog_sha256=HISTORICAL,game_lib_sha256=GAME,
                conditional_initial_tracker_sha256=PREFIX,controls=refs,purchases=details,
                same_stock_first_pick_confirmed=sum(bool(d["stock_native_same_pick_references"]) for d in details),
                parent_bytes=len(base),parent_sha256=BASE,projected_inputs=len(order),omitted_inputs=104257-len(order),
                game_bytes=len(joined),game_sha256=digest(joined),ledger_bytes=len(ledger_wire),
                ledger_sha256=digest(ledger_wire),sparse_award_rows=len(awards),sparse_award_bytes=len(award_wire),
                sparse_award_sha256=digest(award_wire),continuous_game_rows=33,continuous_game_loop=65,
                continuous_game_bytes=len(head),continuous_game_sha256=OPENING,verified_target_sync_records=0,
                conditional_on=["selected custom map and its effective talent catalogs","prior sparse input assumptions",
                                "same opening hero ownership and level","target talent availability at selection",
                                "target callback timing and historical mechanics"],full_target_simulation_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("source","historical","package","manifest","catalog_dir","script","opening_tracker","baseline",
                "controls","extra","output"):
        cli.add_argument(key,type=Path)
    print(json.dumps(generate(**vars(cli.parse_args())),indent=2))
