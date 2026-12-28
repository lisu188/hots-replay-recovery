"""Hold out another 23 current games and scan their full command histories for reuses."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path

from ability_retention_controls_98858 import aggregate, score, table
from literal_inputs_98785 import check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from point_window_frames_98858 import collect

KNOWN = "954f7bb6d2b84f4eb30990a4bcfbbaccbe4d8b2e467b20d49938c9892f438fb6"
PREVIOUS = "88db857d9aa6cd597b051c00e9585f0cc32710179330e4363c54611dd3c47df6"
ADDITIONAL = {
    "13c88525602100f96ed58ae88364f9f579002ce603b540f8f64862c1f6bc85b1": 834857,
    "f03a3dbb255a21b15e72fb4ff1fc104033c9822ac28855a9c15da5f8b3f5d647": 1059242,
    "c33a33c6fc580e78db3f288ade91cf5599a709056ecc1408b6789c8f09f75775": 1361819,
    "a928ba6bba52edb3deb33ba12e11afe097d8817f08dc93b03492a3021baaf2a9": 1851353,
    "badd21389865c44a6cad07cca13d4c7d91885079bd9568949b46aaf60b302b2c": 1212878,
    "5d80210e85e365c788158e42e690e13d97c98ead9e947d26f89fcbec6f06d218": 914942,
    "34dced2b01ee0c02ceaf003939247e7cdd4b019df53433d1fdad5f4fde08ce1e": 1364806,
    "b40cb844262e107b2245513231f9c47362045ffd179baa95ca00be80ab28c6d9": 938925,
    "974a6472414d83f09cb2a71363c8bb0eb92a56525eea6109da559f0fbaaffa32": 1621537,
    "829539b7b86ca83a9a19e17e5e72c72cfba1eec58b072e8fb7e561b1919c230a": 866642,
    "eb2dcd4b45d997dd1777910badca68ce4fb3e87080454ed06e1d94168e68ba4d": 1151580
}


def one(job):
    key, path, output, size=job
    meta=collect(job)
    saved, users, fingerprint=table(output/(key+".private.z"))
    check(saved==meta and meta["build"]==98858, "Expected current control")
    with closing(MPQArchive(path)) as arc:
        raw=read_member(arc,"replay.game.events")
    check(digest(raw)==meta["game"],"Changed source game")
    result=score(raw,users,target_protocol())
    return key, dict(game=meta["game"],index=fingerprint,
                     result=digest(json.dumps(result,sort_keys=True,separators=(",",":")).encode())),result


def measure(cases,previous,controls,inventory,index,workers):
    raw=previous.read_bytes()
    check(digest(raw)==PREVIOUS,"Incorrect December control identity")
    prior=json.loads(raw)["controls"]
    saved=controls.read_bytes()
    check(digest(saved)==KNOWN,"Expected the original 71 controls")
    observed=json.loads(saved)
    raw=inventory.read_bytes()
    check(digest(raw)==observed["controls"],"Different control inventory")
    initial=json.loads(raw)["controls"]
    check(prior.keys().isdisjoint(ADDITIONAL) and len(prior)==12,
          "Repeated control across new panels")
    required=set(prior)|set(ADDITIONAL)
    check(required.isdisjoint(initial),"Duplicate development recording")
    jobs={}
    for path in cases:
        key=digest(path.read_bytes())
        check(key in required and key not in jobs,"Unexpected validation file")
        jobs[key]=(key,path,index,ADDITIONAL.get(key,path.stat().st_size))
    check(jobs.keys()==required and len(jobs)==23,"Missing validation recordings")
    index.mkdir(exist_ok=False)
    fingerprints={}
    results=[]
    used={v["game"] for v in initial.values()}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i,(key,proof,result) in enumerate(pool.map(one,[jobs[k] for k in sorted(jobs)]),1):
            check(proof["game"] not in used,"Reused command data")
            if key in prior:
                check(proof["game"]==prior[key]["game"],"Different December recording")
            used.add(proof["game"])
            fingerprints[key]=proof
            results.append(result)
            if i%4==0:
                print(i,flush=True)
    return dict(control=KNOWN,previous=PREVIOUS,build=98858,games=fingerprints,totals=aggregate(results),
                admission_proven=False,promoted_inputs=0)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("previous","controls","inventory","index","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("cases",type=Path,nargs="+")
    cli.add_argument("--workers",type=int,choices=(1,2,3),default=2)
    args=vars(cli.parse_args())
    out=args.pop("output")
    receipt=measure(**args)
    with out.open("xb") as f:
        f.write((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
    print(receipt["totals"]["totals"])
