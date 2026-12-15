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
from historical_unit_endings_98858 import windows as history_windows
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import FAMILY, LEGACY, MODERN, history
from point_sessions_98785 import strip
from repair_r8_command_sequences import encode_physical

BASE = (260272, "2154c07d31a0b1d0821808a99a702518dd42f054ab9ef8c5e34dd5857de64b5e")
INDEX = (418049, "5c21bd3b5c78162862f290abb223cf001d6636854df052e9c0175e0662daf0d3")


UNIT_BASE = (281920, "3fa8de3e72dc5408378cf010650f95aa67efa209fd9ebf4837b60c01db0048f4")
UNIT_INDEX = (443566, "8a84f4ac9bf8908ffb334226a51e78f2dfbc69dcf0ec8bca4b6295927e818882")


def evidence(controls,historical):
    for path,sha in ((controls,"e0453d3c72c913b753ccb50c8e9f0fcbcf0a3ef61247e4719a81971c45ad9221"),
                     (historical,"47df0a9ee283c42ecc451cbf8b695185727ab7be0ede8650b9ac6fbdd5e33adf")):
        check(digest(path.read_bytes().replace(b"\r\n",b"\n"))==sha,"Different unit closure controls")
    current = json.loads(controls.read_bytes())["summary"]
    rows = Counter()
    for cohort in current.values():
        rows.update(cohort)
    prefix = "only105_spaced_"
    check((rows[prefix+"labelled_close"],rows[prefix+"unlabelled_close"],rows[prefix+"wrong_close"],
           rows[prefix+"wrong_unit"])==(919,26,0,0),"Unexpected labelled history")
    previous = json.loads(historical.read_bytes())
    for name,n in (("41810",4255),("42178",1323),("TEN",168)):
        item = previous[name]["spaced_same_metadata"]
        check(item["one"]==item["intervals"]==n and item.get("premature",0)==0,
              "Unexpected historical closure shape")


def unit_endings(items,parent,tracks,counts):
    """Infer a close independently of any missing unit-update keys."""
    for j,updates,closes,right,gap in history_windows(items):
        if gap<3 or len(closes)!=1 or closes[0]!=right-1:
            continue
        i,order = items[j]
        z,close = items[right-1]
        b,boundary = items[right+1]
        if i not in parent or z in parent or boundary["_gameloop"]<=close["_gameloop"]:
            continue
        key = order["m_sequence"]
        src = order["m_data"]["TargetUnit"]
        if (src["m_targetUnitFlags"]!=111 or src["m_timer"]!=0 or not 1<=src["m_tag"]<=0xfffffffe):
            continue
        targets = [items[pos][1]["m_target"] for pos in updates]
        if not all(dict(t,m_snapshotPoint=src["m_snapshotPoint"])==src for t in targets):
            counts["mixed_targets"] += 1
            continue
        recorded = [items[pos][0] for pos in updates if items[pos][0] in parent]
        if tracks.get(key)!=[i,*recorded] or tracks.get(key+1):
            counts["other_projected_use"] += 1
            continue
        check(descriptor(parent[i])==MODERN and parent[i]["m_sequence"]==key,
              "Different projected unit order")
        ref = parent[i]["m_data"]["TargetUnit"]
        if any(ref[k]!=src[k] for k in ("m_snapshotControlPlayerId","m_snapshotUpkeepPlayerId")):
            counts["changed_ownership"] += 1
            continue
        check(ref==dict(src,m_tag=((src["m_tag"]>>18)<<22)|(src["m_tag"]&0x3ffff),
                        m_snapshotUnitLink=ref["m_snapshotUnitLink"]),"Changed issuer snapshot")
        for pos in updates:
            n,row = items[pos]
            if n in parent:
                check(parent[n]==dict(row,m_sequence=key,
                      m_target=dict(ref,m_snapshotPoint=row["m_target"]["m_snapshotPoint"])),
                      "Existing update belongs elsewhere")
        counts["recorded_unit_updates"] += len(recorded)
        counts["unresolved_unit_updates"] += len(updates)-len(recorded)
        counts["identical" if all(t==src for t in targets) else "changed_position"] += 1
        yield items[j:right+2],right-1-j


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


def project(source, parent_dir, output, *, unit_controls=None):
    check(not output.exists(), "Use a fresh output directory")
    old,raw = game(source,SOURCE,41810)
    check(digest(raw)==SOURCE_GAME_SHA256, "Different TEN game member")
    target = target_protocol()
    if unit_controls:
        evidence(*unit_controls)
        parent = read_parent(parent_dir,UNIT_BASE,UNIT_INDEX,target)
        find = unit_endings
    else:
        parent = read_parent(parent_dir,BASE,INDEX,target)
        find = intervals
    tracks = defaultdict(lambda: defaultdict(list))
    for i,r in parent.items():
        if r["_eventid"] in FAMILY:
            tracks[r["_userid"]["m_userId"]][r["m_sequence"]].append(i)
    users,frames = history(old,raw)
    counts,origins,boundaries = Counter(),Counter(),Counter()
    additions = {}
    for u,items in users.items():
        for window,pos in find(items,parent,tracks[u],counts):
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
            counts["intervening_updates" if unit_controls else "supporting_updates"] += len(updates)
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
    if unit_controls:
        receipt.update(key_inference="ordinary unit close",added_update_keys=0,
                       labelled_close_controls=919,unlabelled_close_controls=26)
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
    cli.add_argument("--unit-controls",type=Path,nargs=2,metavar=("KEYED","HISTORICAL"),
                     help="Construct the unit closings extension of the 26,784-input parent")
    print(json.dumps(project(**vars(cli.parse_args()))))
