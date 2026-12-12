"""Recover state-zero closes immediately after projected held abilities."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from bounded_aim_98858 import boundary
from bounded_point_sequences_98858 import delta_rows
from encoders import encode_game_events
from fractional_slam_98858 import report_file
from hero_camera_lifetimes import recorded_histories
from hero_snapshot_orders_98858 import selected_orders
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from match_selections import timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import FAMILY, history
from point_sessions_98785 import strip
from point_sessions_98858 import verify_map
from repair_r8_command_sequences import encode_physical
from spaced_points_98858 import actor

BASE = (280863,"5aa73848ec667d557767f07bee58c7d2b07a6d15bd27dcfbfe15a7133469f28d")
INDEX = (442408,"56807faa10491aec9aa320192076a2aac13ebb50237c9cad016a7a33775009ff")
CONTROL = "adf62314e315f8deab2d4eac3794b575efa6a403b60bb02caeecbbd717423f22"
SUMMARY = "02550af210f658ab68ea55eef33e9b175057f829a1db4edd498ff565bcf61ebd"


MODES = {170:200,171:201,182:259,183:260,491:213,493:215}


def calibration(data):
    out = {}
    check(len(data["recordings"]) == 75,"Reference inventory")
    for prefix in ("direct","after_tap"):
        for delta in (1,2):
            stem = f"held_{prefix}_{delta}_bounded"
            total,by_mode = Counter(),Counter()
            for group in data["summary"].values():
                total.update(group.get(stem,{}))
                for link in MODES.values():
                    by_mode[link] += group.get(f"{stem}_mode_{link}",{}).get("cases",0)
            check(total["cases"] > total["absent"] and not total["wrong"] and not total["skipped_in_use"],
                  "Conflicting or missing control")
            games = {k:sum(bool(g["stats"].get(f"{stem}_mode_{k}",{}).get("cases"))
                           for g in data["recordings"].values()) for k in MODES.values()}
            out[f"{prefix}_{delta}"] = dict(observed=total["cases"]-total["absent"],
                                             missing=total["absent"],physical_modes=by_mode,recordings=games)
    return out


def admitted(label,delta,mode,timing,evidence):
    left,duration,right = timing
    if left < 3 or duration not in (1,2,3) or right < 1:
        return False
    return evidence[f"{label}_{delta}"]["recordings"].get(mode,0) >= 2


def mapped_ability(original,translated):
    a = original.get("m_abil")
    if (original["m_cmdFlags"] != 0x100100 or not a or a["m_abilLink"] not in MODES
            or a["m_abilCmdIndex"] != 0 or a["m_abilCmdData"] is not None
            or original["m_unitGroup"] is not None or original["m_otherUnit"] is not None
            or original["m_data"] != {"None":None}):
        return None
    target = MODES[a["m_abilLink"]]
    check(translated == dict(original,m_abil=dict(a,m_abilLink=target),m_cmdFlags=0x80100,m_vector=None),
          "Wrong held ability projection")
    return target


def candidates(items,parent):
    uses = Counter(r.get("m_sequence") for n,r in items if r["_eventid"] in FAMILY)
    existing = defaultdict(list)
    for n,r in items:
        if n in parent and parent[n]["_eventid"] in FAMILY:
            existing[parent[n]["m_sequence"]].append(n)
    high = 0
    for j,(i,r) in enumerate(items):
        key = r.get("m_sequence") or 0
        fresh = key > high and uses[key] == 1
        high = max(high,key)
        if not (j and fresh and j+2 < len(items) and i in parent and r["_eventid"] == 27 and existing[key] == [i]):
            continue
        link = mapped_ability(r,parent[i])
        if not link:
            continue
        z,close = items[j+1]
        if close.get("m_state") != 0 or close["m_sequence"] is not None or z in parent:
            continue
        q = items[j+2][1].get("m_sequence")
        if not q or q-key not in (1,2) or (q == key+2 and (uses[key+1] or existing[key+1])):
            continue
        end = boundary(items,j+1,uses,q-1)
        if end is None:
            continue
        b,after = items[end]
        if after["_eventid"] == 27:
            if existing[q] and existing[q][0] != b:
                continue
            check(b not in parent or parent[b]["m_sequence"] == q,"Different following order")
        elif existing[q]:
            continue
        start = j-1
        while start >= 0:
            previous = items[start][1]
            if previous["_eventid"] != 27 or previous["m_abil"] is None or previous["m_cmdFlags"] not in (0x100,0x200100):
                break
            start -= 1
        if start < 0 or items[start][1].get("m_state") != 0:
            continue
        if any(n not in parent or parent[n]["m_abil"] is None or parent[n]["m_cmdFlags"] not in (0x100,0x100100)
               or parent[n]["m_sequence"] != e["m_sequence"] for n,e in items[start+1:j]):
            continue
        label = "direct" if start == j-1 else "after_tap"
        left = r["_gameloop"]-items[j-1][1]["_gameloop"]
        duration = close["_gameloop"]-r["_gameloop"]
        right = after["_gameloop"]-close["_gameloop"]
        yield items[start:end+1],items[j:j+2],[i,z,b,key,q],label,link,(left,duration,right)


def project(source,gate,wells,intervals,parent_dir,controls,output):
    control_digest = digest(controls.read_bytes().replace(b"\r\n",b"\n"))
    evidence = calibration(report_file(controls,SUMMARY if control_digest == SUMMARY else CONTROL))
    pinned(source,635140,SOURCE)
    geometry = verify_map(gate,wells)
    old,raw,users,_,conflicts = windows(source,intervals)
    check(digest(raw) == SOURCE_GAME_SHA256,"Source member")
    with closing(MPQArchive(source)) as arc:
        tr = list(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    states,primary = timeline(tr),recorded_histories(tr)
    p = target_protocol()
    parent = read_parent(parent_dir,BASE,INDEX,p)
    histories,frames = history(old,raw)
    selected,links,modes = {},[],Counter()
    counts,actors = Counter(),Counter()
    for u,items in histories.items():
        choices = {i:tag for i,_,tag,_ in selected_orders(items)}
        for window,body,link,label,mode,timing in candidates(items,parent):
            i,z,b,key,q = link
            if not admitted(label,q-key,mode,timing,evidence):
                continue
            tag = choices[i]
            if tag not in primary:
                continue
            name = actor(body,{(tag[0]<<18)|tag[1]},users[u],states,conflicts)
            check(primary[tag][:2] == (users[u],name.encode("ascii")),"Primary owner")
            actors[name] += 1
            counts[f"{label}_delta_{q-key}"] += 1
            counts["next_order" if window[-1][1]["_eventid"] == 27 else "next_activation"] += 1
            modes[mode] += 1
            for n,r in window:
                prev,frame = frames[n]
                check(encode_physical(old,r,prev) == frame,"Source frame")
            check(z not in selected,"Duplicate close")
            selected[z] = dict(body[-1][1],m_sequence=key)
            links.append(link)
    check(len(links) == len(selected) == 35 and modes == {213:18,215:17},"Coverage")
    rows = [selected[n] for n in sorted(selected)]
    index = [[n,selected[n]["_gameloop"],selected[n]["_eventid"]] for n in sorted(selected)]
    wire = encode_game_events(rows,p)
    native = delta_rows(rows,p)
    check(native_encode(native) == wire and [f.event for f in iter_game_events(wire)] == native
          and [strip(r) for r in p.decode_replay_game_events(wire)] == rows,"Target wire")
    ledger,anchors = [json.dumps(a,separators=(",",":")).encode() for a in (index,sorted(links))]
    result = dict(source=SOURCE,baseline=len(parent),geometry=geometry,calibration=evidence,
                  windows=counts,actors=actors,modes=modes,rows=len(rows),
                  wire_bytes=len(wire),wire_sha256=digest(wire),ledger_bytes=len(ledger),ledger_sha256=digest(ledger),
                  anchors_sha256=digest(anchors),sync_added=0,playback_verified=False)
    output.mkdir()
    (output/"game-inputs.private.bin").write_bytes(wire)
    (output/"ordinals.private.json").write_bytes(ledger)
    (output/"issue-anchors.private.json").write_bytes(anchors)
    (output/"receipt.json").write_bytes((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","intervals","parent_dir","controls","output"):
        cli.add_argument(name,type=Path)
    print(project(**vars(cli.parse_args()))["wire_sha256"])
