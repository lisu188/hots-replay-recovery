"""Verify that two independently valid Living Bomb stream mutations are rejected."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
from audit_kael_bomb_targets_98858 import verify
from encoders import encode_game_events
from opening_birth_wire import target_protocol


def run(streams, **args):
    results = {}
    with TemporaryDirectory(dir=streams.parent) as tmp:
        dst = Path(tmp)/"mutated"
        shutil.copytree(streams,dst)
        p = target_protocol()
        for branch,field in (("fixed","m_tag"),("recorded","m_snapshotUnitLink")):
            path = dst/branch/"game-inputs.private.bin"
            original = path.read_bytes()
            rows = list(p.decode_replay_game_events(original))
            rows[0]["m_data"]["TargetUnit"][field] ^= 1
            mutated = encode_game_events(rows,p)
            if mutated == original:
                raise ValueError("ineffective mutation")
            path.write_bytes(mutated)
            try:
                verify(streams=dst,**args)
            except ValueError as exc:
                if str(exc) != "unexpected changed field":
                    raise
                results[field] = "independent original/native field comparison rejected change"
            else:
                raise ValueError("accepted altered input")
            path.write_bytes(original)
    return results


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("source","package","baseline","points","snapshots","streams","report"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    args = vars(cli.parse_args())
    report = args.pop("report")
    report.write_bytes((json.dumps(run(**args),indent=2)+"\n").encode())
