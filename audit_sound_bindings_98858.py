"""Verify TEN's original sound frames and symbolic two-cycle ordering from the source alone."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from encoders import encode_game_events
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from protocol_loader import load_protocol


def read_frame(frame):
    """Unpack the original event without consulting the schema decoder."""
    cursor = 0

    def consume(width):
        nonlocal cursor
        value = 0
        while width:
            pos, shift = divmod(cursor, 8)
            n = min(width, 8-shift)
            check(pos < len(frame), "Truncated offset")
            value = (value << n) | ((frame[pos] >> shift) & ((1 << n)-1))
            cursor += n
            width -= n
        return value

    delta = consume((6,14,22,32)[consume(2)])
    user = consume(5)
    check(consume(7)==46, "Different physical event")
    word = consume(32)
    check(consume((-cursor)%8)==0 and cursor==len(frame)*8, "Offset padding or length changed")
    return delta, user, word


def reconstruct(source):
    pinned(source,635140,SOURCE)
    codec = load_protocol(41810)
    with closing(MPQArchive(source)) as archive:
        raw = read_member(archive,"replay.game.events")
        tracker = read_member(archive,"replay.tracker.events")
    check(len(raw)==1146911 and digest(raw)==SOURCE_GAME_SHA256 and len(tracker)==328838 and
          digest(tracker)=="1a9a556f9f1fde466d17c4a3a3fbb31cbec8d8086bef97efeb796f1f5175245f",
          "Different source members")
    bindings = {}
    for row in codec.decode_replay_tracker_events(tracker):
        if row["_gameloop"]>0:
            break
        if row["_eventid"]==9 and row["m_userId"] is not None:
            uid, player = row["m_userId"],row["m_playerId"]
            check(uid not in bindings and player not in bindings.values(), "Duplicate player binding")
            bindings[uid] = player
    players = set(range(1,11))
    check(set(bindings.values())==players, "Missing setup mapping")

    history = defaultdict(list)
    result = []
    offset = previous = 0
    for ordinal,row in enumerate(codec.decode_replay_game_events(raw)):
        size, remainder = divmod(row["_bits"],8)
        tick = row["_gameloop"]
        check(not remainder and 0<size<=len(raw)-offset and tick>=previous, "Invalid source boundary")
        if row["_eventid"]==46:
            frame = raw[offset:offset+size]
            delta,user,word = read_frame(frame)
            check((tick,row["_userid"]["m_userId"],row["m_sound"])==(previous+delta,user,word)
                  and encode_game_events([dict(row,_gameloop=delta)],codec)==frame, "Frame mismatch")
            entry = [ordinal,tick,user,bindings[user],previous,offset,size,word,None,None]
            history[bindings[user]].append(entry)
            result.append(entry)
        offset += size
        previous = tick
    check(ordinal==104256 and offset==len(raw) and len(result)==998, "Incomplete original traversal")

    reporters = defaultdict(set)
    for player in players:
        group = history[player]
        check(len(group)>=20 and len({r[7] for r in group[:10]})==10, "Incomplete first cycle")
        for r in group[:10]:
            reporters[r[7]].add(player)
    roles = {}
    for word, senders in reporters.items():
        missing = players-senders
        check(len(missing)<=1, "Ambiguous omitted role")
        roles[word] = next(iter(missing),0)
    check(len(roles)==11 and set(roles.values())==players|{0}, "Non-bijective roles")

    for row in result:
        row[8] = roles.get(row[7])
    for player,group in history.items():
        opening = group[:20]
        check(len({r[1] for r in opening})==1 and
              [r[0] for r in opening]==list(range(opening[0][0],opening[0][0]+20)),
              "Permutation would cross a tick or interleaved event")
        for batch in (opening[:10],opening[10:]):
            check([r[8] for r in batch]==sorted(players-{player})+[0], "Unexpected source order")
            for dest,src in zip(batch,sorted(batch,key=lambda r:r[8]),strict=True):
                dest[9] = src[0]
    bound = sum(r[8] is not None for r in result)
    moved = [r for r in result if r[9] is not None]
    check(bound==369 and len(result)-bound==629 and len(moved)==200 and
          sorted(r[9] for r in moved)==[r[0] for r in moved] and
          (moved[0][0],moved[0][9])==(33,42), "Different sound accounting")
    return result


def serialized(rows):
    return b"".join((json.dumps(row,separators=(",",":"))+"\n").encode() for row in rows)


def compare(raw, expected):
    check(raw==expected,"Different symbolic ledger")


def audit(source,branch):
    rows = reconstruct(source)
    wire = (branch/"source-sound-bindings.private.jsonl").read_bytes()
    expected = serialized(rows)
    compare(wire,expected)
    failures = []
    for field,name in enumerate(("ordinal","loop","user","player","previous","offset","length",
                                 "sound","role","permutation")):
        altered = [rows[0].copy(),*rows[1:]]
        altered[0][field] ^= 1
        try:
            compare(serialized(altered),expected)
        except ValueError:
            failures.append(name)
        else:
            raise ValueError("Invalid field accepted")
    for name,altered in (("loss",rows[:-1]),("duplication",rows+[rows[-1]]),
                         ("invented_role",rows[:])):
        if name=="invented_role":
            i = next(i for i,row in enumerate(altered) if row[8] is None)
            altered[i] = [*altered[i][:8],0,None]
        try:
            compare(serialized(altered),expected)
        except ValueError:
            failures.append(name)
        else:
            raise ValueError("Invalid coverage accepted")
    counts = Counter(r[8] for r in rows)
    return dict(source=SOURCE,source_events=104257,sound_frames=len(rows),unmatched=counts[None],
                bound=len(rows)-counts[None],role_count=len(counts)-1,shared_reports=counts[0],
                candidate_slots=sum(r[9] is not None for r in rows),ledger_sha256=digest(wire),
                ledger_bytes=len(wire),rejected=failures,projected_inputs_added=0,sync_added=0,
                native_playback_verified=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    cli.add_argument("branch",type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),indent=2,sort_keys=True))
