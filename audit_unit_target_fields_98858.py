"""Cold-read detached 98858 unit-target encodings against the original physical ordinal and tracker."""
import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path

from heroprotocol.decoders import BitPackedDecoder
from literal_inputs_98785 import check, digest, pinned
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames
from unit_updates_98858 import json_report


def audit(source, baseline, issue_report, fort_report, fields, stock_updates=None):
    pinned(source,635140,SOURCE)
    original = load_protocol(41810)
    p = target_protocol()
    kind = p.game_event_types[105][0]
    target_type, = [child for key,child,_ in p.typeinfos[kind][1][0] if key=="m_target"]
    with closing(MPQArchive(source)) as arc:
        game = read_member(arc,"replay.game.events")
        states = timeline(original.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    catalog = json_report(issue_report,10382,"171396339df7890662bf3292140911dd2129b742baf80f877f96cdfe99b2aa54")
    links = {k:v["type_link"] for k,v in catalog["confirmed_source_snapshot_types"].items()}
    links["TownTownHallL2"] = json_report(fort_report,4365,
        "4078f1048a5a383568bf53f1a2c7272e15e4e7a1e59c1fe232dc4a81671ce831")["label"]
    complete = {i for i,t,k in json.loads(pinned(baseline/"ordinals.private.json",369466,
        "92d31dce0089007d29cf57c868fd14adf0a84a654b6e1ffd8aa156d85b6516e8")) if k==105}
    index = (fields/"unit-targets.private.jsonl").read_bytes()
    wire = (fields/"unit-targets.private.bin").read_bytes()
    report = json.loads((fields/"report.json").read_bytes())
    if stock_updates:
        refs = json_report(stock_updates,61258,"eb1662dabb48972fcd88b508f50ede1791e697310a931428234089861ea1f078")
        for unit,counts in report["additional_stock_types"].items():
            matches = Counter()
            grounded = Counter()
            for record in refs:
                if record["build"]==98858:
                    for field,total in (("snapshots",matches),("geometries",grounded)):
                        for (name,link,flags,timer),n in record[field]:
                            if name==unit and flags==111 and timer==0:
                                total[link]+=n
            label, = matches
            check(unit not in links and matches[label]==counts["current_labelled_updates"] and
                  grounded[label]==counts["stock_grounded_updates"]>0 and label==counts["type_link"],
                  "Stock updates disagree with published assignment")
            links[unit]=label
    entries = iter(map(json.loads,index.splitlines()))
    current = next(entries,None)
    cursor = total = 0
    names = Counter()
    seen_parent = set()
    for i,(row,_,frame) in enumerate(iter_frames(original,game)):
        if row["_eventid"]==105:
            total += 1
        if current is None or i!=current["ordinal"]:
            continue
        tick = row["_gameloop"]
        check(row["_eventid"]==105 and tick==current["loop"] and row["_userid"]["m_userId"]==current["user"]
              and digest(frame)==current["source_frame_sha256"],"Detached record points to different source")
        check(cursor==current["offset"] and 0<current["bits"]<512,"Invalid target boundary")
        n = (current["bits"]+7)//8
        data = wire[cursor:cursor+n]
        decoder = BitPackedDecoder(data,p.typeinfos)
        target = decoder.instance(target_type)
        check(len(data)==n and decoder.used_bits()==current["bits"] and
              (current["bits"]%8==0 or data[-1] >> (current["bits"]%8)==0),"Target size or padding differs")
        src = row["m_target"]
        identity = divmod(src["m_tag"],1<<18)
        state = at(states[identity],tick)
        check(state and state[1]==current["unit"] and state[3],"Source tracker type or lifetime differs")
        expected = dict(src, m_tag=(identity[0]<<22)+identity[1], m_snapshotUnitLink=links[state[1]])
        check(target==expected and current["parent_has_complete_input"]==(i in complete),
              "Physical source and reconstructed target differ")
        if i in complete:
            seen_parent.add(i)
        names[state[1]]+=1
        cursor+=n
        current=next(entries,None)
    check(current is None and cursor==len(wire) and seen_parent==complete and total==10851,
          "Truncated or out-of-order accounting")
    check(names==report["admitted"] and names.total()==report["target_fields"]
          and names.total()+sum(report["withheld"].values())==total and report["complete_inputs_added"]==0
          and report["index_sha256"]==digest(index) and report["wire_sha256"]==digest(wire)
          and report["outside_parent"]==names.total()-len(seen_parent),"Detached receipt mismatch")
    return dict(detached_fields=names.total(), new_fields=names.total()-len(seen_parent), wire_bytes=len(wire),
                historical_unit_types=len(names), complete_inputs_added=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("source","baseline","issue_report","fort_report","fields"):
        cli.add_argument(key,type=Path)
    cli.add_argument("--stock-updates",type=Path)
    print(json.dumps(audit(**vars(cli.parse_args()))))
