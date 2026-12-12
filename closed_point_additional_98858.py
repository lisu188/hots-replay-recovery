"""Validate the selected point and close thresholds on additional original 98858 captures."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json

from closed_point_controls_98858 import score, table, windows
from closed_point_runs_98858 import REPORT
from literal_inputs_98785 import check, digest
from point_window_frames_98858 import collect


def extra(job):
    key, path, output, size = job
    meta = collect(job)
    check(meta["build"] == 98858, "Not a current recording")
    frame_path = output / (key+".private.z")
    _, receipt = score((key,path,frame_path))
    return key, dict(bytes=size, game_sha256=meta["game"], index_sha256=receipt["index_sha256"],
                     verified=receipt["verified"], scores=receipt["scores"])


def check_extra(public, paths, frames, base, target, workers):
    check(digest(base.read_bytes()) == REPORT, "Different study")
    original = json.loads(base.read_bytes())["recordings"]
    other = json.loads(public.read_bytes())
    inputs = json.loads(paths.read_bytes())
    check(other and not other.keys() & original.keys(), "Duplicate recording")
    target.mkdir()
    jobs = [(k,Path(inputs[k]),target,v["size"]) for k,v in sorted(other.items())]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        cases = dict(pool.map(extra,jobs))
    digests = {v["game_sha256"] for v in original.values()}
    for key, case in cases.items():
        check(case["game_sha256"] not in digests, "Duplicate game member")
        digests.add(case["game_sha256"])
    scores = {}
    for name in ("104_three","103_two_then_order","104_two","103_three"):
        values = [x["scores"].get(name, [0,0,0]) for x in cases.values()]
        scores[name] = dict(rows=sum(r for r,_,_ in values), wrong=sum(b for _,b,_ in values),
                            max_points=max(n for _,_,n in values), matches=sum(r>0 for r,_,_ in values))
    # Count the subsequent event category separately. It is not a predicate
    # for the point reference, whose window ends after two quiet loops.
    groups = {}
    for key, proof in sorted({**original,**cases}.items()):
        path = (frames if key in original else target)/(key+".private.z")
        meta, users, hash_value = table(path)
        check(hash_value == proof["index_sha256"] and meta["replay"] == key,"Different command index")
        name = proof["group"] if key in original else "additional"
        by_kind = groups.setdefault(name,Counter())
        for items in users.values():
            for _,points,_,gap,kind in windows(items,meta["build"] == 41810):
                if gap >= 3:
                    by_kind[kind] += len(points)
    return dict(base=REPORT, results=scores, next_kind_after_point_window=groups,
                controls={k:dict(sheet=other[k]["sheet"],**v) for k,v in cases.items()})


if __name__ == "__main__":
    cli = ArgumentParser()
    for name in ("public","paths","frames","base","target","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--workers",type=int,default=3)
    argv=vars(cli.parse_args())
    output=argv.pop("output")
    result=check_extra(**argv)
    with output.open("xb") as f:
        f.write((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    print(result["results"],result["next_kind_after_point_window"]["additional"])
