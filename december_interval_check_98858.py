"""Cross-check earlier interval rules on twelve independent 98858 recordings."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from closed_point_controls_98858 import table
from literal_inputs_98785 import check, digest
from ordinary_interval_controls_98858 import inspect
from paired_unit_links_98858 import score as score_links
from repeated_order_controls_98858 import score as score_points, summarize as summarize_points
from repeated_unit_controls_98858 import score as score_units, summarize as summarize_units
from talent_inverse_98858 import read_report, PINS

INDEXES = "be1560d992d02d608303114048f521a5f8c9a0056a7845e96f22c65780c0b185"
CONTROL = "december-unit-controls-98858.json"
LINKS = (470,542)


def calculate(job):
    key,_,_,proof = job
    build,k,intervals = inspect(job)
    a,points = score_points(job)
    b,units,timing = score_units(job)
    c,links = score_links((*job,set(LINKS)))
    check(k==a==b==c==key and build=="98858","Mixed controls")
    check(points["game"]==units["game"]==links["game"]==proof["game"],"Mixed game members")
    return key,intervals,points,units,timing,links


def measure(inventory,index,files,workers,create_index=False):
    controls = read_report(inventory,PINS[CONTROL])["controls"]
    inputs = {digest(f.read_bytes()):f for f in files}
    check(inputs.keys()==controls.keys() and len(files)==len(controls)==12,"Different sample")
    if create_index:
        from point_window_frames_98858 import collect
        index.mkdir()
        requests = [(key,inputs[key],index,spec["bytes"]) for key,spec in sorted(controls.items())]
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for meta in pool.map(collect,requests):
                check(meta["game"]==controls[meta["replay"]]["game"],"Wrong game for index")
    jobs = []
    for key in sorted(controls):
        path = index/(key+".private.z")
        meta,_,sha = table(path)
        spec = controls[key]
        check(meta["size"]==spec["bytes"] and meta["game"]==spec["game"],"Changed reference")
        jobs.append((key,inputs[key],path,dict(spec,group="98858",index=sha)))
    signature = digest(" ".join(row[-1]["index"] for row in jobs).encode())
    check(signature==INDEXES,"Different per-user event indices")
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(calculate,jobs))
    totals = defaultdict(Counter)
    refs = {}
    for key,stats,points,units,timing,links in results:
        for name,part in stats.items():
            totals[name].update(part)
        refs[key] = dict(game=links["game"],intervals=stats,links=links["counts"],first=links["first"],
                         point_errors=points["examples"],unit_errors=units["examples"])
    check(len({v["game"] for v in refs.values()})==12,"Repeated game")
    pt = summarize_points({v[0]:v[2] for v in results})
    un = summarize_units([(v[0],v[3],v[4]) for v in results])
    links = {}
    for link in LINKS:
        counts = [v["links"].get(link,0) for v in refs.values()]
        links[link] = dict(files=sum(bool(v) for v in counts),orders=sum(counts))
    return dict(build=98858,inventory=PINS[CONTROL],index_signature=INDEXES,intervals=totals,
                points={k:pt[k] for k in ("3/0/1/any","2/0/1/0","2/0/1/4+","1/0/1/any")},
                units={k:un["summary"][k] for k in ("2/1/Z","2/1/any","3/1/any","1/1/any")},
                links=links,controls=refs,inputs_added=0,implementation_equivalent=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("inventory",type=Path)
    cli.add_argument("index",type=Path)
    cli.add_argument("files",type=Path,nargs="+")
    cli.add_argument("--workers",type=int,choices=(1,2,3),default=2)
    cli.add_argument("--create-index",action="store_true")
    cli.add_argument("--output",type=Path,required=True)
    args = vars(cli.parse_args())
    out = args.pop("output")
    result = measure(**args)
    with out.open("xb") as f:
        f.write((json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
    for name in ("intervals","points","units","links"):
        print(name,result[name])
