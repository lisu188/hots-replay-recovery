"""Masked reference tests for isolated point commands and state-zero close frames."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from closed_point_controls_98858 import physical, table
from closed_point_runs_98858 import REPORT, ADDITIONAL
from literal_inputs_98785 import SOURCE, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from point_window_frames_98858 import collect

POINT = ("one_per_tick", "preceding_order")
CLOSE = ("next_order", "initial_update", "no_points_three", "no_points_next")
GROUPS = ("98785", "development6", "validation23", "additional10", "final6", "41810")


def proposals(items, old):
    """Match order and timing first. Consult point keys only for anchored closes."""
    counts = Counter(r[3] for r in items if r[2] == 27)
    for j in range(1,len(items)-2):
        issue = items[j]
        if issue[4] != (0x100108 if old else 0x80108) or counts[issue[3]] != 1:
            continue
        left = items[j-1]
        if issue[1]-left[1] < 2:
            continue
        k = j+1
        while k < len(items) and items[k][2] == 104:
            k += 1
        if k+1 >= len(items) or items[k][2] != 103 or items[k][5] != 0:
            continue
        close, right = items[k], items[k+1]
        gap = min(issue[1]-left[1],right[1]-close[1])
        if gap < 2:
            continue
        points = items[j+1:k]
        if old and (close[3] is not None or any(x[3] is not None for x in points)):
            continue
        seq = issue[3]
        forward = right[2] == 27 and right[3] == seq+1
        if points:
            if all(a[1] < b[1] for a,b in zip(points,points[1:])):
                yield "one_per_tick", issue, points, (), gap
            if left[2] == 27 and left[3] == seq-1:
                yield "preceding_order", issue, points, (), gap
            if old or all(x[3] == seq for x in points):
                if forward:
                    yield "next_order", issue, (close,), points, gap
                if gap >= 3 and points[0][1] == issue[1]:
                    yield "initial_update", issue, (close,), points, gap
        else:
            if gap >= 3:
                yield "no_points_three", issue, (close,), (), gap
            if forward:
                yield "no_points_next", issue, (close,), (), gap


def score(job):
    key, path, index, proof, group = job
    meta, users, frame_sha = table(index)
    old = group == "41810"
    check(meta["replay"] == key == digest(path.read_bytes()) and meta["size"] == path.stat().st_size,
          "Recording identity differs")
    if group == "final6":
        check(meta["build"] == 98858 and proof["game"] == meta["game"] and proof["bytes"] == meta["size"],
              "Independent recording differs")
    else:
        check(proof["index_sha256"] == frame_sha and proof["game_sha256"] == meta["game"],
              "Index not from the measured controls")
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc,"replay.game.events")
    check(digest(raw) == meta["game"],"Wrong physical member")
    scores = {name:[0,0,0] for name in POINT+CLOSE}
    wrong = {}
    visited = set()
    for uid, items in users.items():
        for name, issue, events, anchors, gap in proposals(items,old):
            for r in [issue,*events,*anchors]:
                if r[0] not in visited:
                    physical(raw,r,int(uid),old)
                    visited.add(r[0])
            stat = scores[name]
            stat[0] += len(events)
            stat[2] = max(stat[2],len(anchors) or len(events))
            for r in events:
                if r[3] != (None if old else issue[3]):
                    stat[1] += 1
                    wrong.setdefault(name,[r[0],issue[3],r[3],gap,digest(raw[r[6]:r[6]+r[7]])])
    return key, dict(group=group,game=meta["game"],index=frame_sha,checked=len(visited),scores=scores,examples=wrong)


def pinned_receipts():
    import closed_point_runs_98858
    base = Path(closed_point_runs_98858.__file__).parent/"observations"
    data = {}
    for name,pin,field in (("controls",REPORT,"recordings"),("additional",ADDITIONAL,"controls")):
        raw = (base/("closed-point-"+name+"-98858.json")).read_bytes()
        check(digest(raw)==pin,"Prior measurement differs")
        data.update(json.loads(raw)[field])
    return data


def final_recordings(receipts):
    # Git stores JSON as LF. The original acquisition produced CRLF on Windows.
    raw = receipts.read_bytes().replace(b"\r\n", b"\n")
    check(digest(raw) == "16b143173c63407edac65cb045635dc3f37ad21f6869fd3eb38ba18eea53bd5a",
          "Different final six recordings")
    return json.loads(raw)


def measure(paths, original, additional, fresh, receipts, workers):
    files = json.loads(paths.read_bytes())
    proofs = pinned_receipts()
    final = final_recordings(receipts)
    check(len(proofs)==58 and len(final)==6 and not proofs.keys() & final.keys() and
          proofs.keys() | final.keys() == files.keys(), "Different control set")
    if not fresh.exists():
        fresh.mkdir()
        build = [(key, Path(files[key]), fresh, proof["bytes"]) for key, proof in sorted(final.items())]
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for meta in pool.map(collect, build):
                check(meta["build"] == 98858 and meta["game"] == final[meta["replay"]]["game"],
                      "Different final six members")
    jobs = []
    for key,proof in sorted({**proofs,**final}.items()):
        if key == SOURCE:
            continue
        group = "final6" if key in final else proof.get("group","additional10")
        folder = fresh if key in final else additional if group == "additional10" else original
        jobs.append((key,Path(files[key]),folder/(key+".private.z"),proof,group))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        cases = dict(pool.map(score,jobs))
    check(len({x["game"] for x in cases.values()} | {proofs[SOURCE]["game_sha256"]}) == 64,
          "Reused physical member")
    scores = {}
    for name in POINT+CLOSE:
        scores[name] = {}
        for group in GROUPS:
            rows = [v["scores"][name] for v in cases.values() if v["group"] == group]
            scores[name][group] = dict(rows=sum(r for r,_,_ in rows),wrong=sum(b for _,b,_ in rows),
                                       files=sum(n>0 for n,_,_ in rows),max_points=max(m for _,_,m in rows))
    accepted = sorted(name for name,groups in scores.items()
                      if all(g["files"]>=2 and g["wrong"]==0 for g in groups.values()))
    return dict(accepted=accepted,summary=scores,controls=cases)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    for name in ("paths","original","additional","fresh","receipts","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--workers",type=int,default=3)
    args = vars(cli.parse_args())
    out = args.pop("output")
    result = measure(**args)
    with out.open("xb") as f:
        f.write((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    print(result["accepted"])
    for name, groups in result["summary"].items():
        print(name, [(g["rows"],g["wrong"],g["files"]) for g in groups.values()])
