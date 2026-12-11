"""Verify the build-98858 dialog construction and the remaining death-timer assets."""

import argparse
from collections import Counter
from hashlib import md5, sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET


ROOT = "38e51a5494abb1b49d61d36343cf9ec3"
MODS = "mods/"
UI = MODS + "heroesdata.stormmod/base.stormdata/triggerlibs/uilib.galaxy"
CORE = MODS + "core.stormmod/base.stormdata/"
HOOK = re.compile(r'^\s*DialogControlHookup(?:Standard)?\((.*)\);$', re.M)


def require(condition, text):
    if not condition:
        raise ValueError(text)


def read_member(directory, path):
    m = json.loads((directory / "members.json").read_bytes())
    require(m["root_md5"] == ROOT and m["version"] == "2.57.1.98858", "wrong game content")
    item, = [v for v in m["members"] if v["casc_path"] == path]
    data = (directory / "members.private" / path).read_bytes()
    require((len(data), md5(data).hexdigest(), sha256(data).hexdigest()) ==
            (item["bytes"], item["casc_content_md5"], item["sha256"]), "member changed")
    return data, [len(data), item["sha256"]]


def function(source, name):
    part = re.search(r"^(?:bool|void|int) libUIUI_(?:gf_|gt_)" + name +
                     r"\b[^\n{]*\{\n(.*?)\n\}", source, re.S | re.M)
    require(part, "missing " + name)
    return part[1]


def xml_frame(doc, name):
    found = doc.findall("Frame[@name='" + name + "']")
    require(len(found) == 1, "missing or ambiguous frame " + name)
    return found[0]


