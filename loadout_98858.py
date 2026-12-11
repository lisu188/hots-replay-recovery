"""Reconstruct the post-2.0 starting loadout for the original pre-2.0 TEN players."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import md5
from itertools import groupby
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from archive_game_xml_98858 import ROOT, inventory
from attribute_choices_98858 import HEADER, RECORD, digest, inspect, read_member_records
from encoders import encode_initdata
from first_sync_state_98858 import PARTS
from literal_inputs_98785 import SOURCE, check
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_setup import compare_setup_with_official, decode_setup, encode_setup_values
from opening_birth_wire import target_protocol
from project_resource_setup_98785 import render, split_field
from protocol_loader import load_protocol
from public_qm_fixtures import CASES
from well_resources_98785 import WELLS

FIELDS = {4032: ("CBanner","m_banner"), 4033: ("CSpray","m_spray"),
          4034: ("CVoiceLine","m_voiceLine"), 4035: ("CAnnouncerPack","m_announcerPack")}
TAGS = {"CHero","CSkin"} | {v[0] for v in FIELDS.values()}
PRIOR_WIRE = "85b44c196603415e3243ad9bdb9355eb2ec9762de82e1300080564ae88be260c"
COHORT = "10501fec572550788bc8c89cd3d5c97de0b327331ea7c295cb2d42ba96f47d13"
SCRIPTS = {
    "gamelib.galaxy": "a6384749fbe8f676cbd6ccb9ec1aeac004815d37a8e1c2f8f9f8f176b2bfca09",
    "heroeslib.galaxy": "15f0314a1c48a0391e76e22360847e7ef0c91b12a29da15d79453045c175a683",
    "heroeslib_h.galaxy": "21d0147e00969baddb9e32e9d6bda3adc3bcb5c28f56fa52b4f4ba98e5cde891",
    "uilib.galaxy": "b4de4a0a747098ea0537bef604cb751664f56e410e16659c5d363ee9c103b132",
}


def gamedata(index, archive, wells):
    files = inventory(index)
    records = defaultdict(list)
    with ZipFile(archive) as z:
        check(z.namelist() == sorted(files),"Incomplete or duplicate XML members")
        for path in z.namelist():
            raw = z.read(path)
            check((md5(raw).hexdigest(),len(raw)) == files[path],"Incorrect GameData content")
            for node in ET.fromstring(raw):
                if node.tag in TAGS:
                    records[node.tag,node.get("id")].append(node)
    check(digest(wells.read_bytes())==WELLS,"Wrong map")
    with closing(MPQArchive(wells)) as arc:
        for name in read_member(arc,"(listfile)").decode().splitlines():
            if name.lower().startswith("base.stormdata\\gamedata\\") and name.lower().endswith(".xml"):
                for node in ET.fromstring(read_member(arc,name)):
                    if node.tag in TAGS:
                        records[node.tag,node.get("id")].append(node)
    return records


def inheritance(records, kind, name):
    """Include class defaults and every definition of each named ancestor, checking ambiguous parents."""
    seen = set()
    while name is not None:
        nodes = records[kind,name]
        check(nodes and name not in seen,"Unknown or cyclic catalog entry")
        seen.add(name)
        yield from nodes
        parents = {node.get("parent") for node in nodes if node.get("parent")}
        check(len(parents)<=1,"Conflicting catalog parents")
        name = next(iter(parents),None)
    yield from records[kind,None]


def unique(nodes, field):
    values = {item.get("value") for node in nodes for item in node.findall(field)}
    check(len(values)==1 and None not in values,"Ambiguous or missing "+field)
    return values.pop()


def selections(records, slots):
    output = {}
    names = {4032:"BannerDefault",4033:"SprayStaticFluidDefault",4035:"NoAnnouncerPack"}
    for kind,name,link in (("CBanner","BannerDefault","NexusBanner"),("CSpray","SprayStaticFluidDefault","NexusCrest")):
        check(unique(records[kind,name],"HyperlinkId")==link,"Different Nexus item")
    check(not any(n.findall("VoiceOver") for n in inheritance(records,"CAnnouncerPack","NoAnnouncerPack")),
          "Map-announcer choice overrides the battleground voice")
    for scope,s in enumerate(slots,1):
        hero=s["m_hero"].decode()
        if not hero:
            continue
        skin=s["m_skin"].decode()
        player_choices=dict(names)
        if skin != "Random":
            if skin:
                check(not any(n.findall("VoiceLineArray") for n in inheritance(records,"CSkin",skin)),
                      "Concrete historical skin overrides the hero voice")
            arrays={tuple(child.get("value") for child in n.findall("VoiceLineArray"))
                    for n in inheritance(records,"CHero",hero) if n.findall("VoiceLineArray")}
            check(len(arrays)==1,"Absent or ambiguous hero voice list")
            lines=arrays.pop()
            check(len(lines)>1 and lines[0].endswith("_VoiceLine01"),"Different initial voice selection")
            player_choices[4034]=lines[0]
        for identifier,link in player_choices.items():
            kind,_=FIELDS[identifier]
            for _,group in groupby(inheritance(records,kind,link),lambda node:node.get("id")):
                nodes=list(group)
                if any(node.findall("AttributeId") for node in nodes):
                    code=unique(nodes,"AttributeId")
                    break
            else:
                raise ValueError("Missing catalog attribute for "+link)
            check(len(code)==4 and code.isascii(),"Unexpected attribute identifier")
            output[scope,identifier]=(link,code)
    return output


def load_slots(path, protocol):
    with closing(MPQArchive(path)) as arc:
        raw=read_member(arc,"replay.initData")
        return protocol.decode_replay_initdata(raw)["m_syncLobbyState"]


def check_scripts(galaxy):
    manifest=json.loads((galaxy/"members.json").read_bytes())
    check(manifest["root_md5"]==ROOT,"Wrong script root")
    entries={r["casc_path"]:r for r in manifest["members"]}
    patterns={
        "heroeslib_h.galaxy":['= "BannerDefault";','= "SprayStaticFluidDefault";'],
        "heroeslib.galaxy":["DataLootContentLoadSprayDataIntoIndex(libCore_gv_mountModelActor4",
                            'CatalogFieldValueCount(c_gameCatalogSkin, lv_skin, "VoiceLineArray"',
                            'CatalogFieldValueCount(c_gameCatalogHero, lv_hero, "VoiceLineArray"',
                            "lv_voiceLineDefault = libCore_gf_GetDefaultVoiceLineForPlayer(lp_playerIndex);",
                            'if ((lv_announcerVOID == ""))','lv_announcerIsPlayerAssigned == false'],
        "gamelib.galaxy":["lv_bannerLink = libCore_gv_loot_BannerDefault;","PlayerAnnouncerPack(lv_itPlayer)"],
        "uilib.galaxy":['libUIUI_gv_uIDebugPanelUseMapAnnouncerPackID = "NoAnnouncerPack";'],
    }
    for name,terms in patterns.items():
        path="mods/heroesdata.stormmod/base.stormdata/triggerlibs/"+name
        raw=(galaxy/"members.private"/path).read_bytes()
        check(digest(raw)==entries[path]["sha256"]==SCRIPTS[name] and all(t.encode() in raw for t in terms),
              "Unexpected starting loadout code")


def check_recordings(paths, older, wanted):
    target=target_protocol()
    cases={digest(p.read_bytes()):p for p in paths}
    check(len(cases)==len(paths)==17 and digest(("\n".join(sorted(cases))+"\n").encode())==COHORT,"Wrong current cohort")
    qm={digest(p.read_bytes()):p for p in older}
    check(len(older)==2 and set(qm)=={CASES[0][1],CASES[1][1]},"Wrong historical Quick Match controls")
    seen=defaultdict(Counter)
    indices=defaultdict(set)
    observed_indices=defaultdict(set)
    for h,p in sorted((cases|qm).items()):
        build=98858 if h in cases else 75589 if h==CASES[0][1] else 95301
        lobby=load_slots(p,target if build==98858 else load_protocol(build))
        meta,rows,tables,selected,slotmap,_,_=inspect(p,h,build)
        archive_values={(i,s):w for n,i,s,w in rows if n==999}
        check(meta["identity_scope_map"],"Unexpected scope order")
        for scope,slot_index in slotmap.items():
            slot=lobby["m_lobbyState"]["m_slots"][slot_index]
            user=lobby["m_userInitialData"][slot["m_userId"]]
            check(not user["m_banner"] and not user["m_spray"],"Unexpected initial-user cosmetics")
            for i,(kind,field) in FIELDS.items():
                val=slot[field].decode()
                word=archive_values[i,scope].to_bytes(4,"big").decode()
                if (i,val) in wanted:
                    check(word==wanted[i,val],"Slot and attributes encode different equipment")
                    seen[build][f"{i}/{word}"]+=1
                    if build==98858:
                        observed_indices[i,val].add(selected[999,i][2][slot_index][0])
                if word in {v for (k,_),v in wanted.items() if k==i}:
                    check(wanted.get((i,val))==word,"Different recorded link for a chosen code")
        if build==98858:
            for (i,link),code in wanted.items():
                table=tables[999,i]
                value=int.from_bytes(code.encode(),"big")
                matches=tuple(j for j,v in enumerate(table) if v==value)
                check(matches,"Missing target choice for "+link)
                indices[i,link].add(matches)
    resolved={}
    for k,options in indices.items():
        check(len(options)==1,"Current table positions differ")
        allowed=next(iter(options))
        observed=observed_indices[k]
        check(observed.issubset(allowed),"Observed selection outside its current definition")
        resolved[k]=allowed[0] if len(allowed)==1 else next(iter(observed)) if len(observed)==1 else None
    return resolved, dict(seen)


def generate(original,wells,index,xml,galaxy,previous,setup,output,older,controls):
    check(not output.exists() and digest(original.read_bytes())==SOURCE and original.stat().st_size==635140,
          "Use original recording and a fresh destination")
    src=load_protocol(41810)
    old_meta,old_rows,_,_,_,_,_=inspect(original,SOURCE,41810)
    check(old_meta["recorded_day"]<"2017-04-25" and all(i not in FIELDS for _,i,_,_ in old_rows),
          "Original recording does not predate loadouts")
    slots=load_slots(original,src)["m_lobbyState"]["m_slots"]
    check_scripts(galaxy)
    picks=selections(gamedata(index,xml,wells),slots)
    check(len(picks)==39 and (1,4034) not in picks and slots[0]["m_skin"]==b"Random","Unexpected TEN selections")
    wanted={(i,link):code for (_,i),(link,code) in picks.items()}
    positions,witness=check_recordings(controls,older,wanted)
    ledger=[[scope,i,link,code,positions[i,link]] for (scope,i),(link,code) in sorted(picks.items())]
    target=target_protocol()
    old_wire=(previous/"qualified-attributes.private.bin").read_bytes()
    check(digest(old_wire)==PRIOR_WIRE,"Different parent attributes")
    header,rows=read_member_records(old_wire,target)
    parent={(n,i,s):w for n,i,s,w in rows}
    delta={(999,i,s):int.from_bytes(code.encode(),"big") for (s,i),(_,code) in picks.items()}
    check(parent.keys().isdisjoint(delta),"Previously determined choice repeated")
    values=bytearray((previous/"layout-values.private.bin").read_bytes())
    masks=bytearray((previous/"layout-mask.private.bin").read_bytes())
    check(digest(values)=="732270af0d1da28f5277ab5ef586358e8d0fa6b6eda8c6a179972db0068b6ada" and
          digest(masks)=="525a0dcc1ba13974bafb21a718a4c9e0cac1a4cad82b06c173189fd1493e1514","Different layout")
    known=parent|delta
    result=[]
    for offset in range(HEADER.size,len(values),RECORD.size):
        n,i,s,placeholder=RECORD.unpack_from(values,offset)
        key=n,i,s
        if key in known:
            result.append((*key,known[key]))
        if key in delta:
            start=offset+RECORD.size-4
            mask=int.from_bytes(masks[start:start+4],"little")
            check(delta[key]&mask==placeholder,"Conflict with already known bits")
            values[start:start+4]=delta[key].to_bytes(4,"little")
            masks[start:start+4]=b"\xff"*4
    wire=HEADER.pack(*header,len(result))+b"".join(RECORD.pack(*r) for r in result)
    check(len(result)==441 and read_member_records(wire,target)==(header,result),"Attribute wire differs")
    raw=setup.read_bytes()
    check(digest(raw)==PARTS,"Different setup parent")
    parts=json.loads(raw)
    projected=target.decode_replay_initdata(render(parts,0))
    modern=projected["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    for (scope,i),(link,_) in picks.items():
        dst=modern[scope-1]
        check(all(dst[k]==slots[scope-1][k] for k in ("m_userId","m_hero","m_skin")) and dst[FIELDS[i][1]]==b"",
              "Changed player identity or existing loadout")
        dst[FIELDS[i][1]]=link.encode()
    def encode(word):
        projected["m_syncLobbyState"]["m_gameDescription"]["m_modFileSyncChecksum"]=word
        return encode_initdata(projected,target)
    updated=split_field(encode)
    for word in [0,0xffffffff,0x2961feab]+[1<<b for b in range(32)]:
        raw=encode(word)
        native=decode_setup(raw)
        compare_setup_with_official(native,projected,target.typeinfos)
        check(encode_setup_values(native.value)==raw==render(updated,word),"Independent setup writer differs")
    payloads={"loadout-choices.private.json":(json.dumps(ledger,separators=(",",":"))+"\n").encode(),
              "qualified-attributes.private.bin":wire, "layout-values.private.bin":values,"layout-mask.private.bin":masks,
              "setup-parts.private.json":(json.dumps(updated,sort_keys=True,separators=(",",":"))+"\n").encode()}
    report=dict(build=98858,root=ROOT,original=SOURCE,map=WELLS,catalog_members=5518,
                qualified_loadout_rows=len(ledger),qualified_attributes=len(result),unresolved_attributes=582-len(result),
                known_attribute_bits=sum(v.bit_count() for v in masks),setup_bytes=len(raw),setup_mod_word_known=False,
                current_physical_matches=witness[98858],older_quick_match_matches={b:witness[b] for b in (75589,95301)},
                missing_voice_scope=1,target_sync_verified=0,
                files={n:dict(bytes=len(v),sha256=digest(v)) for n,v in sorted(payloads.items())})
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"loadout"
        stage.mkdir()
        for n,v in payloads.items():
            (stage/n).write_bytes(v)
        (stage/"receipt.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
        stage.rename(output)
    return report


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("original","wells","index","xml","galaxy","previous","setup","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("older",type=Path,nargs=2)
    cli.add_argument("controls",type=Path,nargs="+")
    summary=generate(**vars(cli.parse_args()))
    print(json.dumps({k:summary[k] for k in ("qualified_loadout_rows","qualified_attributes","setup_bytes")}))
