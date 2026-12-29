"""Audit the new role bindings from the original generation history and current wire frames."""
from argparse import ArgumentParser
from collections import Counter
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
from struct import unpack_from
from zipfile import ZipFile

import audit_fire_records_98858 as fire
import role_controls_98858 as controls
from audit_offline_checkpoint_98858 import compare_trace, independently_index
from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned
from match_selections import at
from native_controls_98858 import ROOT
from native_game_events import encode_game_events, iter_game_events
from offline_checkpoint_98858 import Archive, GAME, LEDGER, record
from opening_birth_wire import target_protocol
from role_inputs_98858 import BASE, EVIDENCE, PARENT, PROOF, REPORT, STATUS, TRACE, UNIT
from terrain_floor_98858 import HISTORICAL_GRID, WELLS, grid

TYPES = {"VehicleDragon": (67, 29), "AbathurToxicNest": (35, 496), "AbathurLocustNormal": (32, 487)}


def move_word(value):
    check(0 <= value >> 18 < 1024 and value & 0x3ffff, "Bad source generation")
    return (value & 0x3ffff) + ((value & ~0x3ffff) << 4)


def on_floor(height, point):
    col, dx = divmod(point["x"], 4096)
    row, dy = divmod(point["y"], 4096)
    check(0 <= col < height.width-1 and 0 <= row < height.height-1, "Point off terrain")
    strip = []
    for line in (row, row+1):
        a, ha, b, hb = unpack_from("<4H", height.raw, 64+4*(line*height.width+col))
        check(ha == hb == 1 and max(a, b) < 32768, "Unsupported terrain sample")
        left, right = max(1984, a)*16, max(1984, b)*16
        strip.append(left+((right-left)*dx >> 12))
    return point["z"] == strip[0]+((strip[1]-strip[0])*dy >> 12)


def check_pick(index, old, new, view, limit):
    t, u = old["_gameloop"], old["_userid"]["m_userId"]
    owner = view["players"][u]
    rebuilt = deepcopy(new)
    d = rebuilt["m_delta"]
    check(len(d["m_addSubgroups"]) == len(d["m_addUnitTags"]) <= 1, "Unsupported mixed selection")
    if not d["m_addUnitTags"]:
        check(u == 8 and index <= limit and d["m_removeMask"].get("Mask") in ((1, 1), (2, 2)), "Removal")
    else:
        group, = d["m_addSubgroups"]
        k, = old["m_delta"]["m_addUnitTags"]
        tag = divmod(k, 1 << 18)
        stamp, name, pilot, live = at(view["states"][tag], t)
        check(live and stamp < t and pilot == owner and d["m_addUnitTags"] == [move_word(k)], "Selected generation")
        if name == "VehicleDragon":
            check(group["m_unitLink"] == 29 and d["m_removeMask"] == {"ZeroIndices": []} and
                  t-stamp <= 3 and view["cycles"][tag].pilot == owner, "Vehicle selection")
            group["m_unitLink"] = 67
        else:
            check(name == "AbathurSymbiote" and u == 8 and index < limit and group["m_unitLink"] == 438 and
                  t-stamp <= 2 and d["m_removeMask"] == {"None": None}, "Symbiote selection")
            group["m_unitLink"] = 302
        d["m_addUnitTags"] = [k]
    check(old == rebuilt, "Selection did not restore")


def check_bank(source, parent, view, stop):
    """Simulate both ascending arrays for the 30 complete Symbiote pairs."""
    old, current, closed = [], [], 0
    for i, row, _, _ in view["selections"]:
        if i > stop:
            break
        if row["_userid"]["m_userId"] != 8:
            continue
        check(i in parent and row == source[i], "Incomplete bank before mixed selection")
        for bank, bits, delta in ((old, 18, row["m_delta"]), (current, 22, parent[i]["m_delta"])):
            if delta["m_addUnitTags"]:
                check(len(bank) < 2 and delta["m_removeMask"] == {"None": None}, "Selection overlap")
                bank.extend(delta["m_addUnitTags"])
                bank.sort()
            else:
                width, code = delta["m_removeMask"]["Mask"]
                check(len(bank) == 2 and 1 <= width <= 2 and code == 1 << (width-1), "Ambiguous mask")
                target = divmod(bank.pop(width-1), 1 << bits)
                last = view["states"][target][-1]
                check(last[1:] == ("AbathurSymbiote", 9, False) and
                      row["_gameloop"]-last[0] in (1, 2), "Removal of a different generation")
                closed += int(bits == 22)
        check([move_word(k) for k in old] == current, "Slot ordering changed")
    check(closed == 30 and len(old) == 1 and view["states"][divmod(old[0], 1 << 18)][0][1] == "HeroAbathur",
          "Primary not restored")
    return closed