def verify(galaxy, layouts, topbar, descriptors):
    pins = {}
    data, pins[UI] = read_member(galaxy, UI)
    script = data.decode("utf-8-sig").replace("\r\n", "\n")
    header_path = UI.replace("uilib.galaxy","uilib_h.galaxy")
    header_raw, pins[header_path] = read_member(galaxy,header_path)
    header = header_raw.decode("utf-8-sig").replace("\r\n","\n")
    old_constants = dict(re.findall(r"^const (?:int|fixed) libUIUI_gv_deathTimerPanel_(\w+) = ([0-9.]+);",header,re.M))
    require(old_constants.get("MaxFrameCount") == "10" and old_constants.get("GroupTimeDifferentialNormal_C") == "6.0"
            and old_constants.get("GroupTimeDifferentialArena_C") == "2.0", "death frame constants changed")
    require("int[libUIUI_gv_deathTimerPanel_MaxFrameCount + 1] lv_frames;" in header and
            "bool[libCore_gv_bALMaxPlayers + 1] lv_slideOut;" in header and
            "timer lv_deathTimerFrameDeathTimer;" in header and
            "libUIUI_gs_DeathTimerFrame[libCore_gv_bALMaxTeams + 1][libUIUI_gv_deathTimerPanel_MaxFrameCount + 1]" in header,
            "missing per-team frame state or per-player disclosure flag")
    frames = {}
    for name in ("gameui", "partyframe", "friendlyabilitytargethelper", "heroleaderpanel",
                 "deathtimer", "topbar", "consolepanel"):
        path = CORE + "ui/layout/ui/" + name + ".stormlayout"
        data, pins[path] = read_member(topbar if name in ("topbar", "consolepanel") else layouts, path)
        frames[name] = ET.fromstring(data)
    path = CORE + "triggerlibs/nativelib.triggerlib"
    data, pins[path] = read_member(layouts, path)
    constants = {e.findtext("Identifier"): e.findtext("Value") for e in ET.fromstring(data).iter("Element")
                 if e.get("Type") == "PresetValue" and e.findtext("Identifier") in ("MouseEnter", "MouseExit")
                 and (e.findtext("Value") or "").startswith("c_triggerControlEventType")}
    require(constants == {x: "c_triggerControlEventType" + x for x in ("MouseEnter", "MouseExit")}, "wrong presets")

    party = function(script, "UIInitializePartyFrameUI_Func")
    head, rest = party.split("lv_teamIndex = 1;", 1)
    team, hero = rest.split("lv_heroIndex = 1;", 1)
    starts, teams, heroes = [HOOK.findall(part) for part in (head, team, hero)]
    duplicates = [h for h, n in Counter(heroes).items() if n > 1]
    require(len(starts) == 4 and len(teams) == 14 and len(heroes) == 42 and
            len(duplicates) == 1 and '"HeroicTalentCooldownLabel"' in duplicates[0],
            "unexpected party frame construction")
    cooldown = re.findall(r'("HeroicTalentCooldownLabel"\);)(.*?)("HeroicTalentCooldownLabel"\);)',hero,re.S)
    require(len(cooldown) == 1 and "lv_currentPanelLayer" not in cooldown[0][1].replace(
            'DialogControlHookup(lv_panels[lv_currentPanelLayer]', ''), "duplicate path parent changed")
    require('"PartyFrameTopPanel/XPContributionHitTestFrame"' in starts[3] and
            '"PartyAlertButton"' in heroes[4] and
            'lv_heroRosterIndex = ((lv_teamIndex - 1) * libCore_gv_bALMaxPlayersOnATeam + lv_heroIndex)' in hero,
            "roster / control order changed")
    require('SetDialogItemUnit(libUIUI_gv_uIPartyFrame.lv_heroPartyButton[lv_rosterSlot], libGame_gv_players[lp_player].lv_heroUnit, PlayerGroupAll())' in script,
            "missing unit binding")
    inst = frames["gameui"].find(".//Frame[@name='PartyFramePanel'][@template='PartyFrame/PartyFrameOverview']")
    require(inst is not None, "party frame not visible in main layout tree")
    layout = frames["partyframe"]
    for team_id in (1, 2):
        overview = layout.find(".//Frame[@name='Team" + str(team_id) + "HeroOverview']")
        require(overview is not None and all(overview.find("Frame[@name='HeroOverview" + str(i) + "']") is not None
                for i in range(1, 6)), "missing five party rows")
    alert = xml_frame(layout, "HeroAlertFrameTemplate")
    require(alert.get("type") == "UnitTargetFrame" and alert.find("AllowUnitClicks").get("val") == "true",
            "wrong alert template")
    require(layout.find(".//Frame[@name='PartyAlertButton'][@template='PartyFrame/HeroAlertFrameTemplate']") is not None,
            "wrong alert instance")
    require({e.get("event") for e in layout.iter("Event") if e.get("frame") == "$TopBarPanelTemplate/XPContributionHitTestFrame"}
            >= {"OnMouseEnter","OnMouseExit"}, "missing XP hover animations")

    helper = function(script,"UIInitializeTargetingHelperPanel_Func")
    registered = re.findall(r'TriggerAddEventDialogControl\(.*?c_playerAny, libUIUI_gv_uITargetingHelperPanel\.lv_heroTargetFrames\[(\d)\], c_triggerControlEventTypeMouse(Enter|Exit)\)',helper)
    require(set(registered) == {(str(n), side) for n in range(1,6) for side in ("Enter","Exit")} and
            len(registered)==10 and script.count("TriggerExecute(libUIUI_gt_UIInitializeTargetingHelperPanel,") == 1 and
            len(HOOK.findall(helper))==6, "helper registration changed")
    stats = function(script, "UIInitializeTabScreenPanel_Func")
    require(len(HOOK.findall(stats.split("lv_i = 1;",1)[1])) == 7, "unexpected tab row count")
    dt = frames["deathtimer"]
    for side in ("Left", "Right"):
        form = xml_frame(dt, side+"SideTeamDeathTimerTemplate")
        require([e.get("name") for e in form.findall("Frame") if (e.get("name") or "").startswith("HeroFrame")]
                == ["HeroFrame"+str(n) for n in range(1,11)], "old layout structure differs")
    bar = xml_frame(dt,"DeadPlayerTimerBarTemplate")
    require(bar.find("Frame[@name='PortraitImage']/AcceptsMouse").get("val") == "true", "old hotspot missing")
    for n in range(2,11):
        animation = bar.find("Animation[@name='SlideOut"+str(n)+"']")
        require(animation is not None and ("Collapse"+str(n),"DirectionReverse,Play") in
                [(x.get("event"), x.get("action")) for x in animation.findall("Event")], "collapse animation missing")
    require(not HOOK.findall(function(script,"DeathTimerPanelInitialize_Func")), "old panel now hooks controls")
    for side in ("Enter","Exit"):
        name = "DeathTimerPanelDeathTimerFrameMouse" + side
        require("TriggerAddEventDialogControl" not in function(script,name+"_Init") and
                f"TriggerEnable(libUIUI_gt_{name}, false)" in function(script,name+"_Init") and
                "SlideGroup" not in function(script,name+"_Func") and "CollapseGroup" not in function(script,name+"_Func"),
                "old hover registration or handler changed")
    for name in ("DeathTimerPanelGetFreeFrameIndexForTeam", "DeathTimerPanelGetFreeGroupForTeam",
                 "DeathTimerPanelFindAppropriateGroupForFrame"):
        require(function(script,name).strip().endswith("return 0;"), "former allocator changed")
    for page in ("gameui","topbar","consolepanel"):
        require(not any((e.get("template") or "").startswith("DeathTimer/") for e in frames[page].iter("Frame")),
                "legacy timer directly instantiated in main panels")
    descriptor_path = CORE + "ui/layout/descindex.stormlayout"
    data, pins[descriptor_path] = read_member(descriptors, descriptor_path)
    declared = {x.get("path","").lower() for x in ET.fromstring(data).iter("Include")}
    require({"ui/layout/ui/deathtimer.stormlayout","ui/layout/ui/partyframe.stormlayout",
             "ui/layout/ui/friendlyabilitytargethelper.stormlayout"} <= declared, "templates not registered in Core")
    require("DialogControlCreateInPanelFromTemplate(libUIUI_gv_killLogPanel, c_triggerControlTypePanel," in script,
            "named-template control factory changed")
    scans = [e["casc_path"] for e in json.loads((galaxy/"members.json").read_bytes())["members"]
             if e["casc_path"].endswith(".galaxy")]
    for path in scans:
        raw,_ = read_member(galaxy, path)
        require(b"DeathTimer/" not in raw and b"SideTeamDeathTimerTemplate" not in raw,
                "old named template now invoked in a scanned script")
    names = ("DeathTimerPanelRegisterDeath", "DeathTimerPanelUnregisterDeath", "DeathTimerPanelUnregisterTimer",
             "DeathTimerPanelPlayerDeathTimerChanges", "DeathTimerPanelSlideGroupOutForPlayer",
             "DeathTimerPanelCollapseGroupForPlayer")
    for name in names:
        body = function(script, name)
        require(not re.search(r'\b[A-Za-z_]\w*\s*\(',body) and ';' not in body,
                "legacy action is not empty")
    row_size = len(set(heroes))
    stride = len(teams) + 5 * row_size
    layouts_by_root = {}
    for first in (553,563):
        layouts_by_root[str(first)] = {
            "xp_hit_test":first+3,
            "party_alert_buttons":[[first+len(starts)+len(teams)+4+stride*t+row_size*r for r in range(5)] for t in range(2)]}
    return dict(root=ROOT, member_pins=pins, native_editor_symbols=constants, pre_team_calls=len(starts),
                team_prefix_calls=len(teams), hero_calls=len(heroes), unique_hero_paths=row_size,
                overlapping_path="HeroicTalentPanel/HeroicTalentCooldownLabel", team_stride=stride,
                conditional_layouts_by_panel_id=layouts_by_root, tab_stats_hooks_per_player=7,
                target_helper_shared_positions=5, obsolete_death_portraits_per_team=10,
                current_script_members_checked_for_old_templates=len(scans),
                dormant_template_factory="DialogControlCreateInPanelFromTemplate",
                old_empty_galaxy_actions=list(names), retained_98858_header_constants=old_constants,
                old_qualified_input_rows=0)


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("galaxy","layouts","topbar","descriptors","report"):
        cli.add_argument(key,type=Path)
    args=cli.parse_args()
    result=verify(args.galaxy,args.layouts,args.topbar,args.descriptors)
    args.report.write_bytes((json.dumps(result,indent=2)+"\n").encode())
