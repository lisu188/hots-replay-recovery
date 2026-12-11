"""Rebuild the expected two Kael'thas input families directly from physical TEN bytes."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from encoders import encode_game_events
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol


def audit(source, baseline, candidate):
    p=load_protocol(41810)
    if (source.stat().st_size,sha256(source.read_bytes()).hexdigest())!=(635140,SOURCE):
        raise ValueError("unexpected source replay")
    with closing(MPQArchive(source)) as arc:
        raw=read_member(arc,"replay.game.events")
        tr=list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        slots=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    users={s["m_userId"] for s in slots if s.get("m_hero")==b"Kaelthas" and s["m_control"]==2 and not s["m_observe"]}
    who={r["m_userId"]:r["m_playerId"] for r in tr if r["_eventid"]==9 and r["m_userId"] in users}
    hist=timeline(tr)
    sel=defaultdict(set)
    converted, ledger, skipped = [], [], []
    counts=Counter()
    cursor=prior_tick=0
    for i, orig in enumerate(p.decode_replay_game_events(raw)):
        size,remain=divmod(orig["_bits"],8)
        if remain:raise ValueError("unaligned game record")
        r={k:v for k,v in orig.items() if k!="_bits"}
        u,t,k=r["_userid"]["m_userId"],r["_gameloop"],r["_eventid"]
        if k==28 and u in who:
            d=r["m_delta"]
            sel[u]=set(remove_items(sorted(sel[u]),d["m_removeMask"]))|set(d["m_addUnitTags"])
        if k==27 and r["m_abil"] and r["m_abil"]["m_abilLink"] in (570,571):
            if u not in who or encode_game_events([{**r,"_gameloop":t-prior_tick}],p)!=raw[cursor:cursor+size]:
                raise ValueError("unexpected original issuer or raw frame")
            seq=sel[u]
            state=at(hist.get(divmod(next(iter(seq),0),262144),()),t)
            if len(seq)==1 and state and state[0]<t and state[1:]==("HeroKaelthas",who[u],True):
                src=r["m_abil"]["m_abilLink"]
                if list(r["m_data"])!=["TargetPoint"] or not isinstance(r["m_sequence"],int):
                    raise ValueError("unexpected point layout")
                converted.append({**r,"m_abil":{**r["m_abil"],"m_abilLink":{570:385,571:386}[src]},
                                  "m_vector":None,"m_cmdFlags":{256:256,2097408:1048832}[r["m_cmdFlags"]]})
                counts[src]+=1
                ledger.append([i,t,27])
            else:skipped.append([i,t])
        prior_tick,cursor=t,cursor+size
    current=target_protocol()
    wire=(candidate/"game-inputs.private.bin").read_bytes()
    index=(candidate/"ordinals.private.json").read_bytes()
    base=baseline.read_bytes()
    if (cursor!=len(raw) or len(who)!=2 or sum(counts.values())+len(skipped)!=77 or
        sha256(base).hexdigest()!="e58cc6f0a75ba8867371b6e5b7f9993106b82284546a234b03712b841f6fab82" or
        {r[0] for r in json.loads(base)} & {r[0] for r in ledger} or
        index!=json.dumps(ledger,separators=(",",":")).encode() or encode_game_events(converted,current)!=wire or
        [{k:v for k,v in r.items() if k!="_bits"} for r in current.decode_replay_game_events(wire)]!=converted):
        raise ValueError("independent input verification failed")
    return dict(rows=len(converted), by_original_link=dict(counts), missing_live_selection=skipped, original_point_fields_exact=True,
                overlapping_prior_ordinals=0, baseline_rows=len(json.loads(base)),game_bytes=len(wire),
                game_sha256=sha256(wire).hexdigest(),ledger_sha256=sha256(index).hexdigest())


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ("source","baseline","candidate","report"):cli.add_argument(arg,type=Path)
    args=vars(cli.parse_args())
    report=args.pop("report")
    report.write_bytes((json.dumps(audit(**args),indent=2)+"\n").encode())
