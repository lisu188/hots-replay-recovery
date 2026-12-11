"""Rebuild TEN game pings and carry unresolved post-opening unit fields as explicit masks."""
import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from click_controls_98858 import LIBS, catalog_files
from convert_historical_pings import native_frame
from encoders import encode_game_events as named_encode
from game_pings_98785 import generate as project
from literal_inputs_98785 import check, digest
from match_selections import at,timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from ping_controls_98858 import BUILD, ROOT, REFERENCES
from ping_cue_controls_98785 import shape
from predict_camp_captures import SOURCE
from primary_hero_pings import fields
from protocol_loader import load_protocol
from repair_unit_tags import components
from well_resources_98785 import WELLS


def fill(row, word, delta, p):
    event={**row,"m_unit":word,"_gameloop":delta}
    encoded=named_encode([event],p)
    decoded,=p.decode_replay_game_events(encoded)
    check(native_encode([native_frame(row,word,delta)])==encoded and
          fields(decoded,decoded["m_unit"])==fields(event,word),"Ping template differs")
    return encoded


def partial(row,delta,p):
    base=fill(row,0,delta,p)
    other=fill(row,0xffffffff,delta,p)
    variable=bytes(a^b for a,b in zip(base,other,strict=True))
    check(sum(v.bit_count() for v in variable)==32,"Unexpected unit-field width")
    covered=set()
    for bit in range(32):
        trial=fill(row,1<<bit,delta,p)
        changed=int.from_bytes(base,"little")^int.from_bytes(trial,"little")
        check(changed.bit_count()==1 and changed not in covered,"Unit bits overlap or affect another field")
        covered.add(changed)
    check(sum(covered)==int.from_bytes(variable,"little"),"Unit-field layout differs")
    return base,bytes(0xff^b for b in variable)


def generate(source,gate,wells,catalogs,old_refs,controls,output):
    p=target_protocol()
    cat=catalog_files(catalogs)
    lib=cat[LIBS+"/mapmechanicslib.galaxy"].parent
    with closing(MPQArchive(source)) as arc:
        old=load_protocol(41810)
        raw=read_member(arc,"replay.game.events")
        tracker=timeline(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    receipt=controls.read_bytes()
    check(digest(receipt)=="127f43c515f720f53e905a2fba9c433dd7235df0bfd4ba3142621b1458eaa99a","Different native controls")
    cases=json.loads(receipt)
    current=[r for r in cases if r["build"]==BUILD]
    shape_matches=Counter()
    for case in current:
        for s in case["shape_counts"]:
            shape_matches[s]+=1
    check(not output.exists(),"Use a fresh output directory")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"inputs"
        report=project(source,gate,wells,lib,old_refs,controls,stage,BUILD,WELLS,set(REFERENCES))
        ledger=json.loads((stage/"ordinals.private.json").read_bytes())
        rows=list(p.decode_replay_game_events((stage/"game-inputs.private.bin").read_bytes()))
        resolved={}
        for (i,t,kind),r in zip(ledger,rows,strict=True):
            check(i not in resolved and kind==r["_eventid"]==36 and r["_gameloop"]==t,"Invalid known ledger")
            resolved[i]=r
        extent=previous_ping=previous_file=0
        values=bytearray()
        masks=bytearray()
        unknown=[]
        symbols={}
        source_counts=Counter()
        for i,r in enumerate(old.decode_replay_game_events(raw)):
            tick=r["_gameloop"]
            n,remainder=divmod(r["_bits"],8)
            check(n and not remainder and extent+n<=len(raw),"Bad original frame")
            if r["_eventid"]==36:
                # Check the historical frame at its real enclosing delta before writing the ping-only stream.
                check(named_encode([dict(r,_gameloop=tick-previous_file)],old)==raw[extent:extent+n],"Original frame differs")
                s=shape(r)
                source_counts[s]+=1
                delta=tick-previous_ping
                if i in resolved:
                    word=resolved[i]["m_unit"]
                    check(fields(r,word)==fields(resolved[i],word),"Known ping fields differ")
                    frame=fill(r,word,delta,p)
                    mask=b"\xff"*len(frame)
                else:
                    pair=components(r["m_unit"],18)
                    state=at(tracker[pair],tick)
                    birth=tracker[pair][0][0]
                    check(state and state[0]<tick and state[3] and birth>82 and r["m_unit"],"Unexpected unresolved unit")
                    symbol=symbols.setdefault(pair,len(symbols))
                    unknown.append(dict(ordinal=i,loop=tick,born_loop=birth,symbol=symbol,unit_type=state[1],
                                        start_byte=len(values)))
                    frame,mask=partial(r,delta,p)
                    unknown[-1]["end_byte"]=len(values)+len(frame)
                values.extend(frame)
                masks.extend(mask)
                previous_ping=tick
            previous_file=tick
            extent+=n
        check(extent==len(raw) and source_counts.total()==81 and len(resolved)+len(unknown)==81
              and sum(8-v.bit_count() for v in masks)==32*len(unknown),"Incomplete masked stream")
        for held in current:
            retained={key for r in current if r["sha256"]!=held["sha256"] for key in r["shape_counts"]}
            check(set(source_counts)<=retained,"Held-out cohort loses a source ping form")
        # Neither byte buffer is a replay member. Consumers must resolve the bits marked zero before emission.
        (stage/"all-81-ping-known-values.private.bin").write_bytes(values)
        (stage/"all-81-ping-known-mask.private.bin").write_bytes(masks)
        (stage/"unresolved-fields.private.json").write_bytes((json.dumps(unknown,indent=2)+"\n").encode())
        report.update(root=ROOT,physical_current_ping_frames=sum(r["pings"] for r in current),
                      physical_current_explicit_targets=sum(r["explicit"] for r in current),
                      physical_current_frame_bytes=sum(r["physical_ping_bytes"] for r in current),
                      current_witness_recordings_per_source_shape={s:shape_matches[s] for s in sorted(source_counts)},
                      heldout_cohorts_covering_all_source_shapes=len(current),
                      paired_source_message_pings=49,placeholders_are_complete_events=False,
                      all_ping_only_bytes=len(values),known_bits=sum(v.bit_count() for v in masks),
                      total_bits=8*len(masks),unresolved_32bit_occurrences=len(unknown),distinct_source_generations=len(symbols),
                      unknown_target_occurrences_by_unit=dict(Counter(r["unit_type"] for r in unknown)),
                      unresolved_tag_mask_sha256=digest(masks),masked_values_sha256=digest(values),
                      verified_target_sync_records=0)
        stage.rename(output)
    return report


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ("source","gate","wells","catalogs","historical_refs","controls","output"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("--report",type=Path,required=True)
    a=cli.parse_args()
    receipt=generate(a.source,a.gate,a.wells,a.catalogs,a.historical_refs,a.controls,a.output)
    a.report.write_bytes((json.dumps(receipt,indent=2)+"\n").encode())
