"""Independently expand the conditional wire and restore all original frame boundaries."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from encoders import encode_game_events
from first_sync_game import game
from heroprotocol.decoders import BitPackedDecoder
from key_lifecycle_98858 import FAULTS, audit, read
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from repair_r8_command_sequences import encode_physical, iter_frames
from replay_accounting_98858 import edit
from talent_inverse_98858 import read_report
from verify_unit_overlay_98858 import inverse_unit, reconstruct_unit, supported

FILES = {
    "baseline-27034.zip":"7b3b96d0a36dd2d439ac7cbba4d2354bfb3238c543b2ab8555de500a2bf24002",
    "links.json":"8433980b8b3a1d8f15493c85b626efb933c9d892044c442926f095bac37cde6d",
    "source-to-output.json":"a808e28498b4ef834e1e027bec6d86f38e47aa856a23fdeaac20932192e874d5",
    "conditional-game-inputs.bin":"d348609df7b16681e974c5ceae11888fcafbd461dba786b85d9c81a0dcb3ec65",
    "conditional.json":"3fd2aa7a813830fc654b1f52186533d2f8e6cd6927cb005a483cfe28d737aa81"
}
TRACK = (27,103,104,105)
WATCH = (25,27,28,29,101,102,103,104,105)


def members(z):
    check(tuple(z.namelist())==tuple(FILES),"Wrong archive layout")
    parts = {k:z.read(k) for k in FILES}
    validate_parts(parts)
    return parts


def validate_parts(parts):
    check({k:digest(v) for k,v in parts.items()}==FILES,"Wrong archive member")


def read_base(data,source,p):
    with ZipFile(BytesIO(data)) as z:
        manifest = json.loads(z.read("manifest.json"))
        check(len(set(z.namelist()))==len(z.namelist())==55 and
              set(z.namelist())==set(manifest["files"])|{"manifest.json"},"Incomplete baseline")
        for name,spec in manifest["files"].items():
            part = z.read(name)
            check(len(part)==spec["bytes"] and digest(part)==spec["sha256"],"Changed evidence")
        check(z.read("original/41810.StormReplay")==source.read_bytes() and
              manifest["source_sync_records_preserved"]==308 and manifest["complete_sync_records"]==0,
              "Altered historical or target sync")
        record = z.read("game/all-source-inputs.jsonl")
        blob = z.read("game/unit-targets/fields.bin")
        index = z.read("game/unit-targets/source-index.jsonl")
        wire = z.read("game/sparse-game-inputs.bin")
    typ = p.game_event_types[105][0]
    child, = [v for k,v,_ in p.typeinfos[typ][1][0] if k=="m_target"]
    fields = {}
    for j,line in enumerate(index.splitlines()):
        location = json.loads(line)
        check(location["offset"]==20*j and location["bits"]==154,"Wrong detached boundary")
        raw = blob[j*20:j*20+20]
        reader = BitPackedDecoder(raw,p.typeinfos)
        value = reader.instance(child)
        check(reader.used_bits()==154 and raw[-1]<4,"Bad field size or padding")
        fields[location["ordinal"]] = location,value
    check(len(fields)==4786 and len(blob)==20*len(fields),"Incomplete unit table")
    return fields,wire,record.splitlines()


def sequences(source,lines):
    p,raw = game(source,SOURCE,41810)
    check(digest(raw)==SOURCE_GAME_SHA256 and len(lines)==104257,"Unexpected original")
    base,original,wire,location,prior,high = {},{},{},{},{},{}
    uses,order = defaultdict(list),defaultdict(list)
    top = Counter()
    latest = {}
    changes = 0
    for i,((r,step,data),line) in enumerate(zip(iter_frames(p,raw),lines,strict=True)):
        info = json.loads(line)
        kind,t,u = r["_eventid"],r["_gameloop"],r["_userid"]["m_userId"]
        check(info[:4]==[i,t,u,kind],"Ordinal mismatch")
        if info[4] is not None:
            v = deepcopy(strip(r))
            for difference in info[5]:
                edit(v,difference)
                changes += 1
            base[i] = v
        if kind not in WATCH:
            continue
        wire[i] = step,data
        original[i] = strip(r)
        if kind in (25,101,102):
            latest.pop(u,None)
        elif kind==27:
            latest[u] = i
        prior[i] = latest.get(u)
        high[i] = top[u]
        location[i] = u,len(order[u])
        order[u].append(i)
        q = r.get("m_sequence")
        if kind in TRACK and q:
            uses[u,q].append(i)
            top[u] = max(top[u],q)
    check(len(base)==27034 and changes==15118,"Unexpected parent edits")
    return p,base,original,wire,location,prior,high,uses,order


def point_conditions(method,key,n,lead,right_kind,right_key,selected):
    check(right_key==key+1 and (right_kind==27 or selected),"Boundary is not the next order")
    if lead>=3:
        expected = "point_three"
    elif lead==2 and n==0:
        expected = "point_two_empty"
    elif lead==2 and n>=4:
        expected = "point_two_long"
    else:
        raise ValueError("Ineligible gap or update count")
    check(method==expected,"Wrong timing group")


def follow(i,link,order,pos,uses,original,starts):
    method,b,claimed = link[3:]
    event = original[i]
    key = event["m_sequence"]
    right = original[b]
    q = right["m_sequence"]
    u = event["_userid"]["m_userId"]
    end = pos+2
    while original[order[end]]["_eventid"] in (104,105):
        check(original[order[end]]["m_sequence"] is None,"Another keyed observation")
        end += 1
    z = order[end]
    close = original[z]
    check(close.get("m_state")==0 and close["m_sequence"] is None and
          close["_gameloop"]<right["_gameloop"],"Not a separated close")
    middle = order[pos+2:end]
    start = end+1
    only_points = all(original[n]["_eventid"]==104 for n in middle)
    if method.startswith("point_"):
        check(order[start]==b and event["_eventid"]==104 and only_points,"Different point run")
        gap = event["_gameloop"]-original[order[pos-1]]["_gameloop"]
        point_conditions(method,key,len(middle),gap,right["_eventid"],q,b in starts)
        emit = True
    else:
        check(right.get("m_state")==2 and q>key and method==("jump" if q>key+1 else "next"),
              "Not a higher activation")
        ids = [order[start]]
        if ids[0]!=b:
            r = original[ids[0]]
            check(order[start+1]==b==ids[0]+1 and r["_eventid"] in (104,105)
                  and r["m_sequence"]==q and r["_gameloop"]==right["_gameloop"],"Invalid activation prefix")
            ids.append(b)
        check(uses[u,q]==ids,"Returning key")
        emit = q>key+1 and only_points
    expected = [*middle,z] if emit else [z]
    check(claimed==expected,"Missing or extra followers")
    if emit:
        last = event["m_target"] if event["_eventid"]==104 else None
        for n in middle:
            new = original[n]["m_target"]
            if last is not None:
                check(sum((new[c]-last[c])**2 for c in ("x","y"))>65536,"Short movement")
            last = new
    return expected

def ordinary_census(raw,p):
    from ordinary_command_census_98858 import merge, measure_user
    histories = defaultdict(list)
    for r in p.decode_replay_game_events(raw):
        kind = r["_eventid"]
        implicit = (kind==27 and r["m_cmdFlags"]==0x80108
                    and all(r[k] is None for k in ("m_abil","m_otherUnit","m_unitGroup","m_vector"))
                    and set(r["m_data"]) in ({"TargetPoint"},{"TargetUnit"}))
        histories[r["_userid"]["m_userId"]].append((kind,r.get("m_sequence"),implicit))
    return merge(measure_user(rows) for rows in histories.values())


def verify(source,backup,observations):
    with ZipFile(backup) as z:
        parts = members(z)
    p = target_protocol()
    fields,base_wire,lines = read_base(parts["baseline-27034.zip"],source,p)
    old,base,original,wire,where,prev,high,uses,paths = sequences(source,lines)
    promoted = supported(observations/"paired-unit-links-98858.json")
    extra = read_report(observations/"december-interval-check-98858.json",
                        "88db857d9aa6cd597b051c00e9585f0cc32710179330e4363c54611dd3c47df6")
    for name,key in (("HeroFaerieDragon",470),("HeroBarbarian",542)):
        check(sum(str(key) in v["first"] for v in extra["controls"].values())>=2,"Missing extra control")
        promoted.add((name,key))
    output = parts["conditional-game-inputs.bin"]
    links = json.loads(parts["links.json"])
    starts = {s[0] for s in links}
    check([s[0] for s in links]==sorted(starts) and len(links)==10185,"Wrong start ledger")
    projected = dict(base)
    references = {}
    aliases = {}
    counts = Counter()
    for entry in links:
        check(len(entry) in (3,6),"Invalid record width")
        i,a,old_link = entry[:3]
        r,manager = original[i],original[i+1]
        uid,pos = where[i]
        path = paths[uid]
        q,t = r["m_sequence"],r["_gameloop"]
        previous = original[path[pos-1]]
        check(r["_eventid"]==(104 if old_link is None else 105) and prev[i]==a and a<i and a in base
              and pos>0 and previous.get("m_state")==0 and previous["m_sequence"] is None
              and t>previous["_gameloop"],"Not a separated start")
        check(q==high[i]+1 and uses[uid,q]==[i,i+1] and manager.get("m_state")==2 and
              manager["_gameloop"]==t and r["_userid"]==manager["_userid"],"Not a fresh pair")
        check(original[a]["m_cmdFlags"]==0x100108 and base[a]["m_cmdFlags"]==0x80108 and
              original[a]["m_sequence"]==base[a]["m_sequence"] and original[a]["_eventid"]==27 and
              set(original[a]["m_data"]) in ({"TargetPoint"},{"TargetUnit"}) and
              all(original[a].get(k) is base[a].get(k) is None
                  for k in ("m_abil","m_unitGroup","m_vector","m_otherUnit")),"Bad actor descriptor")
        if old_link is None:
            data = {"TargetPoint":r["m_target"]}
            counts["point_orders"] += 1
        else:
            check(old_link==r["m_target"]["m_snapshotUnitLink"],"Wrong original type")
            data = {"TargetUnit":reconstruct_unit(i,r,wire[i][1],fields,promoted)}
            counts["unit_orders"] += 1
        check(i not in projected and i+1 not in projected and i not in aliases,"Overlapping pair")
        projected[i] = dict(base[a],_gameloop=t,m_sequence=q,m_data=data)
        aliases[i+1] = i
        references[i] = old_link
        if len(entry)==6:
            for n in follow(i,entry,path,pos,uses,original,starts):
                check(n not in projected and n not in aliases,"Overlapping child")
                projected[n] = dict(original[n],m_sequence=q)
                counts["close" if original[n]["_eventid"]==103 else "point_update"] += 1
    ordered = sorted(projected)
    compiled = [projected[n] for n in ordered]
    lookup = {n:k for k,n in enumerate(ordered)}
    lookup.update({m:lookup[i] for m,i in aliases.items()})
    mapping = [lookup.get(n) for n in range(104257)]
    check(mapping==json.loads(parts["source-to-output.json"]) and len(lookup)==62392 and
          len(compiled)==52207,"Wrong ordinal accounting")
    physical = []
    actual = {}
    last = 0
    decoded = p.decode_replay_game_events(output)
    for i,r,item in zip(ordered,decoded,iter_game_events(output),strict=True):
        check(strip(r)==projected[i] and item.event==native_row(r,last,p),"Different event")
        last = r["_gameloop"]
        physical.append(item.event)
        actual[i] = strip(r)
    check(encode_game_events(compiled,p)==native_encode(physical)==output,"Wire mismatch")
    check(encode_game_events([actual[i] for i in base],p)==base_wire,"Different base after removal")
    restored = 0
    for i in lookup.keys()-base.keys():
        r = actual[aliases.get(i,i)]
        envelope = dict(_userid=r["_userid"],_gameloop=r["_gameloop"],m_sequence=r["m_sequence"])
        if i in aliases:
            back = dict(envelope,_event=old.game_event_types[103][1],_eventid=103,m_state=2)
        elif i in references:
            if references[i] is None:
                back = dict(envelope,_event=old.game_event_types[104][1],_eventid=104,
                            m_target=r["m_data"]["TargetPoint"])
            else:
                back = inverse_unit(old,r,references[i],r["_gameloop"],True)
        else:
            back = dict(r,m_sequence=None)
        step,raw = wire[i]
        check(back==original[i] and encode_physical(old,back,step)==raw,"Expansion changed a frame")
        restored += len(raw)
    life = audit([read(i,row) for i,row in original.items() if row["_eventid"] in TRACK],
                 [read(i,actual[i]) for i in ordered if actual[i]["_eventid"] in TRACK])
    check(not any(life[k] for k in FAULTS),"Command key conflict")
    return dict(conditional=True,source_rows=len(lines),parent_rows=len(base),
                paired_source_frames=2*len(aliases),additional_source_frames=len(lookup)-len(base),
                ordinary_base=ordinary_census(base_wire,p),ordinary_conditional=ordinary_census(output,p),
                restored_extra_frame_bytes=restored,methods=counts,life=life,wire_bytes=len(output),
                wire_sha256=digest(output),output_rows=len(ordered),missing=mapping.count(None),
                promoted_inputs=0,original_sync_preserved=308,verified_target_sync=0,
                exact_legacy_semantics_verified=False,playback_verified=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","backup","observations"):
        cli.add_argument(name,type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())),sort_keys=True,indent=2))
