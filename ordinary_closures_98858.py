"""Reconstruct prior ordinary closes up to a later historical state-two boundary."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from anchored_closes_98858 import read_parent
from bounded_point_sequences_98858 import delta_rows
from command_descriptor_history_98858 import descriptor
from encoders import encode_game_events
from first_sync_game import game
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import FAMILY, LEGACY, MODERN, history
from point_sessions_98785 import strip
from repair_r8_command_sequences import encode_physical

BASE = (260272, "2154c07d31a0b1d0821808a99a702518dd42f054ab9ef8c5e34dd5857de64b5e")
INDEX = (418049, "5c21bd3b5c78162862f290abb223cf001d6636854df052e9c0175e0662daf0d3")


def intervals(items, parent, tracks, counts):
    """Only issuer K and keyless target updates then a single C0 before fresh K+1."""
    uses = Counter(e["m_sequence"] for _,e in items if e["_eventid"] in FAMILY)
    high = 0
    for j,(i,order) in enumerate(items):
        kind = order["_eventid"]
        if kind not in FAMILY:
            continue
        key = order["m_sequence"]
        high = max(high,key or 0)
        if (kind != 27 or i not in parent or descriptor(order) != LEGACY or not key or
                set(order["m_data"]) not in ({"TargetPoint"},{"TargetUnit"})):
            continue
        pos = j+1
        while pos < len(items):
            r = items[pos][1]
            if r["_eventid"] not in (104,105) or r["m_sequence"] is not None:
                break
            pos += 1
        if pos+1 >= len(items):
            continue
        z,close = items[pos]
        if (z in parent or close.get("m_state") != 0 or close["m_sequence"] is not None):
            continue
        end = pos+1
        pair = None
        if items[end][1]["_eventid"] in (104,105):
            pair = items[end]
            end += 1
        if end == len(items):
            continue
        b,boundary = items[end]
        q = boundary.get("m_sequence")
        if boundary.get("m_state") != 2 or not q or q == key:
            continue
        if pair and (pair[0]+1 != b or pair[1]["m_sequence"] != q or
                     pair[1]["_gameloop"] != boundary["_gameloop"]):
            continue
        updates = items[j+1:pos]
        counts["clean_source_intervals"] += 1
        if any(n not in parent for n,_ in updates):
            counts["incomplete_updates"] += 1
            continue
        if uses[key] != 1 or uses[q] != 1 + int(bool(pair)):
            counts["reused_key"] += 1
            continue
        if high != key or q != key+1:
            counts["nonconsecutive"] += 1
            continue
        if boundary["_gameloop"] <= close["_gameloop"]:
            counts["same_tick"] += 1
            continue
        if tracks.get(key) != [i]+[n for n,_ in updates] or tracks.get(q):
            counts["other_projected_use"] += 1
            continue
        check(descriptor(parent[i]) == MODERN and parent[i]["m_sequence"] == key,
              "Different projected issuer")
        for n,r in items[j:pos]:
            pr = parent[n]
            check(pr["m_sequence"] == key and
                  all(pr[k]==r[k] for k in ("_gameloop","_userid","_eventid")),
                  "Inconsistent projected anchors")
        yield items[j:end+1],pos-j


def project(source, parent_dir, output):
    check(not output.exists(), "Use a fresh output directory")
    old,raw = game(source,SOURCE,41810)
    check(digest(raw)==SOURCE_GAME_SHA256, "Different TEN game member")
    target = target_protocol()
    parent = read_parent(parent_dir,BASE,INDEX,target)
    tracks = defaultdict(lambda: defaultdict(list))
    for i,r in parent.items():
        if r["_eventid"] in FAMILY:
            tracks[r["_userid"]["m_userId"]][r["m_sequence"]].append(i)
    users,frames = history(old,raw)
    counts,origins,boundaries = Counter(),Counter(),Counter()
    additions = {}
    for u,items in users.items():
        for window,pos in intervals(items,parent,tracks[u],counts):
            i,order = window[0]
            z,close = window[pos]
            b,state = window[-1]
            for n,row in window:
                prior,wire = frames[n]
                check(encode_physical(old,row,prior)==wire,"Different historical frame")
            projected = dict(close,m_sequence=order["m_sequence"])
            check(encode_physical(old,dict(projected,m_sequence=None),frames[z][0])==frames[z][1],
                  "Source restoration failed")
            check(z not in additions,"Duplicate proposed close")
            updates = [n for n,_ in window[1:pos]]
            counts["supporting_updates"] += len(updates)
            origins[next(iter(order["m_data"])) + ("_updated" if updates else "_direct")] += 1
            boundaries["bare" if len(window)==pos+2 else str(window[-2][1]["_eventid"])] += 1
            additions[z] = projected,[z,i,b,order["m_sequence"],state["m_sequence"],updates]
    check(additions, "No reconstructed closes")
    rows,anchors = zip(*(additions[z] for z in sorted(additions)))
    raw = encode_game_events(rows,target)
    physical = delta_rows(rows,target)
    check(native_encode(physical)==raw and [f.event for f in iter_game_events(raw)]==physical and
          [strip(r) for r in target.decode_replay_game_events(raw)]==list(rows),"Wire mismatch")
    ledger = json.dumps([[a[0],r["_gameloop"],103] for a,r in zip(anchors,rows)],separators=(",",":")).encode()
    links = json.dumps(anchors,separators=(",",":")).encode()
    receipt = dict(build=98858,source=SOURCE,baseline=len(parent),rows=len(rows),counts=counts,
                   origins=origins,boundaries=boundaries,anchors_sha256=digest(links),
                   wire_bytes=len(raw),wire_sha256=digest(raw),ledger_bytes=len(ledger),ledger_sha256=digest(ledger),
                   state_two_translated=False,sync_added=0,playback_verified=False)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(raw)
        (stage/"ordinals.private.json").write_bytes(ledger)
        (stage/"issue-anchors.private.json").write_bytes(links)
        (stage/"receipt.json").write_bytes((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
        stage.rename(output)
    return receipt


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","parent_dir","output"):
        cli.add_argument(name,type=Path)
    print(json.dumps(project(**vars(cli.parse_args()))))
