"""Verify complete selections and the exact unknown bits of detached Symbiote selections."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from encoders import encode_game_events
from first_sync_selections import opening_members
from literal_inputs_98785 import check, pinned
from match_selections import at, groups, stream, timeline
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol


def decode_one(raw, protocol):
    row, = protocol.decode_replay_game_events(raw)
    bits = row.pop("_bits")
    check(bits == len(raw)*8,"Residual bytes after selection frame")
    return row


def verify(source, prefix, directory, receipt):
    p = target_protocol()
    old = load_protocol(41810)
    meta = json.loads(receipt.read_bytes())
    pinned(source,635140,SOURCE)
    modeled = pinned(prefix,19219,"5561ee2827766bf6be4793adf2df06e8c4fa4b40ed45523debe6bf95c20f43b6")
    target_births = {(r["m_unitTagIndex"],r["m_unitTagRecycle"]):r["m_unitTypeName"].decode()
                     for r in p.decode_replay_tracker_events(modeled) if r["_eventid"]==1}
    def member(name,key):
        return pinned(directory/name,meta[key]["bytes"],meta[key]["sha256"])
    wire = member("game-inputs.private.bin","known_wire")
    index = json.loads(member("ordinals.private.json","ordinal_ledger"))
    symbolic = json.loads(member("conditional-selection-fields.private.json","conditional_templates"))
    players, game, tracker = opening_members(source,old,41810)
    life = timeline(old.decode_replay_tracker_events(tracker))
    selected, edits = stream(old,game)
    check(not edits,"Unmodeled group update")
    original = {i:(r,prior,raw) for i,r,prior,raw in selected}
    def physical(i):
        r,prior,raw = original[i]
        check(encode_game_events([{**r,"_gameloop":r["_gameloop"]-prior}],old)==raw,
              "Original selection failed exact re-encoding")
        return r,prior,raw
    names = []
    for (i,tick,kind),target in zip(index,p.decode_replay_game_events(wire),strict=True):
        row,_,_ = physical(i)
        expected = deepcopy(row)
        expected.pop("_bits")
        target.pop("_bits")
        old_add, = groups(expected["m_delta"])
        new_add, = groups(target["m_delta"])
        group,tag = old_add
        out_group,out_tag = new_add
        key = tag>>18,tag&0x3ffff
        state = at(life[key],tick)
        check((out_tag>>22,out_tag&0x3fffff)==key and state and state[0]<tick and state[3] and
              state[2]==players[row["_userid"]["m_userId"]] and target_births.get(key)==state[1],
              "Complete selection is not the independently modeled unit")
        check(tick==row["_gameloop"] and kind==28,"Selection identity differs")
        group["m_unitLink"]=out_group["m_unitLink"]
        expected["m_delta"]["m_addUnitTags"]=[out_tag]
        check(expected==target,"Additional selection payload difference")
        names.append(state[1])
    admissions = {i for i,*_ in index}
    seen = set()
    total_known = 0
    for item in symbolic["single_add"]:
        i = item["ordinal"]
        row,prior,raw = physical(i)
        check(i not in seen|admissions and sha256(raw).hexdigest()==item["source_sha256"],"Wrong original frame")
        seen.add(i)
        base = bytes.fromhex(item["known_value"])
        mask = bytes.fromhex(item["known_mask"])
        check(len(base)==len(mask) and all(v&m==v for v,m in zip(base,mask)),"Invalid masked value")
        expected = deepcopy(row)
        expected.pop("_bits")
        expected["_gameloop"]-=prior
        g,tag = next(iter(groups(expected["m_delta"])))
        state = at(life[tag>>18,tag&0x3ffff],row["_gameloop"])
        check(state and state[1]=="AbathurSymbiote" and state[3] and state[2]==players[row["_userid"]["m_userId"]],
              "Source addition is not its player's live Symbiote")
        g["m_unitLink"]=meta["target_selection_link"]
        expected["m_delta"]["m_addUnitTags"]=[0]
        check(decode_one(base,p)==expected,"Fixed fields differ")
        tag_bits = set()
        for offset,m in enumerate(mask):
            for bit in range(8):
                if m & (1<<bit):continue
                modified = bytearray(base)
                modified[offset]^=1<<bit
                row2 = decode_one(bytes(modified),p)
                tag, = row2["m_delta"]["m_addUnitTags"]
                row2["m_delta"]["m_addUnitTags"]=[0]
                check(row2==expected and tag.bit_count()==1 and tag not in tag_bits,
                      "Unresolved bit affects another field or repeats")
                tag_bits.add(tag)
        check(tag_bits=={1<<bit for bit in range(32)},"Incomplete dynamic tag")
        total_known+=sum(m.bit_count() for m in mask)
    for item in symbolic["single_remove"]:
        i=item["ordinal"]
        row,prior,raw=physical(i)
        check(i not in seen|admissions and sha256(raw).hexdigest()==item["source_sha256"],"Wrong removal source")
        seen.add(i)
        expected=deepcopy(row)
        expected.pop("_bits")
        expected["_gameloop"]-=prior
        for key,width in (("symbiote_before_hero",1),("symbiote_after_hero",2)):
            expected["m_delta"]["m_removeMask"]={"Mask":(width,1<<(width-1))}
            check(decode_one(bytes.fromhex(item[key]),p)==expected,"Unexpected conditional removal")
    return dict(complete_rows=len(names),complete_primary_hero_selections=sum(n.startswith("Hero") for n in names),
                complete_vehicle_selections=names.count("VehicleDragon"),unresolved_rows_checked=len(seen),
                independently_verified_single_add_fixed_bits=total_known,verified_target_sync_records=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("source","prefix","directory","receipt"):cli.add_argument(key,type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())),indent=2))
