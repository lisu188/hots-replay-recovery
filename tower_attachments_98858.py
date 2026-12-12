"""Recover the live level-three cannon-tower target link and two TEN Symbiote attachments."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from abathur_orders_98858 import SYM, observe
from command_snapshot_owners import OWNER_FIELDS, OwnerHistory
from encoders import encode_game_events
from literal_inputs_98785 import DRAGON_PACKAGE, SOURCE, check, digest, native_row, pinned
from match_selections import timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import BUILD, ROOT
from native_game_events import Choice, GameEvent, encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from project_rank_targets import lifetime_ends
from repair_r8_command_sequences import encode_physical, iter_frames
from unit_issues_98785 import identity, stock_anchors
from unit_updates_98858 import geometry, json_report, reconstruct

TOWER = "TownCannonTowerL3"
CONTROLS = {
    "24227a6540853e7b2ec21a1b5bcf22708fb4d8aeeb0f0d5ed87ef2a03454e27a":1510004,
    "e4ea38615186e82141a1baebee46f3cf27d6613f385754ae24483b74eb0b9ca8":1835015,
}
PARENT = "6584282cb4d7e598d597360e5ee6001ea605b5a3fa66ae49aba9d8447117b233"
WIRE = "755ca8fbb59fe8477a74ccc688e227bb5a4f7739fe78f0d85cbfc55b4249c24b"


def scan(args):
    stock, path = args
    sha = digest(path.read_bytes())
    pinned(path,CONTROLS[sha],sha)
    p = target_protocol()
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        v = head["m_version"]
        check([v["m_build"],v["m_baseBuild"],head["m_dataBuildNum"]]==[BUILD]*3 and
              head["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Wrong native root")
        details = p.decode_replay_details(read_member(arc,"replay.details"))
        check(details["m_cacheHandles"][-1][8:].hex()==DRAGON_PACKAGE,"Wrong stock map")
        tracker = list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        wire = read_member(arc,"replay.game.events")
    histories = timeline(tracker)
    owners = OwnerHistory(tracker)
    static = stock_anchors(stock,tracker)
    ends = lifetime_ends(tracker,static)
    signatures = set()
    aliases = set()
    recorded = Counter()
    physical = []
    for i,(r,prev,frame) in enumerate(iter_frames(p,wire)):
        k,t = r["_eventid"],r["_gameloop"]
        if k not in (27,105):
            continue
        snap = r["m_target"] if k==105 else r["m_data"].get("TargetUnit")
        if not snap:
            continue
        state = identity(t,snap["m_tag"],histories,owners,22)
        if not state or state[2]!=tuple(snap[f] for f in OWNER_FIELDS):
            continue
        tag, name, _ = state
        link = snap["m_snapshotUnitLink"]
        if link==296 and name!=TOWER:
            aliases.add(name)
        if name!=TOWER:
            continue
        signatures.add((link,snap["m_targetUnitFlags"],snap["m_timer"]))
        check(encode_physical(p,r,prev)==frame and native_encode([native_row(r,prev,p)])==frame,
              "Tower target does not re-encode")
        xyz = tuple(snap["m_snapshotPoint"][axis] for axis in "xyz")
        grounded = static.get(tag)==(xyz,TOWER) and t<ends.get(tag,t+1)
        if k==105:
            recorded["updates"]+=1
            recorded["grounded_updates"]+=int(grounded)
            physical.append(dict(ordinal=i,loop=t,frame_sha256=digest(frame),grounded=grounded))
        elif r["m_abil"] is None and r["m_cmdFlags"]==0x80108 and not any(
                r.get(f) is not None for f in ("m_vector","m_otherUnit","m_unitGroup")):
            recorded["ordinary_orders"]+=1
            recorded["grounded_orders"]+=int(grounded)
    check(signatures=={(296,111,0)} and aliases<={"TownCannonTowerDead"} and
          recorded["grounded_updates"]>0 and recorded["grounded_orders"]>0,
          "Ambiguous or unsupported live tower label")
    return dict(sha256=sha,observed_aliases=sorted(aliases),counts=recorded,updates=physical)


def proof(controls,stock,prior):
    refs = json_report(prior,61258,"eb1662dabb48972fcd88b508f50ede1791e697310a931428234089861ea1f078")
    current = [r for r in refs if r["build"]==BUILD]
    check(len(current)==17 and set(CONTROLS).isdisjoint(r["sha256"] for r in current),"Overlapping evidence")
    old = {}
    for case in current:
        entry = {}
        for label in ("snapshots","geometries"):
            matches = [(s,n) for s,n in case[label] if s[0]==TOWER]
            check(all(s==[TOWER,296,111,0] for s,n in matches),"Prior tower update differs")
            entry[label] = sum(n for s,n in matches)
        if entry["snapshots"]:
            old[case["sha256"]] = entry
    with ProcessPoolExecutor(max_workers=2) as pool:
        fresh = sorted(pool.map(scan, [(stock,path) for path in controls]),key=lambda row:row["sha256"])
    check({case["sha256"] for case in fresh}==set(CONTROLS),"Missing stock control")
    count = sum(x["snapshots"] for x in old.values()) + sum(x["counts"]["updates"] for x in fresh)
    exact = sum(x["geometries"] for x in old.values()) + sum(x["counts"]["grounded_updates"] for x in fresh)
    witnesses = dict(current_labelled_updates=count,current_recordings=len(old)+len(fresh),stock_grounded_updates=exact)
    return dict(build=BUILD,root=ROOT,original=SOURCE,stock=DRAGON_PACKAGE,
                confirmed_source_snapshot_types={TOWER:dict(type_link=296)},snapshot_witnesses={TOWER:witnesses},
                original_cohort=old,new_stock_controls=fresh)



def generate(a, evidence):
    parent = json.loads(pinned(a.parent/"ordinals.private.json",379079,PARENT))
    wire = pinned(a.parent/"game-inputs.private.bin",223569,WIRE)
    p = target_protocol()
    projected = {i:strip(r) for (i,t,k),r in zip(parent,p.decode_replay_game_events(wire),strict=True)
                 if (r["_gameloop"],r["_eventid"])==(t,k)}
    check(len(projected)==23006,"Incomplete parent")
    selected, _, _, _ = observe(a.source,False)
    attempts = selected[SYM]
    check(len(attempts)==54,"Source attachment count differs")
    binding, geo = geometry(a.source,a.gate,a.wells,a.curve,a.catalogs)
    issues = json_report(a.issues,10382,"171396339df7890662bf3292140911dd2129b742baf80f877f96cdfe99b2aa54")
    links = {k:v["type_link"] for k,v in issues["confirmed_source_snapshot_types"].items()}
    links["TownTownHallL2"] = json_report(a.forts,4365,
        "4078f1048a5a383568bf53f1a2c7272e15e4e7a1e59c1fe232dc4a81671ce831")["label"]
    old = json_report(a.updates,11466,"c39c4c36b3f5bd52471eb6376a22699659919f2fd4245a64efdacdeb3fd5ce68")
    witnesses = old["snapshot_witnesses"]
    check(TOWER not in links,"Parent already supports this tower")
    links[TOWER] = evidence["confirmed_source_snapshot_types"][TOWER]["type_link"]
    witnesses.update(evidence["snapshot_witnesses"])
    withheld = Counter()
    retained = {}
    additions = {}
    native = []
    prior_tick = 0
    for i,r in attempts:
        src = r["m_data"]["TargetUnit"]
        name,snap = reconstruct(dict(r,m_target=src),geo,links,witnesses)
        if snap is None:
            check(i not in projected,"Parent target no longer qualifies")
            withheld[name]+=1
            continue
        check(r["m_cmdFlags"]==256 and r["m_abil"]==dict(m_abilLink=166,m_abilCmdIndex=0,m_abilCmdData=None)
              and r["m_unitGroup"] is None and r["m_otherUnit"] is None, "Unexpected attachment shape")
        result = dict(r,m_data={"TargetUnit":snap},m_abil=dict(r["m_abil"],m_abilLink=199),m_vector=None)
        if i in projected:
            check(projected[i]==result and name!=TOWER,"Existing attachment changed")
            retained[i] = name
            continue
        check(name==TOWER and src["m_snapshotUnitLink"]==533 and src["m_tag"]%(1<<18)==1,
              "Projection added an unsupported type")
        tag = ((src["m_tag"]>>18)<<22)+1
        xyz = tuple(src["m_snapshotPoint"][axis] for axis in "xyz")
        target = Choice(2,(111,0,tag,296,12,12,xyz))
        tick = r["_gameloop"]
        native.append(GameEvent(tick-prior_tick,r["_userid"]["m_userId"],27,
                                (256,(199,0,None),target,None,r["m_sequence"],None,None)))
        prior_tick=tick
        additions[i] = result
    check(sorted(additions)==[71533,71902] and len(retained)==6 and sum(withheld.values())==46,
          "Incomplete attachment partition")
    rows = list(additions.values())
    data = encode_game_events(rows,p)
    check(native_encode(native)==data and [x.event for x in iter_game_events(data)]==native and
          [strip(r) for r in p.decode_replay_game_events(data)]==rows,"Tower attachment wire differs")
    ledger = json.dumps([[i,r["_gameloop"],27] for i,r in additions.items()],separators=(",",":")).encode()
    return data, ledger, dict(**evidence,baseline=PARENT,map_sha256=binding["map_sha256"],
        matched_source_attempts=len(attempts),prior_attachments=len(retained),withheld=withheld,
        added=len(rows),added_ordinals=sorted(additions),wire_bytes=len(data),wire_sha256=digest(data),
        index_bytes=len(ledger),index_sha256=digest(ledger),execution_verified=False,sync_added=0)


def write(output, data, ledger, report):
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(data)
        (stage/"ordinals.private.json").write_bytes(ledger)
        (stage/"receipt.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
        check(not output.exists(),"Use a fresh destination")
        stage.rename(output)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source","gate","wells","curve","catalogs","issues","forts","updates","parent","stock","prior","output"):
        cli.add_argument(key,type=Path)
    cli.add_argument("controls",nargs=2,type=Path)
    args = cli.parse_args()
    evidence = proof(args.controls,args.stock,args.prior)
    data, ledger, report = generate(args,evidence)
    write(args.output,data,ledger,report)
    print(json.dumps({key:report[key] for key in ("added","withheld","wire_sha256","index_sha256","snapshot_witnesses")}))
