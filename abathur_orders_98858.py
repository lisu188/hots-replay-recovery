"""Translate selected Abathur inputs from the original TEN match using an Alterac Pass reference."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from click_controls_98858 import BUILD, ROOT, catalog_files
from encoders import encode_game_events, encode_tracker_events
from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from point_sessions_98858 import verify_map
from protocol_loader import load_protocol
from repair_command_flags import delete_zero_bit
from repair_r8_command_sequences import encode_physical, iter_frames
from symbiote_release_98785 import ABILITY, simple, tracker_state
from symbiote_stab_98785 import MONSTER, STAB, SYM, XML
from unit_updates_98858 import geometry, json_report, reconstruct

REFERENCE = "ad75b0a30e029c9b3c25a9bb3f89ac2a2ed6a9144ea0c5e3587475fc68ae2868"
INDEX = (372774, "0f41b6573387e4f0aa3028ea40b4449f167270500625b63b41bb8b199a4c4dcb")
TRACKER = (19219, "5561ee2827766bf6be4793adf2df06e8c4fa4b40ed45523debe6bf95c20f43b6")
NEST = "AbathurToxicNest"
BURST = SYM+"SpikeBurst"
SHIELD = SYM+"Carapace"
CARD = {STAB:"Ability1", BURST:"Ability2", SHIELD:"Ability3", ABILITY:"Heroic"}
ACTIONS = {**CARD, SYM:"Ability1", NEST:"Ability2"}
HERO = "HeroAbathur"


def check_card(catalogs, gate, wells):
    verify_map(gate, wells)
    xml, = [v for k,v in catalog_files(catalogs).items() if k.endswith("/abathurdata.xml")]
    root = ET.fromstring(pinned(xml,309244,XML))
    for action,slot in ACTIONS.items():
        actor = SYM if action in CARD else HERO
        button = f"CUnit[@id='{actor}']/CardLayouts/LayoutButtons[@Slot='{slot}'][@AbilCmd='{action},Execute']"
        kind = "CAbilEffectTarget" if action in (SYM, STAB, NEST) else "CAbilEffectInstant"
        check(root.find(button) is not None and root.find(f"{kind}[@id='{action}']") is not None,
              "Altered Abathur ability or button")
    with closing(MPQArchive(wells)) as arc:
        for path in read_member(arc,"(listfile)").decode().splitlines():
            if path.lower().startswith("base.stormdata\\gamedata\\") and path.lower().endswith(".xml"):
                for node in ET.fromstring(read_member(arc,path)):
                    if node.get("id") in {*ACTIONS,HERO}:
                        check(not node.tag.startswith("CAbil") and node.find("CardLayouts") is None,
                              "Map changes an examined command")


def tag(row):
    return row["m_unitTagIndex"],row["m_unitTagRecycle"]


def read_match(path, modern):
    key, size, build = (REFERENCE,1319576,BUILD) if modern else (SOURCE,635140,41810)
    p = target_protocol() if modern else load_protocol(41810)
    pinned(path,size,key)
    with closing(MPQArchive(path)) as arc:
        header = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = header["m_version"]
        check([v["m_build"],v["m_baseBuild"],header["m_dataBuildNum"]] == [build]*3
              and (not modern or header["m_ngdpRootKey"]["m_data"].hex()==ROOT),"Wrong build or content")
        lobby = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        raw = read_member(arc,"replay.game.events")
        track = read_member(arc,"replay.tracker.events")
    user, owner, lives = tracker_state(p,track,lobby)
    events = list(p.decode_replay_tracker_events(track))
    primary, = [r for r in events if r["_eventid"]==1 and r["m_unitTypeName"]==HERO.encode()
                and r["m_controlPlayerId"]==owner and r["_gameloop"]<=82]
    limits = [r["_gameloop"] for r in events if r.get("m_eventName")==b"TalentChosen"
              and any(v["m_key"]==b"PlayerID" and v["m_value"]==owner for v in r["m_intData"])
              and any(v["m_value"]==b"AbathurSymbioteHivemind" for v in r["m_stringData"])]
    check(len(limits)==int(modern),"Unexpected secondary Symbiote policy")
    until = limits[0] if limits else events[-1]["_gameloop"]+1
    births = defaultdict(list)
    kills = Counter()
    identities = timeline(events)
    own = {life.key for life in lives}
    prev = offset = 0
    for r in events:
        t = r["_gameloop"]
        n, tail = divmod(r["_bits"],8)
        check(n and not tail,"Invalid tracker boundary")
        keep = False
        if r["_eventid"]==1 and r["m_controlPlayerId"]==owner and t<until:
            name = r["m_unitTypeName"].decode()
            if name in (NEST,SYM):
                births[t,name].append((r["m_x"],r["m_y"]))
                keep = True
            check(not modern or name!=MONSTER,"Monstrosity in control")
        if r["_eventid"]==2 and t<until and r["m_killerPlayerId"]==owner:
            killer = r["m_killerUnitTagIndex"],r["m_killerUnitTagRecycle"]
            if killer in own:
                victim = at(identities[tag(r)],t-1)
                if victim and victim[3] and victim[2]==12-lobby[owner-1]["m_teamId"]:
                    kills[killer,t] += 1
                keep = True
        if keep:
            check(encode_tracker_events([dict(r,_gameloop=t-prev)],p)==track[offset:offset+n],
                  "Tracker witness does not reproduce physical frame")
        prev, offset = t, offset+n
    check(offset==len(track),"Incomplete tracker")
    return p,raw,user,owner,lives,primary,identities,until,births,kills


def observe(path, modern):
    p,raw,user,owner,lives,hero,states,limit,births,kills = read_match(path,modern)
    bits = 22 if modern else 18
    hero_word = (hero["m_unitTagIndex"]<<bits) | hero["m_unitTagRecycle"]
    selected = set()
    initial = None
    commands = []
    by_user = defaultdict(set)
    issued = Counter()
    native_checks = []
    physical = bytearray()
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        t,uid,k = r["_gameloop"],r["_userid"]["m_userId"],r["_eventid"]
        if t>=limit:
            continue
        if k==27 and r["m_abil"]:
            by_user[r["m_abil"]["m_abilLink"]].add(uid)
        if uid!=user or k not in (27,28,29):
            continue
        check(k!=29 and encode_physical(p,r,prev)==frame,"Unexpected group action or physical frame")
        if modern:
            native_checks.append(native_row(r,prev,p))
            physical.extend(frame)
        if k==28:
            delta = r["m_delta"]
            check(r["m_controlGroupId"]==10,"Different selection bank")
            selected = set(remove_items(sorted(selected),delta["m_removeMask"])) | set(delta["m_addUnitTags"])
            if initial is None:
                check(selected=={hero_word} and delta["m_removeMask"]=={"None":None} and
                      delta["m_addUnitTags"]==[hero_word] and delta["m_subgroupIndex"]==0 and
                      hero["_gameloop"]<t,"Wrong opening selection")
                initial = i,strip(r)
            continue
        issued[t] += 1
        active = [life for life in lives if life.born<t<life.died]
        check(len(active)<=1,"Competing live Symbiotes")
        life = active[0] if active else None
        if life and ((life.key[0]<<bits)|life.key[1]) not in selected:
            continue
        state = at(states[tag(hero)],t)
        if hero_word not in selected or not state or state[1:]!=(HERO,owner,True) or state[0]>=t:
            continue
        commands.append((i,strip(r),life))
    if modern:
        check(native_encode(native_checks)==physical,"Native frames do not reproduce control")
    check(initial is not None,"Absent hero selection")
    endings, instants, points = Counter(), Counter(), Counter()
    attached, nests = Counter(), Counter()
    evidence = defaultdict(list)
    choices = defaultdict(list)
    for i,r,life in commands:
        t = r["_gameloop"]
        a = r["m_abil"]
        if life:
            evidence[life.key].append(r)
        if not a or a["m_abilCmdIndex"]!=0 or a["m_abilCmdData"] is not None or r["m_otherUnit"] is not None or (
                r["m_unitGroup"] is not None or r.get("m_vector") is not None or type(r["m_sequence"]) is not int):
            continue
        link = a["m_abilLink"]
        if life and simple(r):
            instants[link] += 1
            if life.died==t+1 and not life.killer_reported:
                endings[link] += 1
        elif life and "TargetPoint" in r["m_data"]:
            points[link] += 1
        elif not life and "TargetPoint" in r["m_data"]:
            pt = r["m_data"]["TargetPoint"]
            if issued[t]==1 and births[t,NEST]==[(pt["x"]//4096,pt["y"]//4096)]:
                nests[link] += 1
        elif not life and "TargetUnit" in r["m_data"]:
            pt = r["m_data"]["TargetUnit"]["m_snapshotPoint"]
            if issued[t]==1 and births[t+1,SYM]==[(pt["x"]//4096,pt["y"]//4096)]:
                attached[link] += 1
            else:
                continue
        else:
            continue
        choices[link,life is not None].append((i,r))
    cancel, = [k for k,n in instants.items() if n>1 and endings[k]==n]
    stab, = points
    nest, = nests
    attach, = attached
    bursts = []
    for (generation,t),count in kills.items():
        if count<2:
            continue
        actions = [r for r in evidence[generation] if r["_gameloop"]<=t]
        same = [r for r in actions if r["_gameloop"]==t]
        if len(same)==1 and all(simple(r) for r in actions) and len(actions)<=2:
            bursts.append((t,count,same[0]["m_abil"]["m_abilLink"]))
    damage, = {link for _,_,link in bursts}
    shield, = set(instants)-{damage,cancel}
    links = {ABILITY:cancel, STAB:stab, NEST:nest, SYM:attach, BURST:damage, SHIELD:shield}
    check(len(set(links.values()))==6 and min(nests[nest],attached[attach])>=2,"Missing physical ability anchors")
    actions = {}
    flags = {}
    for name,link in links.items():
        check(by_user[link]=={user},"Different player issued observed link")
        actions[name] = choices[link,name in CARD]
        flags[name], = {r["m_cmdFlags"] for _,r in actions[name]}
    stats = dict(sha256=digest(path.read_bytes()), links=links, flags=flags,
                 candidates={k:len(v) for k,v in actions.items()}, clean_cancels=endings[cancel],
                 toxic_nest_exact_births=nests[nest], next_loop_attachments=attached[attach],
                 double_kills=bursts, excluded_from_loop=limit if modern else None)
    return actions, initial, hero, stats


def opening(old, current, birth, tracker, p):
    ordinal, row = old
    expected = current[1]["m_delta"]
    target, = [e for e in p.decode_replay_tracker_events(pinned(tracker,*TRACKER))
               if e["_eventid"]==1 and e["m_unitTypeName"]==HERO.encode()]
    check(all(birth[k]==target[k] for k in ("m_controlPlayerId","m_upkeepPlayerId","_gameloop","m_x","m_y"))
          and tag(birth)==tag(target),"Original and projected Abathur generations differ")
    group, = row["m_delta"]["m_addSubgroups"]
    native, = expected["m_addSubgroups"]
    check(group["m_unitLink"]==60 and native["m_unitLink"]==493 and
          {**group,"m_unitLink":493}==native,"Opening subgroup mismatch")
    result = deepcopy(row)
    result["m_delta"]["m_addUnitTags"] = [(tag(target)[0]<<22)|tag(target)[1]]
    result["m_delta"]["m_addSubgroups"][0]["m_unitLink"] = native["m_unitLink"]
    return ordinal,result


def attachment_scopes(path):
    from unit_issues_98785 import gather
    ref = gather(path,REFERENCE,1319576,BUILD,None,target_build=BUILD,dragon_controls=())
    check(set(ref["spell"])=={(199,0,None,256,True,True,True)}, "Unexpected attachment signature")
    return {role:n for (role,flag,timer),n in ref["spell_roles"].items() if (flag,timer)==(111,0)}


def generate(a):
    check_card(a.catalogs,a.gate,a.wells)
    p = target_protocol()
    original, old_first, birth, old = observe(a.source,False)
    reference, new_first, _, current = observe(a.reference,True)
    check(old["links"]=={ABILITY:165,STAB:172,NEST:173,SYM:166,BURST:171,SHIELD:170}
          and current["links"]=={ABILITY:188,STAB:202,NEST:154,SYM:199,BURST:201,SHIELD:200},
          "Command witnesses and prior physical assignments differ")
    scopes = attachment_scopes(a.reference)
    binding,geo = geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
    issues = json_report(a.issues,10382,"171396339df7890662bf3292140911dd2129b742baf80f877f96cdfe99b2aa54")
    links = {k:v["type_link"] for k,v in issues["confirmed_source_snapshot_types"].items()}
    links["TownTownHallL2"] = json_report(a.forts,4365,
        "4078f1048a5a383568bf53f1a2c7272e15e4e7a1e59c1fe232dc4a81671ce831")["label"]
    updates = json_report(a.updates,11466,"c39c4c36b3f5bd52471eb6376a22699659919f2fd4245a64efdacdeb3fd5ce68")
    previous = {i for i,t,k in json.loads(pinned(a.parent/"ordinals.private.json",*INDEX))}
    initial,row = opening(old_first,new_first,birth,a.tracker,p)
    added = {initial:row}
    counts, rejected, targets = Counter(), Counter(), Counter()
    for action, entries in original.items():
        flags = current["flags"][action]
        check({delete_zero_bit(old["flags"][action],b) for b in range(9,15)}=={flags},
              "Recorded command flags disagree with the old flag transform")
        shapes = {tuple(r["m_data"]) for _,r in reference[action]}
        for i,r in entries:
            check(shapes=={tuple(r["m_data"])} and 1<=r["m_sequence"]<=2**32,"Unsupported target or sequence")
            cmd = {**r,"m_abil":{**r["m_abil"],"m_abilLink":current["links"][action]},
                   "m_cmdFlags":flags,"m_vector":None}
            if action==SYM:
                unit,snap = reconstruct(dict(r,m_target=r["m_data"]["TargetUnit"]),geo,links,updates["snapshot_witnesses"])
                if snap is None:
                    rejected[unit]+=1
                    continue
                role = "hero" if unit.startswith("Hero") else "structure"
                check(scopes.get(role,0)>0,"No matching current target role")
                targets[unit]+=1
                cmd["m_data"] = {"TargetUnit":snap}
            check(i not in added,"Repeated source ordinal")
            added[i] = cmd
            counts[action]+=1
    check(not previous.intersection(added),"Overlap with preceding composition")
    rows = [added[i] for i in sorted(added)]
    wire = encode_game_events(rows,p)
    native = [native_row(r,rows[j-1]["_gameloop"] if j else 0,p) for j,r in enumerate(rows)]
    check(native_encode(native)==wire and [f.event for f in iter_game_events(wire)]==native and
          [strip(r) for r in p.decode_replay_game_events(wire)]==rows,"Detached target encoding differs")
    index = json.dumps([[i,added[i]["_gameloop"],added[i]["_eventid"]] for i in sorted(added)],
                       separators=(",",":")).encode()
    result = dict(build=BUILD,root=ROOT,map_sha256=binding["map_sha256"],catalog_sha256=XML,
                  original=old,control=current,reference_sheet=27882,reference_map="Alterac Pass",
                  source_opening=initial,source_selection=60,target_selection=493,orders=counts,
                  current_attachment_scopes=scopes,attached_targets=targets,withheld_attachment_targets=rejected,
                  baseline=INDEX[1],rows=len(rows),wire_bytes=len(wire),wire_sha256=digest(wire),
                  index_bytes=len(index),index_sha256=digest(index),sync_added=0,execution_verified=False)
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        stage = Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(index)
        (stage/"receipt.json").write_bytes((json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
        check(not a.output.exists(),"Use a fresh destination")
        stage.rename(a.output)
    return result


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source","reference","catalogs","gate","wells","curve","issues","forts","updates","tracker","parent","output"):
        cli.add_argument(key,type=Path)
    result = generate(cli.parse_args())
    print(json.dumps({k:result[k] for k in ("orders","rows","wire_sha256","index_sha256")}))
