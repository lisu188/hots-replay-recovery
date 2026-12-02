"""Check TEN's inherited announcer choices and the active 98785 default asset."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from build_gate_order_map import definition
from dragon_announcer_default_map import DEFAULT, MEMBER
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from project_custom_details_98785 import SOURCE, R8, check, protocol
from project_resource_setup_98785 import render
from verify_dragon_announcer_producer import AUDIO, LADY, PACK, ogg_stream, ordered

MAP = "d01ac4fa183303b9b91481b7cff0849d26c5051db589476e3d9622346261bdc2"
ROOT = "3df8639047d04a9cdb8b3afdae20a3d8"
PARTS = "0bd198d0aedc904fb553a034c1f7b323caac0f357f54bdc037b1c6d7f9b63a3f"


def pin(path, digest):
    data = path.read_bytes()
    check(sha256(data).hexdigest()==digest, "Source identity differs")
    return data


def assets(directory):
    r = json.loads((directory/"members.json").read_bytes())
    check(r["root_md5"]==ROOT and r["blocked_http_attempts"]==0 and r["version"]=="2.57.1.98785","Wrong current root")
    return {entry["casc_path"]:pin(directory/"members.private"/entry["casc_path"],entry["sha256"]) for entry in r["members"]}


def slots(raw, build):
    return protocol(build).decode_replay_initdata(raw)["m_syncLobbyState"]["m_lobbyState"]["m_slots"]


def verify(source, r8, fragments, candidate, current_assets, current_libs):
    for path, digest in ((source,SOURCE),(r8,R8),(candidate,MAP)):
        pin(path,digest)
    with closing(MPQArchive(source)) as a, closing(MPQArchive(r8)) as b:
        original = slots(read_member(a,"replay.initData"),41810)
        prior = slots(read_member(b,"replay.initData"),98285)
    check(len(original)==len(prior)==16 and all("m_announcerPack" not in s for s in original)
          and all(s["m_announcerPack"]==b"" for s in prior), "Unexpected announcer input")
    parts = json.loads(pin(fragments,PARTS))
    for word in [0,0xffffffff]+[1<<i for i in range(32)]:
        raw = render(parts,word)
        state = protocol(98785).decode_replay_initdata(raw)["m_syncLobbyState"]
        check(state["m_lobbyState"]["m_slots"]==prior and
              state["m_gameDescription"]["m_modFileSyncChecksum"]==word and
              state["m_gameDescription"]["m_cacheHandles"][-1][8:].hex()==MAP, "Different setup field")
    with closing(MPQArchive(candidate)) as a:
        script = read_member(a,MEMBER)
    check(script.count(DEFAULT)==1, "Candidate's map has a different default")
    libs = {path.rsplit("/",1)[1]:raw for path,raw in assets(current_libs).items()}
    wanted = {"heroeslib.galaxy":"15f0314a1c48a0391e76e22360847e7ef0c91b12a29da15d79453045c175a683",
              "gamelib.galaxy":"a6384749fbe8f676cbd6ccb9ec1aeac004815d37a8e1c2f8f9f8f176b2bfca09"}
    check(all(sha256(libs[k]).hexdigest()==v for k,v in wanted.items()), "Changed script bytes")
    core, game = [libs[name].decode("utf-8-sig").replace("\r\n","\n") for name in wanted]
    ordered(game,"lv_announcerPackLink = PlayerAnnouncerPack(lv_itPlayer);","if ((lv_announcerPackLink != null))",
            'if ((lv_announcerPackLink == "RandomAnnouncerPack"))',
            "DataLootContentLoadAnnouncerPackDataIntoIndex(lv_announcerPackLink, lv_itPlayer, true)")
    loader = definition(core,"void","libCore_gf_DataLootContentLoadAnnouncerPackDataIntoIndex")
    ordered(loader,'lv_announcerVOID = "";','if ((lp_announcerPackLink != "")',
            'lv_announcerVOID = CatalogFieldValueGet','if ((lv_announcerVOID == ""))','return ;',
            'lv_announcerIsPlayerAssigned = lp_announcerIsPlayerAssigned','lv_itEvent == libCore_ge_AnnouncerVOEvents_GetReadyForBattle',
            'lv_vOString + "Player"', 'lv_announcerVOID + "_" + lv_dataFieldMapString')
    ordered(definition(core,"void","libCore_gf_DataAnnouncerVOSetDefaultAnnouncerForPlayerGroup"),
            'lv_announcerIsPlayerAssigned == false','DataLootContentLoadAnnouncerPackDataIntoIndex(lp_announcerPackLink, lv_itPlayer, false)')
    ordered(core,'DataAnnouncerVOMapDataField(libCore_ge_AnnouncerVOEvents_GetReadyForBattle, "HeroSelect", false)')
    raw_assets = assets(current_assets)
    by_hash = {sha256(raw).hexdigest():raw for raw in raw_assets.values()}
    quick = ET.fromstring(by_hash[PACK]).find("CAnnouncerPack[@id='StormAnnouncerPackQuick']")
    cfg = ET.fromstring(by_hash[LADY])
    lady = cfg.find("CAnnouncerPack[@id='LadyofThorns']")
    check((lady.get("parent"),lady.get("heroid"),quick.find("VoiceOver").get("value"),quick.find("Hero").get("value"))
          ==("StormAnnouncerPackQuick","AI","##id##","##heroid##"),"Changed pack lookup")
    playing = [s for s in prior if s["m_control"]==2 and not s["m_observe"]]
    check(len(playing)==10 and all(s["m_hero"] and s["m_hero"].lower()!=b"ai" for s in playing),"Hero roster differs")
    voices = {}
    for name,(expected,samples) in AUDIO.items():
        entry = cfg.find("CSound[@id='"+name[:-2]+"']")
        check([n.get("TemplateParam") for n in entry.findall("AssetArray")]==[name],"Changed asset reference")
        timing = ogg_stream(by_hash[expected])
        check(timing["samples"]==samples and timing["sample_rate_hz"]==44100, "Changed audio timing")
        voices[name] = dict(**timing, sha256=expected)
    return dict(candidate=MAP,root=ROOT,original_slots_without_announcer_field=16,
                r8_and_resource_template_empty_pack_slots=16,active_human_heroes=10,
                tested_mod_words=34,serialized_setup_fragment_sha256=PARTS,conditional_default_pack="LadyofThorns",
                conditional_human_get_ready_sound="LadyofThorns_HeroSelect",enUS_files=voices,
                native_setup_to_PlayerAnnouncerPack_binding_verified=False,
                runtime_override_excluded=False,source_event_33_assigned_target_handle=None)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for field in ("source","r8","fragments","candidate","current_assets","current_libs"):
        cli.add_argument(field,type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())),indent=2))
