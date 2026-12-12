"""Audit the paired-point hypothesis by reversing the two physical source frames."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events, iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical

BASE = (253782, "4dd68fe53b4506f888c8665d8f338d0d169e1b04240ab207fae2ca8f1e33bcf0")
LEDGER = (413894, "2360c82142780c7a98da909238d696342c42c6787c0e42487c56a318458dc793")
RESET = {25, 101, 102}
KEYED = {27, 103, 104, 105}
FILTER = RESET | KEYED | {28, 29}


def implicit(row, flags):
    return (row["_eventid"] == 27 and row["m_cmdFlags"] == flags
            and set(row["m_data"]) in ({"TargetPoint"}, {"TargetUnit"})
            and row["m_abil"] is None and row["m_unitGroup"] is None
            and row["m_otherUnit"] is None and row.get("m_vector") is None)


def source_frames(source, p):
    pinned(source, 635140, SOURCE)
    with closing(MPQArchive(source)) as arc:
        raw = read_member(arc, "replay.game.events")
    histories = defaultdict(list)
    offset = tick = 0
    for i, row in enumerate(p.decode_replay_game_events(raw)):
        width, rem = divmod(row.pop("_bits"), 8)
        check(not rem and width > 0 and tick <= row["_gameloop"], "Broken source frame")
        if row["_eventid"] in FILTER:
            u = row["_userid"]["m_userId"]
            histories[u].append((i, row, tick, raw[offset:offset+width]))
        offset += width
        tick = row["_gameloop"]
    check(offset == len(raw), "Partial source member")
    return histories


def candidates(histories, parent):
    hits = {}
    for u, hist in histories.items():
        seen = Counter()
        maxima = [0]
        for _, row, _, _ in hist:
            key = row["m_sequence"] if row["_eventid"] in KEYED else None
            maxima.append(max(maxima[-1], 0 if key is None else key))
            if key is not None:
                seen[key] += 1
        for j in range(len(hist)-1, 2, -1):
            m, manager, _, _ = hist[j]
            if manager["_eventid"] != 103 or manager["m_state"] != 2:
                continue
            key, tick = manager["m_sequence"], manager["_gameloop"]
            if not key or key < 1 or seen[key] != 2 or maxima[j-1]+1 != key:
                continue
            i, point, _, _ = hist[j-1]
            if (i+1 != m or i in parent or m in parent or point["_eventid"] != 104
                    or point["m_sequence"] != key or point["_gameloop"] != tick):
                continue
            close = hist[j-2][1]
            if (close["_eventid"] != 103 or close["m_state"] != 0
                    or close["m_sequence"] is not None or close["_gameloop"] >= tick):
                continue
            for z in range(j-3, -1, -1):
                prev, old, _, _ = hist[z]
                if old["_eventid"] in RESET:
                    break
                if old["_eventid"] != 27:
                    continue
                if implicit(old, 0x100108) and prev in parent and implicit(parent[prev], 0x80108):
                    check(parent[prev]["_userid"] == old["_userid"]
                          and parent[prev]["m_sequence"] == old["m_sequence"], "Descriptor owner differs")
                    check(i not in hits, "Repeated physical pair")
                    hits[i] = ([i,m,prev,key,u,tick], hist[j-1], hist[j], hist[z])
                break
    return [hits[i] for i in sorted(hits)]


def invert(row, hit, p):
    """Use only the candidate payload, source clock and the observed state-two convention."""
    links, update, manager, _ = hit
    _, source104, before, raw104 = update
    _, source103, mid, raw103 = manager
    check(implicit(row, 0x80108) and "TargetPoint" in row["m_data"] and row["m_vector"] is None,
          "Not an ordinary implicit point")
    data = {"_userid":row["_userid"], "_gameloop":row["_gameloop"], "m_sequence":row["m_sequence"]}
    first = dict(data, _eventid=104, _event=p.game_event_types[104][1], m_target=row["m_data"]["TargetPoint"])
    second = dict(data, _eventid=103, _event=p.game_event_types[103][1], m_state=1+((row["m_cmdFlags"] >> 19) & 1))
    check(mid == first["_gameloop"] and first == source104 and second == source103, "Source inverse fields")
    check(encode_physical(p, first, before) == raw104 and encode_physical(p, second, mid) == raw103,
          "Source inverse bytes")
    return len(raw104)+len(raw103)


def expected(hits, p):
    rows, native, links, index = [], [], [], []
    last = 0
    for binding, update, manager, prior in hits:
        i, m, prev, seq, uid, tick = binding
        source = prior[1]
        event = {**source, "_gameloop":tick, "_userid":{"m_userId":uid}, "m_sequence":seq, "m_vector":None,
                 "m_data":{"TargetPoint":update[1]["m_target"]}, "m_cmdFlags":0x80108}
        native.append(native_row(event, last, p))
        last = tick
        rows.append(event)
        index.append([i,tick,27])
        links.append(binding)
    return rows, native, index, links


def metadata(raw, expected):
    value = json.loads(raw)
    check(value == expected and all(type(n) is int for row in value for n in row), "Wrong branch ledger")


def require_rejection(test, *args):
    try:
        test(*args)
    except ValueError:
        return
    raise ValueError("Negative control unexpectedly passed")


def exact(raw, expected):
    check(raw == expected, "Projected bytes differ")


def challenge(rows, hits, p, wire, ledger, links):
    """Use memory-only corruptions, including valid encodings with an altered meaning."""
    row = rows[0]
    point = row["m_data"]["TargetPoint"]
    changes = [
        {"m_data":{"TargetPoint":{**point, "x":point["x"] ^ 1}}},
        {"m_data":{"TargetPoint":{**point, "z":point["z"] ^ 1}}},
        {"m_sequence":row["m_sequence"]+1},
        {"_userid":{"m_userId":row["_userid"]["m_userId"] ^ 1}},
        {"_gameloop":row["_gameloop"]+1},
        {"m_cmdFlags":row["m_cmdFlags"] ^ (1<<19)},
        {"m_abil":{"m_abilLink":1, "m_abilCmdIndex":0, "m_abilCmdData":None}},
    ]
    for change in changes:
        require_rejection(invert, {**row, **change}, hits[0], p)
    for data in (ledger,links):
        for j in range(len(data[0])):
            altered = data[0].copy()
            altered[j] += 1
            require_rejection(metadata, json.dumps([altered, *data[1:]]), data)
    changed = bytearray(wire)
    changed[len(changed)//2] ^= 1
    require_rejection(exact, changed, wire)
    return len(changes)+len(ledger[0])+len(links[0])+1


def audit(source, baseline, branch):
    old, new = load_protocol(41810), target_protocol()
    parent = read_parent(baseline, BASE, LEDGER, new)
    hist = source_frames(source, old)
    hits = candidates(hist, parent)
    counts = Counter(next(iter(h[-1][1]["m_data"])) for h in hits)
    check(len(parent) == 25038 and counts == {"TargetPoint":8107, "TargetUnit":180}, "Coverage changed")
    for _, _, _, (i, row, before, frame) in hits:
        check(encode_physical(old, row, before) == frame, "Physical predecessor differs")
    expected_rows, native, index, links = expected(hits, new)
    ledger = (branch/"ordinals.private.json").read_bytes()
    binding = (branch/"pair-links.private.json").read_bytes()
    metadata(ledger, index)
    metadata(binding, links)
    wire = (branch/"game-inputs.private.bin").read_bytes()
    exact(wire, encode_game_events(native))
    check([f.event for f in iter_game_events(wire)] == native, "Native branch decode differs")
    restored = bits = 0
    for row, wanted, hit in zip(new.decode_replay_game_events(wire), expected_rows, hits, strict=True):
        bits += row.pop("_bits")
        check(row == wanted, "Named command mismatch")
        restored += invert(row, hit, old)
    check(bits == len(wire)*8, "Partial branch read")
    rejected = challenge(expected_rows, hits, old, wire, index, links)
    return dict(hypothesis_only=True, source=SOURCE, baseline=len(parent), inputs=len(hits),
                previous_targets=counts, unique_predecessors=len({r[2] for r in links}),
                inverse_frames=2*len(hits), inverse_bytes=restored, rejected_mutations=rejected,
                wire_bytes=len(wire), wire_sha256=digest(wire), ordinals_sha256=digest(ledger),
                pair_links_sha256=digest(binding), hidden_creators_proven=False,
                synchronization_verified=False, playback_verified=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("source","parent","branch"):
        parser.add_argument(arg, type=Path)
    params = parser.parse_args()
    print(json.dumps(audit(params.source,params.parent,params.branch), indent=2, sort_keys=True))
