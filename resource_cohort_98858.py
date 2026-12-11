"""Compare whole resource stacks in all 17 native 98858 controls with the custom TEN setup."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

from bounded_point_sequences_98858 import EXPECTED, EXTRA
from mod_word_98785 import sample
from mod_word_98858 import DETAILS, ROOTS, require
from opening_birth_wire import target_protocol
from validate_point_sequences_98858 import CONTROLS
from well_resources_98785 import WELLS


def compare(prior, details, recordings):
    previous_text = prior.read_text(encoding="utf-8-sig")
    require(sha256(previous_text.encode()).hexdigest()=="79b5cfa3d77b9069a5c8d2a111b04275855e8b7f06eb364f92417379cb63d478",
            "Different previous stock cohort")
    prior_groups = json.loads(previous_text)["groups"]
    old = {(tuple(row["ordered_handles"]),row["map_word"]):row["mod_word"] for row in prior_groups}
    data = details.read_bytes()
    require(sha256(data).hexdigest()==DETAILS,"Different custom TEN setup")
    custom = tuple(h.hex() for h in target_protocol().decode_replay_details(data)["m_cacheHandles"])
    require(len(custom)==5 and custom[-1].endswith(WELLS),"Wrong projected resource stack")
    paths = {sha256(p.read_bytes()).hexdigest():p for p in recordings}
    require(len(recordings)==len(paths)==17 and set(paths)==set(EXPECTED)|EXTRA|CONTROLS,
            "Different physical 98858 control corpus")
    groups, metadata = defaultdict(list), {}
    for key,path in sorted(paths.items()):
        row = sample(path,key,98858)
        require(row["root"]==ROOTS[98858] and all(x.startswith(b"s2ma\0\0EU") and len(x)==40 for x in row["refs"]),
                "Different target root or region")
        signature = tuple(h.hex() for h in row["refs"]),row["map"]
        groups[signature].append((key,row["mod"]))
        metadata.setdefault(signature,row["title"])
    summary, same_prefix = [], Counter()
    stock_subset = set(EXPECTED)|EXTRA
    predicted = comparable = 0
    for signature,pairs in sorted(groups.items()):
        refs,mapword = signature
        words = {v for _,v in pairs}
        require(len(words)==1,"Resource-identical stock recordings report different checksums")
        mod = words.pop()
        previous = old.get(signature)
        common = next((i for i,(l,r) in enumerate(zip(refs,custom)) if l!=r), min(len(refs),len(custom)))
        same_prefix[common] += len(pairs)
        seen = [(k,w) for k,w in pairs if k in stock_subset]
        for k,w in pairs:
            if seen and k not in stock_subset:
                comparable += 1
                predicted += (seen[0][1]==w)
        summary.append(dict(map=metadata[signature],sha256=sorted(k for k,_ in pairs),handles=len(refs),
                            stack_sha256=sha256(bytes.fromhex("".join(refs))).hexdigest(),map_word=hex(mapword),
                            mod_word=hex(mod),previous_mod=hex(previous) if previous is not None else None,
                            build_xor=hex(previous^mod) if previous is not None else None,
                            common_initial_handles=common,exact_premap=refs[:-1]==custom[:-1],exact_stack=refs==custom))
    return dict(build=98858,root=ROOTS[98858],original_groups_98785=len(old),current_recordings=len(paths),
                stock_groups=summary,common_prefix_recordings=dict(same_prefix),heldout_comparable=comparable,
                heldout_predicted=predicted,custom_premap_matches=sum(len(g["sha256"]) for g in summary if g["exact_premap"]),
                custom_full_matches=sum(len(g["sha256"]) for g in summary if g["exact_stack"]))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("prior","details","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("recordings",type=Path,nargs="+")
    a=cli.parse_args()
    result=compare(a.prior,a.details,a.recordings)
    with a.output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2)
        f.write("\n")
    print(json.dumps({k:v for k,v in result.items() if k!="stock_groups"}))
