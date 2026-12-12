"""Close an explicitly selected Symbiote's Cancel on the subsequent state-zero manager frame."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from abathur_orders_98858 import REFERENCE
from bounded_point_sequences_98858 import BREAKS, FAMILY
from encoders import encode_game_events
from literal_inputs_98785 import ROOT_KEY, SOURCE, check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames
from symbiote_release_98785 import CASES, simple, tracker_state
from match_selections import remove_items

BASE = (223569,"755ca8fbb59fe8477a74ccc688e227bb5a4f7739fe78f0d85cbfc55b4249c24b")
LEDGER = (379079,"6584282cb4d7e598d597360e5ee6001ea605b5a3fa66ae49aba9d8447117b233")


def scan(path, key):
    old = key==SOURCE
    build = 41810 if old else 98858 if key==REFERENCE else 98785
    size = 635140 if old else 1319576 if build==98858 else CASES[key]
    pinned(path,size,key)
    codec = load_protocol(41810) if old else target_protocol()
    with closing(MPQArchive(path)) as arc:
        head = codec.decode_replay_header(arc.header["user_data_header"]["content"])
        v = head["m_version"]
        check((v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"])==(build,)*3 and
              (old or head["m_ngdpRootKey"]["m_data"].hex()==(ROOT if build==98858 else ROOT_KEY)),
              "Unexpected replay build or root")
        lobby = codec.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        user,owner,lives = tracker_state(codec,read_member(arc,"replay.tracker.events"),lobby)
        raw = read_member(arc,"replay.game.events")
    shift = 18 if old else 22
    selected = set()
    ends = {}
    for life in lives:
        if not life.killer_reported:
            ends.setdefault(life.died-1,[]).append(life)
    counts,other = Counter(), Counter()
    flagged = {}
    stream = []
    for i,(r,prev,frame) in enumerate(iter_frames(codec,raw)):
        if r["_userid"]["m_userId"]!=user or r["_eventid"] not in BREAKS|FAMILY:
            continue
        kind,t = r["_eventid"],r["_gameloop"]
        stream.append((i,r,prev,frame))
        if kind==29:
            raise ValueError("Unmodelled control group")
        if kind==28:
            delta = r["m_delta"]
            check(r["m_controlGroupId"]==10,"Different selection bank")
            selected = set(remove_items(sorted(selected),delta["m_removeMask"]))|set(delta["m_addUnitTags"])
        if kind!=27:
            continue
        counts[r["m_sequence"]]+=1
        if not simple(r) or r["m_abil"]["m_abilLink"]!=(165 if old else 188):
            continue
        matches = [l for l in ends.get(t,[]) if l.born<t and ((l.key[0]<<shift)|l.key[1]) in selected]
        if len(matches)==1:
            flagged[i] = matches[0]
    hits = {}
    stats = Counter()
    physical = bytearray()
    native = []
    for left,right in zip(stream,stream[1:]):
        i,r,pr,raw_left = left
        j,next_row,npr,raw_right = right
        if r["_eventid"]!=27 or not simple(r) or next_row["_eventid"]!=103 or next_row["m_state"]!=0:
            continue
        seq = r["m_sequence"]
        if counts[seq]!=1 or next_row["_gameloop"]<=r["_gameloop"]:
            continue
        if i not in flagged:
            if not old and r["m_abil"]["m_abilLink"] in (200,201):
                other["same" if seq==next_row["m_sequence"] else "different"]+=1
            continue
        check(encode_physical(codec,r,pr)==raw_left and encode_physical(codec,next_row,npr)==raw_right,
              "Issue or manager physical bytes differ")
        key_observed = next_row["m_sequence"]
        if old:
            check(key_observed is None,"Source already has an explicit manager key")
        else:
            check(seq==key_observed,"Counterexample to the qualified Cancel rule")
            physical.extend(raw_left+raw_right)
            native.extend((native_row(r,pr,codec),native_row(next_row,npr,codec)))
        gap = next_row["_gameloop"] - r["_gameloop"]
        stats[gap]+=1
        hits[j] = (i,r,strip(next_row),gap)
    if not old:
        check(native_encode(native)==physical,"Independent issue or closure bytes differ")
    return hits,dict(build=build,live_cancels=len(flagged),pairs=len(hits),gap_counts=stats,
                     other_two_instants=other,physical_pair_bytes=len(physical) if not old else None)


def generate(source,reference,previous,parent,output):
    p = target_protocol()
    cases = {digest(f.read_bytes()):f for f in previous}
    check(set(cases)==set(CASES),"Wrong 98785 controls")
    source_hits,origin = scan(source,SOURCE)
    refs = {}
    eligible = None
    for key,path in [(REFERENCE,reference),*sorted(cases.items())]:
        _,stats = scan(path,key)
        refs[key] = stats
        check(stats["pairs"]>0,"No qualifying controls")
        gaps = set(stats["gap_counts"])
        eligible = gaps if eligible is None else eligible & gaps
    index = json.loads(pinned(parent/"ordinals.private.json",*LEDGER))
    wire = pinned(parent/"game-inputs.private.bin",*BASE)
    projected = {i:r for (i,t,k),r in zip(index,p.decode_replay_game_events(wire),strict=True)
                 if (t,k)==(r["_gameloop"],r["_eventid"])}
    check(len(projected)==23006,"Mismatched 23006 ledger")
    rows = {}
    for j,(i,issue,manager,gap) in source_hits.items():
        if gap not in eligible:
            continue
        target = projected[i]
        check(j not in projected and simple(target) and target["m_abil"]["m_abilLink"]==188 and
              target["m_sequence"]==issue["m_sequence"] and target["_userid"]==manager["_userid"]
              and target["_gameloop"]==issue["_gameloop"],"Different or absent issuer")
        rows[j] = dict(manager,m_sequence=target["m_sequence"])
    values = list(rows.values())
    stream = encode_game_events(values,p)
    native = [native_row(r,values[n-1]["_gameloop"] if n else 0,p) for n,r in enumerate(values)]
    check(values and native_encode(native)==stream and [e.event for e in iter_game_events(stream)]==native and
          [strip(r) for r in p.decode_replay_game_events(stream)]==values,"Manager stream differs")
    ledger = json.dumps([[i,r["_gameloop"],103] for i,r in rows.items()],separators=(",",":")).encode()
    report = dict(source=origin, controls=refs, common_delays=sorted(eligible), parent=BASE[1],
                  new_inputs=len(rows), game_bytes=len(stream), game_sha256=digest(stream),
                  index_bytes=len(ledger),index_sha256=digest(ledger), sync_added=0)
    with TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(stream)
        (stage/"ordinals.private.json").write_bytes(ledger)
        (stage/"receipt.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
        check(not output.exists(),"Use a fresh destination")
        stage.rename(output)
    print(json.dumps(report))


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","reference","parent","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("previous",type=Path,nargs=2)
    generate(**vars(cli.parse_args()))
