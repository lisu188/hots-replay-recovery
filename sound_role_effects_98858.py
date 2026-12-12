"""Compare per-object report traces under the conditional opening permutation."""
from argparse import ArgumentParser
from collections import defaultdict
import json
from pathlib import Path

from literal_inputs_98785 import check, pinned
from sound_wait_gate_98858 import MASK, receive

LEDGER = (42833,"c76d5e43cd8addf66a8139b9e92c48de50010170939838957efdcbb560b0b7f6")


def traces(rows):
    by_id = {r[0]:r for r in rows}
    check(len(by_id)==len(rows) and sorted(by_id)==[r[0] for r in rows], "Duplicate or unordered report")
    before, after = defaultdict(list),defaultdict(list)
    objects = {}
    for r in rows:
        at,tick,user,player = r[:4]
        take = by_id[r[9] if r[9] is not None else at]
        check(take[1:4]==[tick,user,player],"Moved a receipt across time or reporters")
        if r[8] is None:
            check(take is r,"Unresolved sound moved")
            continue
        check(objects.setdefault(r[8],r[7])==r[7],"A role identifies two different sounds")
        before[r[8]].append((tick,user))
        after[take[8]].append((tick,user))
    check(len({h&65535 for h in objects.values()})==11 and before==after and set(before)==set(range(11)),
          "Aliased object slots or changed per-object trace")
    return before, after


def exercise(branch):
    data = pinned(branch/"source-sound-bindings.private.jsonl",*LEDGER)
    rows = [json.loads(s) for s in data.splitlines()]
    before,after = traces(rows)
    users = sorted({r[2] for r in rows})
    check(len(users)==10 and all(0<=u<16 for u in users),"Unexpected participant bits")
    eligible = sum(1<<u for u in users)
    cases = transitions = after_disable = 0
    for role,source in before.items():
        check(len({u for _,u in source})==10, "Missing source reporter")
        for subset in range(1<<len(users)):
            required = sum(1<<u for j,u in enumerate(users) if subset & (1<<j))
            # Compare the recovered native writes against a set model of pending reporters.
            wanted = {u for u in users if required & (1<<u)}
            seen = set()
            state = (1,0,0)
            mode = 1
            observed = False
            for (tick,user),(other_tick,other) in zip(source,after[role],strict=True):
                seen.add(user)
                # Disabling periodic dispatch does not block the listener for
                # another already-queued receipt on a still-live object.
                if wanted <= seen:
                    mode = MASK
                    seen.clear()
                observed |= mode==MASK and bool(seen)
                expected = (mode,0,sum(1<<u for u in seen))
                state = receive(*state,other,required,eligible)
                check(tick==other_tick and state==expected,"Unexpected report effect")
                transitions += 1
            cases += 1
            after_disable += int(observed)
    # Moving one report across the reporter boundary or losing its role is not equivalent.
    for slot in (8,9):
        changed = [row.copy() for row in rows]
        changed[0][slot] = 2 if slot==8 else next(r[0] for r in rows if r[2]!=rows[0][2])
        try:
            traces(changed)
        except ValueError:
            continue
        raise ValueError("Invalid trace accepted")
    return dict(ledger=LEDGER[1],role_traces=len(before),known_reports=sum(map(len,before.values())),
                required_subsets_per_role=1<<len(users),trials=cases,transitions=transitions,
                rejected=2,trials_with_mask_after_disable=after_disable,
                assumes_independent_stable_objects=True,callbacks_modeled=False,
                target_handles_verified=0,complete_inputs_added=0,target_sync_values=0)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("branch",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    result = exercise(args.branch)
    with args.output.open("xb") as f:
        f.write((json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
    print(result["trials"],result["transitions"])
