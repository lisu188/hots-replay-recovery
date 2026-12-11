"""Rebuild TEN's opening selections and point commands against physical build-98858 controls."""
import argparse
from contextlib import closing
import json
from pathlib import Path

from mpq_reader import MPQArchive
from native_controls_98858 import BUILD, ROOT, EXPECTED
from opening_birth_wire import target_protocol
from opening_inputs_98785 import check, digest, rebuild, refs
from well_resources_98785 import WELLS

KAEL = "efae33cc2b3e66afc3cff542c37613a80b6e6380a9a8ba5f19ca137c5a8e3892"
CONTROLS = {**EXPECTED, KAEL:1246978}
BASE_SHA = "f3718ec5cabbdd560dbce6f7168d63f386ec9b4598fc7aec8564e62e43f255f0"
LEDGER_SHA = "1de8e3f72245f060af73bf6badb15fd9f25ce64834e5d5fecf24011d204e110f"


def generate(source, tracker_prefix, baseline, replays, output):
    p = target_protocol()
    references = {}
    for path in replays:
        identity = digest(path.read_bytes())
        check(identity in CONTROLS and identity not in references, "Unknown or duplicated control")
        with closing(MPQArchive(path)) as arc:
            header = p.decode_replay_header(arc.header["user_data_header"]["content"])
        check(header["m_ngdpRootKey"]["m_data"].hex() == ROOT, "Wrong content root")
        references[identity] = refs(path,identity,CONTROLS[identity],p,BUILD)
    check(references.keys() == CONTROLS.keys(), "Incomplete 98858 cohort")
    receipt = json.loads((baseline/"receipt.json").read_bytes())
    check((receipt["build"],receipt["root"],receipt["wells_map_sha256"]) == (BUILD,ROOT,WELLS)
          and (receipt["wire_bytes"],receipt["wire_sha256"],receipt["ledger_sha256"]) == (141044,BASE_SHA,LEDGER_SHA)
          and receipt["source_ordinals"] == 17619 and receipt["contiguous_prefix"] == 22
          and receipt["target_sync_verified"] == 0,
          "Unexpected source-bound baseline")
    result = rebuild(source,tracker_prefix,baseline,output,[references[h] for h in sorted(references)],
                     BUILD,ROOT,receipt["wire_bytes"],receipt["wire_sha256"],receipt["ledger_sha256"])
    result["wells_map_sha256"] = WELLS
    result["baseline_ledger_sha256"] = receipt["ledger_sha256"]
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for argument in ("source","tracker_prefix","baseline"):
        cli.add_argument(argument,type=Path)
    cli.add_argument("replays",nargs=6,type=Path)
    cli.add_argument("--private-output",required=True,type=Path)
    cli.add_argument("--report",required=True,type=Path)
    a = cli.parse_args()
    receipt = generate(a.source,a.tracker_prefix,a.baseline,a.replays,a.private_output)
    a.report.write_bytes((json.dumps(receipt,indent=2)+"\n").encode())