def operand(row, view, plane):
    before = fire.unit_of(row)
    tick = row["_gameloop"]
    tag = divmod(before["m_tag"], 1 << 18)
    seq = view["states"][tag]
    stamp, name, owner, alive = at(seq, tick)
    src_link, link = TYPES[name]
    check(stamp < tick and alive and before["m_snapshotUnitLink"] == src_link and
          (before["m_snapshotControlPlayerId"], before["m_snapshotUpkeepPlayerId"]) == (owner, owner)
          and on_floor(plane, before["m_snapshotPoint"]), "Unwitnessed source target")
    prior = dict(before, m_tag=move_word(before["m_tag"]), m_snapshotUnitLink=link)
    if name == "VehicleDragon" and owner in range(1, 11):
        previous = at(seq, stamp-1)
        check(previous and previous[2] == 11+(owner > 5) and previous[3], "No team possession before pilot")
        prior["m_snapshotUpkeepPlayerId"] = previous[2]
        return prior, (owner, previous[2])
    return prior, None


def verify_direct(i, old, new, view, plane, conflicts, limit):
    k, t = old["_eventid"], old["_gameloop"]
    if k == 28:
        check_pick(i, old, new, view, limit)
    elif k == 39:
        word = old["m_unitTag"]
        stamp, name, _, alive = at(view["states"][divmod(word, 1 << 18)], t)
        check(stamp < t and alive and name in TYPES and new == dict(old, m_unitTag=move_word(word)), "Click")
    else:
        check(k == 27 and i not in conflicts and old["m_cmdFlags"] == 1048840 and old["m_abil"] is None,
              "Unqualified full order")
        target, transfer = operand(old, view, plane)
        check(transfer is not None and target["m_snapshotUnitLink"] == 29 and
              new == dict(old, m_cmdFlags=524552, m_vector=None, m_data={"TargetUnit": target}),
              "Full order does not restore")



def verify_extension(case, view, plane, data):
    codec = target_protocol()
    binding = json.loads(data[PROOF])
    stop = binding["last_symbiote_removal"]
    check(binding["selected_pilot_tags"] == [list(k) for k in sorted(view["cycles"])], "Pilot tag list")
    cands = [i for i, row, _, _ in view["selections"] if len(row["m_delta"]["m_addUnitTags"]) > 1]
    check(stop == max(i for i, row, _, _ in view["selections"]
                      if i < min(cands) and row["_userid"]["m_userId"] == 8), "Mixed selection boundary")
    raw = data[UNIT]
    rows = [fire.bare(r) for r in codec.decode_replay_game_events(raw)]
    native = [native_row(r, rows[i-1]["_gameloop"] if i else 0, codec) for i, r in enumerate(rows)]
    check(encode_game_events(native) == raw and all(frame.event == target for frame, target in
          zip(iter_game_events(raw), native, strict=True)), "Native row mismatch")
    mapping = json.loads(data[TRACE])
    fate = json.loads(data[STATUS])
    labels = [fate["names"][idx] for idx in fate["rows"]]
    history = binding["retained_output_ordinals"]
    check(history == sorted(set(history)) and [rows[i] for i in history] == case["rows"], "Earlier frames")
    parent, source = dict(case["parent"]), case["source"]
    check(len(mapping) == len(labels) == len(source), "Mapping length")
    for i, j in enumerate(case["mapping"]):
        if j is not None:
            check(mapping[i] == history[j] and case["names"][case["fate"][i]] == labels[i], "Earlier attribution")
    extra = [i for i, label in enumerate(labels) if label == "parent" and i not in parent]
    check(extra == binding["promoted_original_ordinals"] and len(extra) == 224, "Direct coverage")
    conflicts = fire.position_conflicts(source)
    for i in extra:
        new = rows[mapping[i]]
        verify_direct(i, source[i], new, view, plane, conflicts, stop)
        parent[i] = new
    pairs = check_bank(source, parent, view, stop)
    fields, pilots = {}, {}
    candidates = binding["additional_target_ordinals"]
    check(candidates == sorted(set(candidates)) and len(candidates) == 606, "Target coverage")
    for i in candidates:
        check(i not in conflicts and i not in case["eligible"] and case["mapping"][i] is None
              and source[i]["_eventid"] == 105, "Unexpected detached operand")
        target, transfer = operand(source[i], view, plane)
        fields[i] = target
        if transfer:
            pilots[i] = transfer
    eligible = {**case["eligible"], **fields}
    links = fire.links_from_parent(source, parent, eligible, pilots)
    verified = dict(source=source, parent=parent, rows=rows, mapping=mapping, names=fate["names"], fate=fate["rows"],
                    links=links, witnessed=case["witnessed"], eligible=eligible, pilots=pilots)
    result = fire.inspect(**verified)
    expected, unresolved = independently_index(source, mapping, labels)
    compare_trace(data[LEDGER], expected, unresolved)
    report = json.loads(data[REPORT])
    check(report["source"] == SOURCE and report["root"] == ROOT and report["build"] == 98858 and
          result["source_rows_with_destination"] == report["source_commands"]["counts"]["represented"] == 93393 and
          result["output_rows"] == report["output_rows"] == 79236 and report["source_fates"] == result["fates"]
          and Counter(name for _, name in unresolved) == report["source_commands"]["unresolved_by_cause"] and
          report["target_sync_values"] == 0 and report["source_sync_preserved"] == 308 and
          all(report[k] is False for k in ("native_playback_verified", "complete_replay", "allocator_verified",
                                           "historical_match_timeline_verified_in_target")),
          "Coverage or validation claims")
    counts = dict(source_records=len(source), transferred_pairs=pairs, restored_rows=len(history),
                  direct_new_inputs=len(extra), native_rows=len(rows), source_records_with_destinations=93393,
                  additional_target_fields=len(fields), additional_target_fields_used=sum(mapping[i] is not None
                  for i in fields), unresolved=len(unresolved), historical_tag_model=True,
                  pilot_target_fields=len(pilots), target_sync_values=0, native_playback_verified=False)
    return verified, counts


