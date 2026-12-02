"""Reconstruct current selection events and keep symbolic Symbiote tag dependencies separate."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from blast_wave_98785 import map_inputs
from dragon_control_cohort_98785 import CASES as DRAGONS
from first_sync_selections import opening_members, encode_frame
from initial_talent_tracker import history
from literal_inputs_98785 import CURRENT, ROOT_KEY, check
from match_selections import at, catalog, groups, mask_key, native_observations, plan, remove_items, stream, timeline
from mod_word_98785 import CONTROLS, EXTRA
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from symbiote_stab_98785 import CONTROLS as ABATHURS, SYM
from unit_issues_98785 import map_binding


def identify(raw):
    return {"bytes":len(raw), "sha256":sha256(raw).hexdigest()}


def analyze_selection_bank(path, protocol, build):
    players, game, tracker = opening_members(path,protocol,build)
    tr = list(protocol.decode_replay_tracker_events(tracker))
    setup,heroes,_ = history(tr)
    abathur_players = {player for player,hero in heroes.items() if hero[1]=="HeroAbathur"}
    states = timeline(tr)
    sels, edits = stream(protocol,game)
    bits = 18 if build == 41810 else 22
    low = (1<<bits)-1
    bank = defaultdict(list)
    sym_add = []
    sym_remove = []
    placements = [e for e in tr if e["_eventid"]==1 and e["_gameloop"]==0 and e["m_unitTypeName"]==b"VehicleDragon"]
    activations = [e["_gameloop"] for e in tr if e.get("m_eventName")==b"DragonKnightActivated"]
    first_dragon_delays = []
    for ordinal,row,prior,frame in sels:
        if row["m_controlGroupId"] != 10:
            continue
        tick=row["_gameloop"]
        user=row["_userid"]["m_userId"]
        if user not in players:
            continue
        def state(tag):
            return at(states.get((tag>>bits,tag&low),[]),tick)
        delta=row["m_delta"]
        # Some unrelated heroes have other mask shapes. Collect these detailed paths only
        # on the historic source and two current Abathur recordings and on the Dragon vehicle.
        if placements and activations and tick>=activations[0]:
            v=placements[0]
            key=(v["m_unitTagIndex"]<<bits)|v["m_unitTagRecycle"]
            s=state(key)
            if (key in delta["m_addUnitTags"] and s and s==(activations[0],"VehicleDragon",players[user],True)):
                if build==CURRENT:
                    check(encode_frame(row,prior,protocol)==frame,"Vehicle selection wire differs")
                first_dragon_delays.append(tick-activations[0])
        if players[user] not in abathur_players:
            continue
        check(setup[user][1]==players[user],"Lobby and tracker disagree on controller")
        check(not edits, "Selection bank may have changed outside selection deltas")
        old=bank[user]
        kept=remove_items(old,delta["m_removeMask"])
        added=delta["m_addUnitTags"]
        bank[user]=sorted(set(kept+added))
        def role(tag):
            s=state(tag)
            return s[1] if s and s[2]==players[user] else None
        if (len(old)==1 and role(old[0])=="HeroAbathur" and len(added)==1 and role(added[0])==SYM and
                mask_key(delta["m_removeMask"])==("None",) and delta["m_subgroupIndex"]==0 and
                state(added[0])[3] and state(added[0])[0]<tick):
            sym_add.append((ordinal,row,prior,frame))
        elif (len(old)==2 and sorted(filter(None,map(role,old)))==sorted(("HeroAbathur",SYM)) and not added and
              len(kept)==1 and role(kept[0])=="HeroAbathur" and delta["m_subgroupIndex"]==0):
            slot=next(j for j,t in enumerate(old) if role(t)==SYM)
            pred=1<<slot
            check(delta["m_removeMask"]=={"Mask":(pred.bit_length(),pred)} and not delta["m_addSubgroups"],
                  "Removal differs from indexed removal of the Symbiote")
            sym_remove.append((ordinal,row,prior,frame,slot))
    return sym_add,sym_remove,first_dragon_delays


def control(job):
    path,h,n=job
    check(path.stat().st_size==n,"Unexpected control size")
    p=target_protocol()
    with closing(MPQArchive(path)) as arc:
        header=p.decode_replay_header(arc.header["user_data_header"]["content"])
        check(header["m_ngdpRootKey"]["m_data"].hex()==ROOT_KEY,"Unexpected control root")
    obs=native_observations(path,h,CURRENT)
    obs["content_root"]=ROOT_KEY
    proof={"sha256":h, "selection_frames":obs["frames"]}
    if h in ABATHURS or h in DRAGONS:
        adds,removes,dragon=analyze_selection_bank(path,p,CURRENT)
        if h in ABATHURS:
            proof["single_symbiote_additions"]=len(adds)
            proof["symbiote_removal_positions"]=dict(Counter(r[4] for r in removes))
        if h in DRAGONS:
            proof["first_vehicle_owner_selection_delays"]=dragon
    return obs,proof


def with_tag(row,tag):
    r=deepcopy(row)
    r["m_delta"]["m_addUnitTags"]=[tag]
    return r


def tag_template(row,prior,protocol):
    zero=encode_frame(with_tag(row,0),prior,protocol)
    ones=encode_frame(with_tag(row,0xffffffff),prior,protocol)
    diff=int.from_bytes(zero,"big") ^ int.from_bytes(ones,"big")
    check(len(zero)==len(ones) and diff.bit_count()==32 and int.from_bytes(zero,"big")&diff==0,
          "Dynamic tag boundary differs")
    seen=0
    for i in range(32):
        test=encode_frame(with_tag(row,1<<i),prior,protocol)
        changed=int.from_bytes(test,"big") ^ int.from_bytes(zero,"big")
        check(len(test)==len(zero) and changed.bit_count()==1 and changed&diff and not changed&seen,
              "Changing tag modified non-tag bits")
        seen|=changed
    mask=(~diff & ((1<<(8*len(zero)))-1)).to_bytes(len(zero),"big")
    return {"known_value":zero.hex(),"known_mask":mask.hex()}


def generate(source,gate,ordered,blast,mechanics,curve,abathur,controls,output,jobs):
    check(not output.exists() and jobs>=1,"Need a fresh output directory and positive job count")
    map_binding(gate,ordered,abathur)
    binding=map_inputs(ordered,blast)
    cases=CONTROLS | EXTRA
    paths={sha256(p.read_bytes()).hexdigest():p for p in controls}
    check(len(paths)==len(controls)==len(cases) and paths.keys()==cases.keys(),"Need the pinned current cohort")
    args=[(paths[h],h,cases[h]) for h in sorted(paths)]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        references=list(pool.map(control,args))
    observations=[o for o,summary in references]
    proof=[summary for o,summary in references]
    check(all(set(r["symbiote_removal_positions"])=={0,1} and r["single_symbiote_additions"]>0
              for r in proof if r["sha256"] in ABATHURS),"Missing order or single attachment witnesses")
    dragon_delays=[r["first_vehicle_owner_selection_delays"] for r in proof if r["sha256"] in DRAGONS]
    check(all(len(v)==1 for v in dragon_delays) and dragon_delays.count([1])>=2,
          "Insufficient current witnesses for the original vehicle and selection delay")
    result,wire,_=plan(source,gate,mechanics,curve,observations,CURRENT)
    index=[[r["game_event_ordinal"],r["loop"],28] for r in result["rows"] if r["admitted"]]
    old=load_protocol(41810)
    p=target_protocol()
    adds,removes,first_dragon=analyze_selection_bank(source,old,41810)
    check(first_dragon==[1] and all(r[0] not in {i[0] for i in index} for r in adds+removes),
          "Unresolved selection overlaps a complete selection")
    links,refs=catalog(observations,CURRENT)
    link,=links[SYM]
    tag_records=[]
    for ordinal,row,previous,original in adds:
        decoded=deepcopy(row)
        (group,_),=groups(decoded["m_delta"])
        key=(SYM,group["m_subgroupPriority"],group["m_intraSubgroupPriority"],group["m_count"])
        check(len(refs[key])>=2,"Need matching current selection priorities in both Abathur controls")
        group["m_unitLink"]=link
        tag_records.append({"ordinal":ordinal,"loop":row["_gameloop"],"source_sha256":identify(original)["sha256"],
                            **tag_template(decoded,previous,p)})
    mask_records=[]
    for ordinal,row,previous,original,pos in removes:
        options=[]
        for slot in (0,1):
            altered=deepcopy(row)
            bit=1<<slot
            altered["m_delta"]["m_removeMask"]={"Mask":(slot+1,bit)}
            options.append(encode_frame(altered,previous,p).hex())
        check(len(set(options))==2,"Expected distinct physical masks")
        mask_records.append({"ordinal":ordinal,"loop":row["_gameloop"],"source_sha256":identify(original)["sha256"],
                             "symbiote_before_hero":options[0],"symbiote_after_hero":options[1]})
    ledger=json.dumps(index,separators=(",",":")).encode()
    templates=json.dumps({"single_add":tag_records,"single_remove":mask_records},separators=(",",":")).encode()
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"candidate"
        stage.mkdir()
        for key,data in {"game-inputs.private.bin":wire,"ordinals.private.json":ledger,
                         "conditional-selection-fields.private.json":templates}.items():
            (stage/key).write_bytes(data)
        stage.rename(output)
    return {"source_sha256":SOURCE,"target_build":CURRENT,"content_root":ROOT_KEY,"map_sha256":binding["candidate_sha256"],
            "target_selection_link":link,"controls":proof,"historical_selections":result["selections"],"complete_rows":len(index),
            "known_wire":identify(wire),"ordinal_ledger":identify(ledger),"first_vehicle_owner_selection_delays":first_dragon,
            "deferred_single_symbiote_additions":len(tag_records),"variable_bits_per_single_addition":32,
            "deferred_single_symbiote_removals":len(mask_records),"conditional_templates":identify(templates),
            "verified_target_sync_records":0,"target_simulation_verified":False}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ("source","gate","ordered","blast","mechanics","curve","abathur","output"):cli.add_argument(n,type=Path)
    cli.add_argument("--controls",nargs="+",type=Path,required=True)
    cli.add_argument("--jobs",type=int,default=2)
    print(json.dumps(generate(**vars(cli.parse_args())),indent=2))
