"""Cross-check the score dispatch report using the original tracker order and individual cell data."""
from argparse import ArgumentParser
from contextlib import closing
import json
from pathlib import Path

from literal_inputs_98785 import SOURCE, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol


def audit(report, original, controls):
    evidence=json.loads(report.read_bytes())
    indexed={row["hash"]:row for row in [evidence["source"],*evidence["controls"]]}
    check(len(indexed)==25 and len(controls)==24,"Expected the original and 24 controls")
    observed={}
    frames_count=total_cells=earlier=later=0
    exceptions=[]
    for path in [original,*controls]:
        key=digest(path.read_bytes())
        check(key in indexed and key not in observed,"Missing, unexpected or duplicate recording")
        p=load_protocol(41810) if key==SOURCE else target_protocol()
        row=indexed[key]
        with closing(MPQArchive(path)) as arc:
            track=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        digests=[i for i,r in enumerate(track) if r.get("m_eventName")==b"EndOfGameTimeSpentDead"]
        check(len(digests)==10 and len({track[i]["_gameloop"] for i in digests})==1,"Unexpected dead-time batch")
        batch=track[digests[-1]]["_gameloop"]
        if key!=SOURCE:
            after=track[digests[-1]+1:digests[-1]+3]
            check([r.get("m_eventName",r["_eventid"]) for r in after]==[b"EndOfGameTalentChoices",11]
                  and all(r["_gameloop"]==batch for r in after),"No immediate native terminal board")
        boards=[r for r in track if r["_eventid"]==11]
        score_rows=[]
        for r in boards:
            loop=r["_gameloop"]
            times=[c["m_time"] for field in r["m_instanceList"] for slot in field["m_values"] for c in slot]
            check(len(set(times))==1,"Inconsistent sample clock across columns or slots")
            score_rows.append(dict(loop=loop,time=times[0],cells=len(times)))
            if key!=SOURCE:
                frames_count+=1
                total_cells+=len(times)
                earlier+=int(loop<batch)
                later+=int(loop>batch)
                if times[0]!=loop//16:
                    exceptions.append(dict(hash=key,loop=loop,time=times[0]))
        check(score_rows==row["scores"] and batch==row["digest_loop"] and
              row["first_score_after_digest"]==next(s["loop"] for s in score_rows if s["loop"]>=batch),
              "Reported score or batch differs from physical recording")
        observed[key]=batch
    check(frames_count==evidence["score_frames_checked"] and total_cells==evidence["physical_cells_checked"] and
          sorted(exceptions,key=lambda r:r["hash"])==evidence["sample_time_exceptions"],"Cohort summary differs")
    check(observed[SOURCE]==evidence["conditional_terminal_dispatch_loop"] and
          evidence["source"]["core_deaths"]==[observed[SOURCE]-113] and
          evidence["qualified_target_sample_time"] is None and evidence["additional_score_dispatches"] is None and
          evidence["complete_target_score_frames"]==0,"Dispatch, sampling qualification or output claim differs")
    return dict(controls=len(controls),native_score_frames=frames_count,physical_score_cells=total_cells,
                earlier_score_frames=earlier,later_score_frames=later,exceptions_to_loop_div_16=len(exceptions),
                conditional_terminal_loop=observed[SOURCE])


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("report",type=Path)
    cli.add_argument("original",type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True))
