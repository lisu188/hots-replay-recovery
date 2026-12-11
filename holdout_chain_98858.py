"""Score the five independent Anub'arak recordings on fixed closure rules."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from command_chain_controls_98858 import scan
from repeated_unit_controls_98858 import BLIND
from literal_inputs_98785 import digest,check


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output",type=Path);cli.add_argument("replays",nargs=5,type=Path)
    a=cli.parse_args()
    cases={digest(p.read_bytes()):p for p in a.replays}
    check(set(cases)==BLIND,"Incorrect blinded recordings")
    with ProcessPoolExecutor(2) as pool:
        result=list(pool.map(scan,[(cases[k],k,98858) for k in sorted(cases)]))
    with a.output.open("xb") as file:file.write((json.dumps(result,separators=(",",":"))+"\n").encode())
