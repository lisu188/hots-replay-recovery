"""Non-emitting comparison of detached 105s against existing ordinary unit orders."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
import json

from anchored_closes_98858 import read_parent
from audit_hero_fields_98858 import pack_target, unpack_target
from first_sync_game import game
from literal_inputs_98785 import SOURCE,SOURCE_GAME_SHA256,check,digest,pinned
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import FAMILY,LEGACY,descriptor,history
from paired_unit_links_98858 import eligible
from repair_r8_command_sequences import encode_physical
from unit_target_equality_98858 import same_tag

BASE = (277779,"d4504199686dd8d6ae110b172c2a1b223cbf33da93c37c700918fc19d33d6fbe")
INDEX = (439020,"bcfee54f83957988cda246001e54d65ea5048d72234060e9476df7598c4a2452")
WIRE = (95720,"dc7889dda055c239ef95738f9f5ff3cc870cc226ad244d142ab2625aa4aba849")
TABLE = (1073198,"fa02c1902baf57dbf4ba1474067afdc93b61058fd03df80b79e8c25ec48a570a")
PROOF = "62ccc5d6e5f9b9c7d7171515bc7db691f7ffb253825e9fbe532b9a052f6cdd96"
CONTROLS = "5aa92f09f8211309a4aade068c004d0e56d476768cbbf41377d0d680d64c08da"


def fields(folder, new):
    raw = pinned(folder/"unit-targets.private.bin", *WIRE)
    index = pinned(folder/"unit-targets.private.jsonl", *TABLE)
    proof = (folder/"report.json").read_bytes()
    check(digest(proof)==PROOF,"Different field evidence")
    excepted = set(json.loads(proof)["prior_position_conflicts"])
    out = {}
    for j,row in enumerate(map(json.loads,index.splitlines())):
        at = j*20
        check(row["bits"] == 154 and row["offset"] == at,"Field alignment")
        chunk = raw[at:at+20]
        snap = unpack_target(chunk,new)
        check(pack_target(snap)==chunk,"Different field roundtrip")
        out[row["ordinal"]] = (row,snap)
    check(len(out)==4786 and excepted <= out.keys(),"Different field census")
    return out,excepted


def ordinary(e):
    return (e["_eventid"]==27 and descriptor(e)==LEGACY
            and set(e["m_data"]) in ({"TargetPoint"},{"TargetUnit"}))


def right(items,c,q):
    """Stop at a physical K+1 order or an adjacent keyed target and state-two pair."""
    if c+1 >= len(items):
        return None
    n,a = items[c+1]
    if a.get("m_sequence")!=q or a["_gameloop"]<=items[c][1]["_gameloop"]:
        return None
    if ordinary(a):
        return "physical",1
    if a["_eventid"] not in (104,105) or c+2>=len(items):
        return None
    m,b = items[c+2]
    if (m==n+1 and b["_eventid"]==103 and b["m_state"]==2
            and b["m_sequence"]==q and b["_gameloop"]==a["_gameloop"]):
        return "paired",2
    return None


def identical(old, target, detached, current):
    return (eligible(old) and eligible(current) and same_tag(old,target) is True
            and old==target and current==detached)


def examine(items,parent,info,exclude,verify,counts):
    uses = Counter(e["m_sequence"] for _,e in items if e["_eventid"] in FAMILY)
    tracks = defaultdict(list)
    for i,e in items:
        if e["_eventid"] in FAMILY and i in parent:
            tracks[parent[i]["m_sequence"]].append(i)
    high = 0
    for j,(i,e) in enumerate(items):
        if e["_eventid"] not in FAMILY:
            continue
        k = e["m_sequence"]
        fresh = k and k>high
        high = max(high,k or 0)
        if i not in parent or not ordinary(e) or not k:
            continue
        c = j+1
        while c<len(items) and items[c][1]["_eventid"] in (104,105) and items[c][1]["m_sequence"] is None:
            c += 1
        updates = items[j+1:c]
        missing = [n for n,r in updates if r["_eventid"]==105 and n not in parent]
        if not missing:
            continue
        counts["ordinary_runs"] += 1
        counts["missing_units"] += len(missing)
        counts["with_fields"] += sum(n in info for n in missing)
        if (not j or not fresh or uses[k]!=1 or c==len(items) or "TargetUnit" not in e["m_data"]
                or e["_gameloop"]-items[j-1][1]["_gameloop"]<3 or tracks[k]!=[i]):
            continue
        h,close = items[c]
        if (h in parent or close["_eventid"]!=103 or close["m_state"]!=0 or close["m_sequence"] is not None
                or any(n in parent for n,r in updates)):
            continue
        bound = right(items,c,k+1)
        if not bound:
            continue
        role,num = bound
        if uses[k+1]!=num or (tracks[k+1] and (role!="physical" or tracks[k+1][0]!=items[c+1][0])):
            continue
        counts["bounded_runs"] += 1
        if any(n not in info or n in exclude for n in missing):
            counts["incomplete_fields"] += 1
            continue
        old = e["m_data"]["TargetUnit"]
        current = parent[i]["m_data"]["TargetUnit"]
        idx,g = divmod(old["m_tag"],1<<18)
        check(current==dict(old,m_tag=(idx<<22)|g,m_snapshotUnitLink=current["m_snapshotUnitLink"])
              and parent[i]==dict(e,m_cmdFlags=0x80108,m_data={"TargetUnit":current},m_vector=None),
              "Projected issue changed")
        for n,r in items[j:c+num+1]:
            verify(n,r,info[n][0] if n in missing else None)
        counts["complete_fields"] += 1
        if all(r["_eventid"]==105 for n,r in updates):
            if all(identical(old,r["m_target"],info[n][1],current) for n,r in updates):
                counts[role+"_exact_runs"] += 1
                counts[role+"_exact_units"] += len(missing)
                yield dict(issuer=i,observed_key=k,close=h,boundary=items[c+num][0],boundary_kind=role,
                           observations=[[n,r["_gameloop"]] for n,r in updates])
            else:
                counts["other_unit_runs"] += 1
        else:
            counts["mixed_runs"] += 1
        if any(a["_eventid"]==b["_eventid"]==105 and same_tag(a["m_target"],b["m_target"])
               for (_,a),(_,b) in zip(updates,updates[1:])) or (
               updates[0][1]["_eventid"]==105 and same_tag(old,updates[0][1]["m_target"])):
            counts["has_adjacent_same_tag"] += 1
        else:
            counts["without_adjacent_same_tag"] += 1


def audit(source,base,folder,controls):
    check(digest(controls.read_bytes().replace(b"\r\n",b"\n"))==CONTROLS,"Wrong masked controls")
    old,raw = game(source,SOURCE,41810)
    check(digest(raw)==SOURCE_GAME_SHA256,"Different source")
    new = target_protocol()
    parent = read_parent(base,BASE,INDEX,new)
    check(len(parent)==26517,"Different parent")
    info,exclude = fields(folder,new)
    users,frames = history(old,raw)

    def verify(n,e,loc):
        prior,data = frames[n]
        check(encode_physical(old,e,prior)==data,"Different source frame")
        if loc:
            check((n,e["_gameloop"],e["_userid"]["m_userId"],digest(data)) ==
                  (loc["ordinal"],loc["loop"],loc["user"],loc["source_frame_sha256"]),"Misbound snapshot")
    counts = Counter()
    found = [record for rows in users.values() for record in examine(rows,parent,info,exclude,verify,counts)]
    ledger = (json.dumps(sorted(found,key=lambda r:r["issuer"]),sort_keys=True,separators=(",",":"))+"\n").encode()
    report = dict(source=SOURCE,parent=BASE[1],fields=WIRE[1],controls=CONTROLS,
                  counts=counts,private_ledger_sha256=digest(ledger),complete_inputs_added=0,
                  sequence_assignments=0,closes_added=0)
    return ledger,(json.dumps(report,indent=2,sort_keys=True)+"\n").encode()


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","base","fields","controls","output"):
        cli.add_argument(name,type=Path)
    args = vars(cli.parse_args())
    out = args.pop("output")
    ledger,report = audit(*args.values())
    out.mkdir()
    (out/"observations.private.json").write_bytes(ledger)
    (out/"report.json").write_bytes(report)
    print(report.decode())
