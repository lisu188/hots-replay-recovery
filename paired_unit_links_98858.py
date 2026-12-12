"""Identify current implicit unit-order shapes for the types in the pinned detached update archive."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from closed_point_controls_98858 import table
from heroprotocol.decoders import BitPackedDecoder
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from repair_r8_command_sequences import encode_physical
from single_prefix_98858 import REPORT
from unit_target_fields_98858 import TargetField

PAYLOAD = (43900, "f69ebb349fb0f4226219b9f0f750b02848fbd96222ee539bf4f94d28969a203f")
INDEX = (467150, "1c5c0d1324d00411c6dcba0ccd84b895ad8e404a947dc3fd5124813cb815441d")


def targets(payload, index):
    field = TargetField()
    result = {}
    check((len(payload), digest(payload)) == PAYLOAD and (len(index), digest(index)) == INDEX,
          "Wrong unit fields")
    offset = 0
    for line in index.splitlines():
        loc = json.loads(line)
        check(loc["offset"] == offset and loc["ordinal"] not in result, "Invalid field index")
        n = (loc["bits"]+7)//8
        data = payload[offset:offset+n]
        snap = BitPackedDecoder(data, field.p.typeinfos).instance(field.target)
        check(field.encode(snap)[:2] == (data,loc["bits"]), "Detached field does not round trip")
        result[loc["ordinal"]] = (loc, snap)
        offset += n
    check(offset == len(payload) and len(result) == 2195, "Incomplete field file")
    return result


def read_targets(folder):
    return targets((folder/"unit-targets.private.bin").read_bytes(),
                   (folder/"unit-targets.private.jsonl").read_bytes())


def eligible(snap):
    return (snap["m_targetUnitFlags"] == 111 and snap["m_timer"] == 0
            and 0 < snap["m_tag"] < 0xffffffff and snap["m_snapshotControlPlayerId"] is not None
            and snap["m_snapshotUpkeepPlayerId"] is not None)


def link_at(data, rec, uid):
    _,tick,kind,key,_,_,offset,size,prior = rec
    bit = 8*offset
    def take(n):
        nonlocal bit
        value = 0
        while n:
            byte, shift = divmod(bit,8)
            count = min(n,8-shift)
            value = (value<<count) | ((data[byte]>>shift)&((1<<count)-1))
            n -= count
            bit += count
        return value
    check(take((6,14,22,32)[take(2)]) == tick-prior and take(5) == uid and take(7) == kind == 27,
          "Different frame boundary")
    if take(26) != 0x80108 or take(1) or take(2) != 2 or take(16) != 111 or take(8):
        return None
    if not 0 < take(32) < 0xffffffff:
        return None
    link = take(16)
    for _ in range(2):
        if not take(1):
            return None
        take(4)
    bit += 72
    if take(1):
        return None
    check(take(32)+1 == key, "Different command key")
    if take(2):
        return None
    check(take((-bit)%8) == 0 and bit == (offset+size)*8, "Unexpected frame length")
    return link


def score(job):
    key, path, index, proof, links = job
    meta, users, sha = table(index)
    check(key == meta["replay"] == digest(path.read_bytes()) and path.stat().st_size == meta["size"]
          and meta["build"] == 98858 and proof["index"] == sha and proof["game"] == meta["game"],
          "Different reference")
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc,"replay.game.events")
    check(digest(raw) == meta["game"], "Wrong events")
    p = target_protocol()
    counts, examples = Counter(), {}
    for uid, items in users.items():
        for rec in items:
            if rec[2] != 27 or rec[4] is not None:
                continue
            link = link_at(raw, rec, int(uid))
            if link not in links:
                continue
            counts[link] += 1
            if link in examples:
                continue
            i,t,_,seq,_,_,start,n,prior = rec
            data = raw[start:start+n]
            row, = p.decode_replay_game_events(data)
            row["_gameloop"] += prior
            target = row["m_data"]["TargetUnit"]
            native = native_row(row,prior,p)
            check(row["_gameloop"] == t and row["_userid"]["m_userId"] == int(uid)
                  and row["m_cmdFlags"] == 0x80108 and row["m_sequence"] == seq
                  and all(row[k] is None for k in ("m_abil","m_otherUnit","m_unitGroup","m_vector"))
                  and eligible(target) and target["m_snapshotUnitLink"] == link
                  and data == encode_physical(p,row,prior) == native_encode([native])
                  and [f.event for f in iter_game_events(data)] == [native], "Different physical order")
            examples[link] = i
    return key, dict(counts=counts, first=examples, game=meta["game"])


def measure(paths, original, additional, fresh, holdout, previous, fields, workers):
    files = json.loads(paths.read_bytes())
    raw = previous.read_bytes()
    check(digest(raw) == REPORT, "Wrong inventory")
    records = json.loads(raw)["controls"]
    check(records.keys() | {SOURCE} == files.keys() and SOURCE not in records, "Recording set differs")
    snapshots = read_targets(fields)
    names = {loc["unit"]:snap["m_snapshotUnitLink"] for loc,snap in snapshots.values()}
    check(all(names[loc["unit"]] == s["m_snapshotUnitLink"] for loc,s in snapshots.values()),
          "Inconsistent type link")
    jobs = []
    for key, proof in sorted(records.items()):
        group = proof["group"]
        if group in ("41810","98785"):
            continue
        folder = {"holdout":holdout, "additional10":additional, "final6":fresh}.get(group,original)
        jobs.append((key, Path(files[key]),folder/(key+".private.z"),proof,set(names.values())))
    with ProcessPoolExecutor(workers) as pool:
        cases = dict(pool.map(score, jobs))
    check(len(cases) == 57 and len({v["game"] for v in cases.values()} | {SOURCE_GAME_SHA256}) == 58,
          "Repeated or missing game members")
    totals = {}
    for name, link in sorted(names.items()):
        counts = [v["counts"][link] for v in cases.values()]
        totals[name] = dict(link=link, files=sum(bool(n) for n in counts), orders=sum(counts))
    return dict(inventory=REPORT, build=98858, field_sha256=PAYLOAD[1], types=totals, controls=cases)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("paths","original","additional","fresh","holdout","previous","fields","output"):
        cli.add_argument(n,type=Path)
    cli.add_argument("--workers",type=int,default=3)
    args = vars(cli.parse_args())
    out = args.pop("output")
    result = measure(**args)
    with out.open("xb") as f:
        f.write((json.dumps(result,sort_keys=True,separators=(",",":"))+"\n").encode())
    print([(k,v["files"],v["orders"]) for k,v in result["types"].items()])