def changes(verified, original, view, plane):
    rows = verified["rows"]
    reject = []

    def refuse(label, function, *args):
        try:
            function(*args)
        except (ValueError, KeyError, IndexError):
            reject.append(label)
            return
        raise ValueError(f"Undetected change to {label}")

    pilots = verified["pilots"]
    i = next(i for i in pilots if verified["mapping"][i] is not None)
    arg = verified["eligible"][i]
    for key in ("m_snapshotControlPlayerId", "m_snapshotUpkeepPlayerId", "m_snapshotUnitLink"):
        refuse(key, fire.old_unit, dict(arg, **{key: arg[key]+1}), verified["links"], pilots[i])
    source = verified["source"]
    extra = {i: row for i, row in verified["parent"].items() if i not in original["parent"]}
    first = next(i for i, r in extra.items() if r["_eventid"] == 28 and r["m_delta"]["m_addUnitTags"])
    vehicle = next(i for i, r in extra.items() if r["_eventid"] == 28 and
                   r["m_delta"]["m_removeMask"] == {"ZeroIndices": []})
    closing = next(i for i, r in extra.items() if r["_eventid"] == 28 and not r["m_delta"]["m_addUnitTags"])
    click = next(i for i, r in extra.items() if r["_eventid"] == 39)
    issue = next(i for i, r in extra.items() if r["_eventid"] == 27)
    for label, idx, path in (("symbiote link", first, ("m_delta", "m_addSubgroups", 0, "m_unitLink")),
                             ("pilot tag", vehicle, ("m_delta", "m_addUnitTags", 0)),
                             ("removal subgroup", closing, ("m_delta", "m_subgroupIndex")),
                             ("click generation", click, ("m_unitTag",)),
                             ("order driver", issue, ("m_data", "TargetUnit", "m_snapshotControlPlayerId")),
                             ("order upkeep", issue, ("m_data", "TargetUnit", "m_snapshotUpkeepPlayerId")),
                             ("order flags", issue, ("m_cmdFlags",))):
        new = deepcopy(extra[idx])
        cursor = new
        for key in path[:-1]:
            cursor = cursor[key]
        cursor[path[-1]] ^= 1
        refuse(label, verify_direct, idx, source[idx], new, view, plane, set(), max(i for i, entry in extra.items() if entry["_eventid"] == 28 and entry["_userid"]["m_userId"] == 8))
    altered = list(rows)
    where = verified["mapping"][i]
    altered[where] = deepcopy(rows[where])
    fire.unit_of(altered[where])["m_snapshotUpkeepPlayerId"] ^= 1
    refuse("encoded target upkeep", lambda: fire.inspect(**dict(verified, rows=altered)))
    dropped = dict(verified["eligible"])
    del dropped[i]
    refuse("missing active target", lambda: fire.inspect(**dict(verified, eligible=dropped)))
    return reject


def audit(source, result, wells, controls_file, shapes):
    raw = result.read_bytes()
    with ZipFile(BytesIO(raw)) as z:
        names = z.namelist()
        check(len(names) == len(set(names)) == 7 and not z.testzip() and
              set(names) == {PARENT, UNIT, TRACE, STATUS, PROOF, LEDGER, REPORT}, "Member set")
        data = {n: z.read(n) for n in names}
    report = json.loads(data[REPORT])
    check(report["files"] == {n: record(item) for n, item in data.items() if n != REPORT}, "Member digest")
    check((len(data[PARENT]), digest(data[PARENT])) == BASE, "Wrong prior checkpoint")
    with ZipFile(BytesIO(data[PARENT])) as z:
        earlier = z.read(GAME)
    case, _ = fire.load(source, Archive(earlier), shapes)
    view = controls.collect(source, SOURCE)
    references = json.loads(pinned(controls_file, *EVIDENCE))
    check(references["cases"][SOURCE] == controls.observations(SOURCE, view), "Wrong role evidence")
    plane = grid(wells, 2240899, WELLS, HISTORICAL_GRID)
    verify, counts = verify_extension(case, view, plane, data)
    return dict(counts, archive=record(raw), rejections=changes(verify, case, view, plane))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source", "result", "wells", "controls_file", "shapes"):
        cli.add_argument(key, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
