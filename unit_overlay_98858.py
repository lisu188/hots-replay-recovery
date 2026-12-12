"""Join the two removable hypotheses to the 25,044-input baseline in a private archive."""
from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from anchored_closes_98858 import read_parent
from literal_inputs_98785 import SOURCE, check, digest, pinned
from opening_birth_wire import target_protocol
from paired_checkpoint_98858 import compact, encode
from paired_unit_starts_98858 import POINTS
from point_sessions_98785 import strip

BASE = (3844510, "da8a931f05d7fc5a91e4f2d6694aef932b0a7424d9f567776bc902bd84861de6")
WIRE = (17043, "10ed4de4e2f8827f1e5198a7d88c313906c2953bb75bf8498423fac7da8da70d")
INDEX = (12547, "0542ed38ad6485b12ef0e4e503f514fe03b57f25a33222effe1278983e807f24")
LINKS = (31417, "2df85d53e06cfdcaacf3a3636cc080c0dd9d3c83ac54df7324ed378f30b60cfa")


def pack(base_zip, points, units, output):
    p = target_protocol()
    baseline = pinned(base_zip,*BASE)
    with ZipFile(BytesIO(baseline)) as z:
        old = z.read("game/sparse-game-inputs.bin")
        ledger = json.loads(z.read("game/source-ordinals.json"))
    parent = {i:strip(r) for (i,t,k),r in zip(ledger,p.decode_replay_game_events(old),strict=True)
              if (t,k) == (r["_gameloop"],r["_eventid"])}
    with ZipFile(BytesIO(pinned(points,*POINTS))) as z:
        starts, tails = z.read("pair-links.json"), z.read("follow-links.json")
        previous = json.loads(z.read("source-to-output.json"))
        stream = [strip(r) for r in p.decode_replay_game_events(z.read("conditional-game-inputs.bin"))]
    merged, aliases = dict(parent), {}
    added = read_parent(units,WIRE,INDEX,p)
    refs = pinned(units/"unit-links.private.json",*LINKS)
    pairs = json.loads(refs)
    for i,second,*_ in json.loads(starts):
        aliases[second] = i
    for i,n in enumerate(previous):
        if n is None:
            continue
        if i in aliases:
            check(previous[aliases[i]] == n, "Missing point order")
        elif i in merged:
            check(merged[i] == stream[n], "Changed parent row")
        else:
            merged[i] = stream[n]
    check(len(parent) == 25044 and len(merged) == 40991 and len(aliases) == 8287 and
          not (added.keys() & merged.keys()), "Overlapping branches")
    merged.update(added)
    repeats = closes = 0
    for i,second,_,_,_,_,_,copies,stop,_ in pairs:
        check(added[i]["_eventid"] == 27 and second == i+1, "Wrong unit order")
        for n in [second]+[j for j,t in copies]:
            check(n > i and n not in aliases and n not in merged, "Duplicate source")
            aliases[n] = i
        repeats += len(copies)
        if stop is not None:
            check(added[stop]["_eventid"] == 103, "Wrong close")
            closes += 1
    positions = {i:n for n,i in enumerate(sorted(merged))}
    positions.update({i:positions[j] for i,j in aliases.items()})
    mapping = [positions.get(i) for i in range(104257)]
    check((len(merged),len(positions),mapping.count(None)) == (41732,50952,53305), "Coverage changed")
    payload = encode([merged[i] for i in sorted(merged)],p)
    files = {"baseline-25044.zip":baseline,"pair-links.json":starts,"follow-links.json":tails,
             "unit-links.json":refs,"source-to-output.json":compact(mapping),"conditional-game-inputs.bin":payload}
    report = dict(status="conditional",build=98858,source=SOURCE,source_rows=len(mapping),
                  original_parent_rows=len(parent),ordered_pairs=8287,conditional_followers=7660,
                  unit_pairs=len(pairs),unit_repeats=repeats,unit_closes=closes,
                  conditional_source_rows=len(positions),conditional_gaps=mapping.count(None),
                  conditional_output_rows=len(merged),promoted_inputs=0,sync_added=0,source_sync_preserved=308,
                  playback_verified=False,hidden_creators_proven=False,
                  files={k:dict(bytes=len(v),sha256=digest(v)) for k,v in files.items()})
    files["conditional.json"] = compact(report)
    buf = BytesIO()
    with ZipFile(buf,"w") as archive:
        for name,data in files.items():
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o600 << 16
            archive.writestr(entry,data,compress_type=ZIP_STORED if data is baseline else ZIP_DEFLATED)
    with output.open("xb") as f:
        f.write(buf.getvalue())
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("base_zip","points","units","output"):
        cli.add_argument(name,type=Path)
    print(pack(**vars(cli.parse_args()))["files"]["conditional-game-inputs.bin"])
