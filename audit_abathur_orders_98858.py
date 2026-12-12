"""Independently rebuild and cold-check TEN's Abathur selection and ability attempts."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import replace
import json
from pathlib import Path

from encoders import encode_game_events as named_encode, encode_tracker_events
from literal_inputs_98785 import SOURCE, check, digest, pinned
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import Choice, GameEvent, encode_game_events, iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from snapshot_wire import terrain
from verify_signed_tracker import frames
from well_resources_98785 import WELLS

CONTROL = "ad75b0a30e029c9b3c25a9bb3f89ac2a2ed6a9144ea0c5e3587475fc68ae2868"
LINKS = {165:188, 166:199, 170:200, 171:201, 172:202, 173:154}
INSTANT = {188,200,201}
PILOT = {
    "HeroGreymane": (807,614), "HeroKaelthas": (827,632), "TownCannonTowerL2": (531,294),
    "TownTownHallL2": (569,324), "KingsCore": (595,336)
}
PARENT = "0f41b6573387e4f0aa3028ea40b4449f167270500625b63b41bb8b199a4c4dcb"
OPENING = "5561ee2827766bf6be4793adf2df06e8c4fa4b40ed45523debe6bf95c20f43b6"


def pair(row):
    return row["m_unitTagIndex"], row["m_unitTagRecycle"]


def point(pos):
    return pos["x"], pos["y"], pos["z"]


def prior(folder, wire_pin, index_pin):
    wire = pinned(folder/"game-inputs.private.bin", *wire_pin)
    ledger = json.loads(pinned(folder/"ordinals.private.json", *index_pin))
    tick = 0
    selected = {}
    for (i,t,k), frame in zip(ledger, iter_game_events(wire), strict=True):
        event = frame.event
        tick += event.delta
        check((tick,event.event_id)==(t,k), "Earlier event boundaries differ")
        if k==27 and event.user_id==8 and event.payload[1] and event.payload[1][0] in LINKS.values():
            check(i not in selected, "Duplicate prior event")
            selected[i] = (t,event.payload)
    return selected


def read_match(path, modern, plane=None):
    key, n, build, bits = (CONTROL,1319576,98858,22) if modern else (SOURCE,635140,41810,18)
    p = target_protocol() if modern else load_protocol(41810)
    pinned(path,n,key)
    with closing(MPQArchive(path)) as arc:
        header = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = header["m_version"]
        check((v["m_build"],v["m_baseBuild"],header["m_dataBuildNum"])==(build,)*3, "Wrong match")
        if modern:
            check(header["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Wrong current content root")
        lobby = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]
        raw = read_member(arc,"replay.game.events")
        tracker = read_member(arc,"replay.tracker.events")
    slot, = [s for s in lobby["m_slots"] if s["m_hero"]==b"Abathur"]
    uid = slot["m_userId"]
    records = frames(tracker,p)
    rows = [r for r,*_ in records]
    owner, = [r["m_playerId"] for r in rows if r["_eventid"]==9 and r["m_userId"]==uid]
    hero, = [r for r in rows if r.get("m_unitTypeName")==b"HeroAbathur" and r["_eventid"]==1]
    check(hero["m_controlPlayerId"]==hero["m_upkeepPlayerId"]==owner and slot["m_control"]==2,
          "Actor or controller mismatch")
    until = [r["_gameloop"] for r in rows if r.get("m_eventName")==b"TalentChosen"
             and any(s["m_value"]==b"AbathurSymbioteHivemind" for s in r["m_stringData"])]
    check(until==([16394] if modern else []), "Unexpected secondary generation policy")
    cutoff = until[0] if until else rows[-1]["_gameloop"]+1
    life = timeline(rows)
    sym = {pair(r) for r in rows if r.get("m_unitTypeName")==b"AbathurSymbiote"
           and r["_eventid"]==1 and r["m_controlPlayerId"]==owner}
    clean, kills = set(), Counter()
    cells = defaultdict(list)
    for r, prev, off, size in records:
        tick, kind = r["_gameloop"],r["_eventid"]
        if tick>=cutoff or kind not in (1,2):
            continue
        key = pair(r)
        if kind==1 and r["m_controlPlayerId"]==owner:
            cells[r["m_unitTypeName"],tick].append((r["m_x"],r["m_y"]))
        elif kind==2:
            killer = r["m_killerUnitTagIndex"],r["m_killerUnitTagRecycle"]
            if key in sym and killer==(None,None) and r["m_killerPlayerId"] is None:
                clean.add((key,tick))
            if killer in sym and r["m_killerPlayerId"]==owner:
                state = at(life[key],tick-1)
                if state and state[3] and state[2]==12-slot["m_teamId"]:
                    kills[killer,tick]+=1
            elif key not in sym:
                continue
        else:
            continue
        check(encode_tracker_events([dict(r,_gameloop=tick-prev)],p)==tracker[off:off+size],
              "Tracker evidence changed")
    intervals = {}
    for key in sym:
        start, end = life[key]
        check(start[1:]==("AbathurSymbiote",owner,True) and end[1:]==("AbathurSymbiote",owner,False),
              "Symbiote ownership transition")
        for t in range(start[0]+1, min(cutoff,end[0])):
            check(t not in intervals,"Competing live Symbiotes")
            intervals[t]=key
    selected = set()
    hero_word = (pair(hero)[0]<<bits)+pair(hero)[1]
    issues = []
    first = None
    cursor = prev = 0
    per_tick = Counter()
    physical = bytearray()
    others = defaultdict(set)
    for i,r in enumerate(p.decode_replay_game_events(raw)):
        tick,k,user = r["_gameloop"],r["_eventid"],r["_userid"]["m_userId"]
        size, remainder = divmod(r["_bits"],8)
        check(size>0 and not remainder and cursor+size<=len(raw), "Bad source frame")
        frame = raw[cursor:cursor+size]
        cursor += size
        delta, prev = tick-prev, tick
        if tick>=cutoff:
            continue
        snap = r.get("m_target") if k==105 else r.get("m_data",{}).get("TargetUnit")
        if snap and user!=uid:
            others[tick,snap["m_tag"]].add(point(snap["m_snapshotPoint"]))
        if user!=uid or k not in (27,28,29):
            continue
        check(k!=29 and named_encode([dict(r,_gameloop=delta)],p)==frame,"Different physical command")
        if modern:
            physical.extend(frame)
        if k==28:
            change = r["m_delta"]
            check(r["m_controlGroupId"]==10,"Different selection bank")
            mask = change["m_removeMask"]
            if "Mask" in mask:
                width, remove = mask["Mask"]
                check(0<width<=3 and remove<1<<width,"Out-of-range selection mask")
                selected = {word for bit,word in enumerate(sorted(selected)) if not (remove>>bit)&1}
            elif mask=={"ZeroIndices":[]}:
                selected.clear()
            else:
                check(mask=={"None":None},"Unrecognized selection operation")
            selected.update(change["m_addUnitTags"])
            if first is None:
                group, = change["m_addSubgroups"]
                check(selected=={hero_word} and change["m_addUnitTags"]==[hero_word]
                      and mask=={"None":None} and change["m_subgroupIndex"]==0 and
                      group==dict(m_unitLink=493 if modern else 60,m_count=1,m_subgroupPriority=1,
                                  m_intraSubgroupPriority=1),"Unexpected selection")
                first = i,tick
            continue
        per_tick[tick]+=1
        active = intervals.get(tick)
        primary = at(life[pair(hero)],tick)
        if not primary or not primary[3] or primary[0]>=tick or hero_word not in selected:
            continue
        if active and (active[0]<<bits)+active[1] not in selected:
            continue
        issues.append((i,tick,r,active))
    check(cursor==len(raw) and first,"Incomplete original inputs")
    if modern:
        check(encode_game_events([x.event for x in iter_game_events(bytes(physical))])==physical,
              "Current physical input readback differs")
    valid, stats = {}, Counter()
    damage = []
    by_gen = defaultdict(list)
    births = Counter()
    for i,t,r,active in issues:
        if active:
            by_gen[active].append(r)
        a = r["m_abil"]
        if not a:
            continue
        link = a["m_abilLink"] if modern else LINKS.get(a["m_abilLink"])
        if link not in LINKS.values() or bool(active)!=(link not in (154,199)):
            continue
        if a["m_abilCmdIndex"]!=0 or a["m_abilCmdData"] is not None or any(
                r.get(f) is not None for f in ("m_unitGroup","m_vector","m_otherUnit")):
            continue
        if link in INSTANT:
            check(r["m_data"]=={"None":None}, "Different instant action")
            if link==188:
                check((active,t+1) in clean, "Release without matching clean death")
            if link==201 and kills[active,t]>=2 and per_tick[t]==1:
                history = by_gen[active]
                if len(history)<=2 and all(evt["m_data"]=={"None":None} and evt["m_abil"] for evt in history):
                    damage.append((t,kills[active,t]))
            target = Choice(0,None)
        elif link in (154,202):
            xyz = point(r["m_data"]["TargetPoint"])
            if link==154 and per_tick[t]==1 and cells[b"AbathurToxicNest",t]==[(xyz[0]//4096,xyz[1]//4096)]:
                births[link]+=1
            target = Choice(1,xyz)
        else:
            unit = r["m_data"]["TargetUnit"]
            xyz = point(unit["m_snapshotPoint"])
            if per_tick[t]!=1 or cells[b"AbathurSymbiote",t+1]!=[(xyz[0]//4096,xyz[1]//4096)]:
                continue
            births[link]+=1
            if modern:
                target = None
            else:
                ident = divmod(unit["m_tag"],1<<18)
                state = at(life[ident],t)
                if not state or not state[3] or state[1] not in PILOT:
                    continue
                name = state[1]
                if name.startswith("Hero") and others[t,unit["m_tag"]]!={xyz}:
                    continue
                if name.startswith("Hero") and plane.sample(xyz[0],xyz[1])!=(xyz[2],0):
                    continue
                src_label, label = PILOT[name]
                check(unit["m_snapshotUnitLink"]==src_label and unit["m_targetUnitFlags"]==111
                      and unit["m_timer"]==0 and unit["m_snapshotControlPlayerId"]==
                      unit["m_snapshotUpkeepPlayerId"]==state[2], "Attachment identity mismatch")
                target = Choice(2,(111,0,(ident[0]<<22)+ident[1],label,state[2],state[2],xyz))
        flags = 0x100 if link not in INSTANT else (0x80100 if modern else 0x100100)
        check(r["m_cmdFlags"]==flags and 1<=r["m_sequence"]<=2**32,"Unsupported issue")
        out_flags = 0x80100 if link in INSTANT else 0x100
        valid[i] = (t,(out_flags,(link,0,None),target,None,r["m_sequence"],None,None))
        stats[link]+=1
    return first, uid, pair(hero), valid, dict(actions=stats,nests=births[154],attachments=births[199],
                                             spike_multi_kills=damage)



def compare(wire, ledger, rows, expected):
    check(ledger==expected, "Different physical ordinals")
    check(encode_game_events(rows)==wire, "Native target bytes differ")
    check([f.event for f in iter_game_events(wire)]==rows, "Cold target readback differs")


def audit(a):
    earlier = prior(a.previous,
        (187576,"c6de2d85c7628295ca5ccabc33cdd073310443c176ff6c224baad428590a0d3c"),
        (346131,"333b27c9c95572562d87ac36874ab7c72d81ddcc6c4640842a0a8d42fdd97ff6"))
    instant = prior(a.instants,
        (2415,"bbfdfed280db54dff707168a4bb04c0785f224925f684f4730d95374c58c504e"),
        (2707,"82eb8596ad90de0e1f3d97281ee092bafb23865dbf86ffa0ea942f4cf4812b17"))
    check(len(earlier)==222 and len(instant)==166 and not earlier.keys() & instant.keys(), "Prior orders overlap")
    old = {**earlier,**instant}
    pinned(a.wells,2240899,WELLS)
    first, uid, hero, valid, source = read_match(a.source,False,terrain(a.wells))
    check(uid==8 and first==(397,76) and hero==(178,1),"Opening player differs")
    missing = old.keys()-valid.keys()
    check(valid.keys()<=old.keys() and missing=={71533,71902} and
          all(old[i][1][1][0]==199 for i in missing), "Prior and independently chosen source ordinals differ")
    changes = Counter()
    for i,(t,payload) in valid.items():
        prev_t, before = old[i]
        check(t==prev_t and payload[1:]==before[1:], "Distinct ability, target, parameters or sequence")
        changes[(before[0],payload[0])]+=1
    print("Source and earlier orders agree",len(valid),flush=True)
    _,_,_,_,current = read_match(a.reference,True)
    check(source["spike_multi_kills"] and current["spike_multi_kills"]
          and min(source["nests"],current["nests"],source["attachments"],current["attachments"])>1
          and current["actions"].keys()==source["actions"].keys(), "Missing physical action witness")
    prefix = pinned(a.tracker,19219,OPENING)
    actor, = [r for r in target_protocol().decode_replay_tracker_events(prefix)
              if r.get("m_unitTypeName")==b"HeroAbathur"]
    check(pair(actor)==hero and actor["m_controlPlayerId"]==actor["m_upkeepPlayerId"]==9,
          "Opening projected identity differs")
    occupied = {i for i,t,k in json.loads(pinned(a.parent/"ordinals.private.json",372774,PARENT))}
    check(len(occupied)==22619 and first[0] not in occupied and not occupied.intersection(valid),
          "Existing parent ordinal replaced")
    index = [[first[0],first[1],28]]
    selection = (10,(0,Choice(0,None),((493,1,1,1),),((hero[0]<<22)+hero[1],)))
    events = [GameEvent(first[1],uid,28,selection)]
    previous = first[1]
    for i,(t,payload) in sorted(valid.items()):
        index.append([i,t,27])
        events.append(GameEvent(t-previous,uid,27,payload))
        previous=t
    wire = (a.branch/"game-inputs.private.bin").read_bytes()
    ledger = (a.branch/"ordinals.private.json").read_bytes()
    expected = json.dumps(index,separators=(",",":")).encode()
    compare(wire,ledger,events,expected)
    mutations = []
    for field in ("sequence","previous_flags","target_point","attachment_generation","issuer","ordinal"):
        altered = events.copy()
        bad_index = ledger
        j = next(j for j,r in enumerate(events) if r.event_id==27 and
                 r.payload[1][0]==(199 if field=="attachment_generation" else 154))
        row = events[j]
        body = list(row.payload)
        if field=="sequence":
            body[4]+=1
        elif field=="previous_flags":
            body[0]=old[index[j][0]][1][0]
        elif field=="target_point":
            x,y,z = body[2].value
            body[2]=Choice(1,(x+1,y,z))
        elif field=="attachment_generation":
            target = list(body[2].value)
            target[2]+=1
            body[2]=Choice(2,tuple(target))
        elif field=="issuer":
            row=replace(row,user_id=uid-1)
        elif field=="ordinal":
            bad_index = json.dumps([[first[0]-1,first[1],28],*index[1:]],separators=(",",":")).encode()
        altered[j]=replace(row,payload=tuple(body))
        encoded = encode_game_events(altered)
        check([f.event for f in iter_game_events(encoded)]==altered, "Mutation has invalid grammar")
        try:
            compare(encoded,bad_index,events,expected)
        except ValueError:
            mutations.append(field)
        else:
            raise ValueError("Mutation accepted")
    return dict(original=SOURCE,control=CONTROL,source_evidence=source,current_evidence=current,
                earlier_orders_compared=len(valid),earlier_attachment_ordinals_excluded=sorted(missing),
                matched_fields_except_flags=len(valid),
                flag_changes=[dict(previous=hex(k),current=hex(v),orders=n) for (k,v),n in sorted(changes.items())],
                selection_ordinal=first[0],events=len(events),wire_sha256=digest(wire),wire_bytes=len(wire),
                index_sha256=digest(ledger),index_bytes=len(ledger),rejected_mutations=mutations,
                parent_overlap=0,execution_verified=False,sync_records_added=0)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source","reference","wells","previous","instants","tracker","parent","branch","output"):
        cli.add_argument(key,type=Path)
    args = cli.parse_args()
    result = audit(args)
    with args.output.open("xb") as file:
        file.write((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    print(json.dumps(result))
