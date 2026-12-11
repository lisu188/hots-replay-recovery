"""Locate source and reconstructed inputs strictly inside changed normal hero-revival intervals."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from literal_inputs_98785 import SOURCE, check, digest, pinned
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol


INTERVALS="2e1c71cdce32133d20f7cb754ef7dfdd5ab977acb5d535fc127883560c20ed73"
TIMER_OPEN="recorded_alive_before_current_timer"
AFTER_EXPIRY="recorded_dead_after_observed_current_window"


def windows(original, intervals):
    check(digest(intervals.read_bytes())==INTERVALS,"Wrong normal revive evidence")
    info=json.loads(intervals.read_bytes())
    check(info["source_sha256"]==SOURCE,"Wrong timer scenario")
    p=load_protocol(41810)
    with closing(MPQArchive(original)) as archive:
        rows=list(p.decode_replay_tracker_events(read_member(archive,"replay.tracker.events")))
        game=read_member(archive,"replay.game.events")
    histories=timeline(rows)
    users={r["m_userId"]:r["m_playerId"] for r in rows if r["_eventid"]==9}
    core=info["source_core_death_loop"]
    windows_by_tag=defaultdict(list)
    tags={}
    for event in info["intervals"]:
        dead=event["death_loop"]
        nominal=dead+16*event["timer_seconds_98858"]
        latest=event["empirical_latest_normal_revive_loop"]
        recorded=event["recorded_revive_loop"]
        player=event["player_id"]
        key=(event["tag_index"],event["tag_recycle"])
        seq=histories[key]
        check(nominal==event["nominal_earliest_normal_revive_loop"] and latest==nominal+1,
              "Normal timer evidence differs")
        check(at(seq,dead)==(dead,"Hero"+event["hero"],player,False),"Changed source death")
        actual=next((tick for tick,_,_,alive in seq if tick>dead and alive),None)
        check(actual==recorded,"Changed source revive")
        check(tags.setdefault(player,key)==key,"Multiple primary generations for a player")
        if recorded is not None and recorded<nominal:
            windows_by_tag[key].append((recorded,min(core,nominal),TIMER_OPEN,dead,player))
        elif latest<(core if recorded is None else recorded):
            windows_by_tag[key].append((latest,core if recorded is None else min(core,recorded),AFTER_EXPIRY,dead,player))
    for group in windows_by_tag.values():
        group.sort()
        check(all(a[1]<=b[0] for a,b in zip(group,group[1:])),"Overlapping nonordinary intervals")
    return p,game,users,tags,windows_by_tag


def explicit_tags(row):
    kind=row["_eventid"]
    if kind==27:
        payload=row["m_data"].get("TargetUnit")
        return [("target",payload["m_tag"])] if payload is not None else []
    if kind==105:
        return [("target",row["m_target"]["m_tag"])]
    if kind==39:
        return [("clicked",row["m_unitTag"])]
    if kind==36:
        return [("pinged",row["m_unit"])] if row["m_unit"] else []
    if kind==28:
        return [("selected",tag) for tag in row["m_delta"]["m_addUnitTags"]]
    return []


def inside(group,tick):
    for lower,upper,kind,death,player in group:
        if lower<tick<upper:
            return dict(window=kind,player=player,from_death=death,lower=lower,upper=upper)
    return None


def inspect(original,intervals,projection,output):
    pinned(original,635140,SOURCE)
    p,raw,users,primary,windows_by_tag=windows(original,intervals)
    receipt=json.loads((projection/"receipt.json").read_bytes())
    check((receipt["build"],receipt["root"],receipt["source_sha256"])==(98858,ROOT,SOURCE),"Wrong conversion")
    ledger=(projection/"ordinals.private.json").read_bytes()
    account=(projection/"source-accounting.private.jsonl").read_bytes()
    data=(projection/"game-inputs.private.bin").read_bytes()
    check(digest(account)==receipt["accounting_sha256"] and digest(data)==receipt["wire_sha256"]
          and digest(ledger)==receipt["ledger_sha256"],"Projection integrity mismatch")
    indexed=json.loads(ledger)
    target=target_protocol()
    projected={n:r for (n,t,k),r in zip(indexed,target.decode_replay_game_events(data),strict=True)
               if (t,k)==(r["_gameloop"],r["_eventid"])}
    check(len(indexed)==len(projected)==receipt["projected"],"Projected ordinal mismatch")
    affected=[]
    source_totals=Counter()
    projected_totals=Counter()
    selection=defaultdict(set)
    for i,(r,line) in enumerate(zip(p.decode_replay_game_events(raw),account.splitlines(),strict=True)):
        ledger_row=json.loads(line)
        user=r["_userid"]["m_userId"]
        tick=r["_gameloop"]
        kind=r["_eventid"]
        check(ledger_row[:4]==[i,tick,user,kind],"Source-ledger disagreement")
        if kind==29:
            selection[user]=None
        if kind==28 and r["m_controlGroupId"]==10:
            delta=r["m_delta"]
            if selection[user] is not None or delta["m_removeMask"]=={"ZeroIndices":[]}:
                survivors=remove_items(sorted(selection[user] or ()),delta["m_removeMask"])
                selection[user]=set(survivors)|set(delta["m_addUnitTags"])
        direct=[(role,divmod(tag,1<<18)) for role,tag in explicit_tags(r)]
        item=projected.get(i)
        check(bool(ledger_row[4])==(item is not None),"Presence differs between the source ledger and projected stream")
        if item is not None:
            current=[(role,divmod(tag,1<<22)) for role,tag in explicit_tags(item)]
            old_primary=[v for v in direct if v[1] in windows_by_tag]
            new_primary=[v for v in current if v[1] in windows_by_tag]
            check(old_primary==new_primary and item["_userid"]["m_userId"]==user,
                  "Projected primary-hero identity changed")
        hits=[]
        if kind==27 and user in users:
            tag=primary.get(users[user])
            if tag in windows_by_tag:
                window=inside(windows_by_tag[tag],tick)
                if window:
                    tag_word=(tag[0]<<18)|tag[1]
                    selected=selection[user]=={tag_word}
                    hits.append(dict(role="command_issuer",ability=r["m_abil"] is not None,
                                     selected_primary=selected,**window))
        for role,tag in direct:
            window=inside(windows_by_tag.get(tag,()),tick)
            if window:
                hits.append(dict(role=role,**window))
        if hits:
            hit_types=sorted({h["window"] for h in hits})
            for window in hit_types:
                source_totals[window]+=1
                projected_totals[window]+=int(item is not None)
            affected.append(dict(ordinal=i,loop=tick,kind=kind,represented=item is not None,
                                 branches=ledger_row[4],hits=hits))
    result=dict(source=SOURCE,root=ROOT,inputs_in_projection=len(indexed),source_inputs=i+1,
                changed_intervals={k:sum(w[2]==k for seq in windows_by_tag.values() for w in seq) for k in (TIMER_OPEN,AFTER_EXPIRY)},
                source_rows_by_window=dict(source_totals),represented_rows_by_window=dict(projected_totals),
                represented_unique=sum(r["represented"] for r in affected),source_unique=len(affected),
                branches_with_represented_rows=dict(sorted(Counter(b for row in affected for b in (row["branches"] or [])).items())),
                first_open_window_begins=min(w[0] for seq in windows_by_tag.values() for w in seq),
                projection_wire_sha256=receipt["wire_sha256"],intervals_sha256=INTERVALS,
                actual_target_commands_validated=0,windows_exclude_endpoints=True)
    check(not output.exists(),"Choose a fresh output directory")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"timing"
        stage.mkdir()
        private=b"".join((json.dumps(row,separators=(",",":"))+"\n").encode() for row in affected)
        result["affected_ordinals_sha256"]=digest(private)
        (stage/"affected.private.jsonl").write_bytes(private)
        (stage/"intervals.private.json").write_bytes(intervals.read_bytes())
        (stage/"receipt.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n",encoding="utf-8",newline="\n")
        stage.rename(output)
    return result


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("original","intervals","projection","output"):
        cli.add_argument(name,type=Path)
    print(json.dumps(inspect(**vars(cli.parse_args())),sort_keys=True))
