"""Reduce the original 75-recording calibration to public counts, retaining all decision inputs."""
from argparse import ArgumentParser
import json
from pathlib import Path

from fractional_slam_98858 import report_file
from held_ability_closes_98858 import CONTROL, MODES, calibration
from literal_inputs_98785 import check, digest


def reduce_report(full):
    source=report_file(full,CONTROL)
    keep={f"held_{prefix}_{gap}_bounded_mode_{link}"
          for prefix in ("direct","after_tap") for gap in (1,2) for link in MODES.values()}
    reduced=dict(inventory=source["inventory"],full_report_sha256=CONTROL,
                 summary=source["summary"],recordings={})
    for sha,entry in source["recordings"].items():
        check(len(sha)==64 and len(bytes.fromhex(sha))==32,"Unexpected recording identifier")
        stats={k:v for k,v in entry["stats"].items() if k in keep}
        reduced["recordings"][sha]=dict(build=entry["build"],stats=stats)
    check(calibration(source)==calibration(reduced),"Changed mode evidence")
    return reduced


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("full",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    data=(json.dumps(reduce_report(args.full),sort_keys=True,separators=(",",":"))+"\n").encode()
    with args.output.open("xb") as f:
        f.write(data)
    print(len(data),digest(data))
