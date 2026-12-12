"""Reproduce the 124 update frames from the TEN source, protected anchors and adapted map."""
from argparse import ArgumentParser
from contextlib import closing as close_archive
import json
from pathlib import Path
from encoders import encode_game_events
from literal_inputs_98785 import SOURCE,check,digest,pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from point_sessions_98785 import strip


def audit(source,baseline,stream):
    p=load_protocol(41810);q=target_protocol();pinned(source,635140,SOURCE)
    with close_archive(MPQArchive(source)) as arc:game=read_member(arc,"replay.game.events")
    orig={};offset=prior=0
    for i,r in enumerate(p.decode_replay_game_events(game)):
        size,left=divmod(r["_bits"],8)
        check(not left and size>0,"invalid source frame")
        if 86253<=i<=87116:
            check(encode_game_events([{**r,"_gameloop":r["_gameloop"]-prior}],p)==game[offset:offset+size],"enclosing source bytes")
            orig[i]=strip(r)
        offset+=size;prior=r["_gameloop"]
    check(offset==len(game),"trailing original data")
    base=json.loads(pinned(baseline/"ordinals.private.json",369466,"92d31dce0089007d29cf57c868fd14adf0a84a654b6e1ffd8aa156d85b6516e8"))
    content=pinned(baseline/"game-inputs.private.bin",214133,"a5c17f6d53841c4eebb967df3a50c3b7f9225224ec6e79cee29d6682bbc11e1a")
    parent={i:strip(r) for (i,t,k),r in zip(base,q.decode_replay_game_events(content),strict=True) if (t,k)==(r["_gameloop"],r["_eventid"])}
    before,closing,issue,end=(orig[v] for v in (86253,86264,86295,87116))
    user=issue["_userid"]
    check(all(r["_userid"]==user for r in (before,closing,end)) and [before["m_sequence"],issue["m_sequence"],end["m_sequence"]]==[1525,1526,1527]
          and before["m_abil"]["m_abilLink"]==348 and set(before["m_data"])=={"None"} and before["_eventid"]==end["_eventid"]==issue["_eventid"]==27
          and issue["m_abil"] is None and issue["m_cmdFlags"]==0x100108 and set(issue["m_data"])=={"TargetPoint"}
          and end["m_abil"] is not None and set(end["m_data"])=={"TargetPoint"} and closing["m_state"]==0 and closing["m_sequence"] is None,
          "historical anchor shape differs")
    family=(25,27,28,29,101,102,103,104,105)
    chain=[(i,r) for i,r in orig.items() if r["_userid"]==user and r["_eventid"] in family]
    delimiters=[(i,r["_eventid"]) for i,r in chain if r["_eventid"]!=104]
    check(delimiters==[(86253,27),(86264,103),(86295,27),(87116,27)] and
          closing["_gameloop"]<issue["_gameloop"] and parent[86295]["m_sequence"]==1526 and parent[87116]["m_sequence"]==1527
          and parent[86295]["m_cmdFlags"]==0x80108 and len(parent)==22433,"invalid current interval")
    run=[(i,r) for i,r in chain if 86295<i<87116]
    check(len(run)==137 and run[0][1]["_gameloop"]>issue["_gameloop"] and all(r["_eventid"]==104 and r["m_sequence"] is None for i,r in run),"historical sequence presence")
    corrected=[];wanted=[]
    for j,(i,r) in enumerate(run):
        fix={**r,"m_sequence":1526}
        if j<13:check(parent.get(i)==fix,"incorrect established prefix")
        else:
            check(i not in parent,"existing baseline ordinal")
            corrected.append(fix);wanted.append([i,r["_gameloop"],104])
    index=(stream/"ordinals.private.json").read_bytes()
    wire=(stream/"game-inputs.private.bin").read_bytes()
    check(json.loads(index)==wanted and encode_game_events(corrected,q)==wire and
          [strip(r) for r in q.decode_replay_game_events(wire)]==corrected,"detached input differs")
    negatives=[]
    for wrong in (None,1525,1527):
        trial=list(corrected);trial[0]={**trial[0],"m_sequence":wrong}
        bad=encode_game_events(trial,q)
        check(bad!=wire and len(list(q.decode_replay_game_events(bad)))==124,"incorrect sequence undetected")
        negatives.append(wrong)
    return dict(rows=len(wanted),kind=104,earlier_verified_updates=13,previous_ability_semantics_recovered=False,
                first_ordinal=wanted[0][0],last_ordinal=wanted[-1][0],first_loop=wanted[0][1],last_loop=wanted[-1][1],
                original_interleaved_frames_checked=len(orig),game_bytes=len(wire),game_sha256=digest(wire),ledger_bytes=len(index),
                ledger_sha256=digest(index),rejected_sequences=negatives,baseline_overlap=0,sync_added=0)

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for k in ("source","baseline","stream","report"):cli.add_argument(k,type=Path)
    args=vars(cli.parse_args());report=args.pop("report");report.write_bytes((json.dumps(audit(**args),indent=2)+"\n").encode())
