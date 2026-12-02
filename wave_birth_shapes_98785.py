"""Rebuild first-wave wire bytes around the two unknown allocation integers."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import dataclass
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_gate_order_map import definition
from encoders import encode_tracker_events
from first_tier_inputs_98785 import ABATHUR
from literal_inputs_98785 import CONTROLS, DRAGON, ROOT_KEY, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import FIELDS, target_protocol
from opening_inputs_98785 import MORE
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from unit_generation_evidence import BLOCKER_TYPES, game_tags
from verify_signed_tracker import frames
from wave_tracker_98785 import tracker


MAP = "d40d0de0d6ba816e2d0cedb5ca04e5afe93ca2dd9759aa7f711273f284ebe519"
FINAL_MAP = "377ea28789362dc80c1a03023927321cc72934909170a1992a1d7c02111674d1"
FIRST = "e78b8a3bbca961d15db529fb487c154fe24736d7822e1ae1e1ff65f5b6babc57"
ANCHOR = "d17a9e8cd0d540ed03d91b2d50f6aeb8a7efaf04f7ca7a6aead465c1a642a9d6"
CORE = "22ea89bb0e94448ed19e7c4621880712b7872693a42b93d03947620f70a70e62"
LIBRARY = "c7df2bc2fc3b43acffcc54f37a605af646e5dfedbdcb383a54ddc3bc06ebf876"
SHARED = "e313828c13bf3b053abd3d58e5d78da72b111202977f0873617eefbfadc61bd5"


def vint(n):
    check(type(n) is int and 0 <= n < 2**32,"Expected an unsigned replay integer")
    first = (n & 63) << 1
    n >>= 6
    result = bytearray([first | (128 if n else 0)])
    while n:
        following = n & 127
        n >>= 7
        result.append(following | (128 if n else 0))
    return bytes(result)


@dataclass(frozen=True)
class Birth:
    prefix: bytes
    between: bytes
    suffix: bytes

    def fill(self, slot, generation):
        return self.prefix + vint(slot) + self.between + vint(generation) + self.suffix


def shape(delta, kind, owner, upkeep, x, y):
    check(0 <= delta < 2**32 and 0 < len(kind) < 1024 and 0 <= min(owner,upkeep) and max(owner,upkeep)<16
          and 0<=min(x,y) and max(x,y)<256,"Invalid birth fields")
    width = sum(delta >= threshold for threshold in (64,16384,4194304))
    # Versioned choice of delta width, integer event ID, seven-field structure, field 0 integer marker.
    prefix = b"\x03"+vint(width)+b"\x09"+vint(delta)+b"\x09"+vint(1)+b"\x05"+vint(7)+vint(0)+b"\x09"
    between = vint(1)+b"\x09"
    suffix = vint(2)+b"\x02"+vint(len(kind))+kind
    for field, value in enumerate((owner,upkeep,x,y),3):
        suffix += vint(field)+b"\x09"+vint(value)
    return Birth(prefix,between,suffix)


def info(event):
    return tuple(event[k] for k in FIELDS[2:])


def verify_case(path, fingerprint, size, build):
    p = load_protocol(41810) if build==41810 else target_protocol()
    entries,raw,_ = tracker(path,fingerprint,size,build,p)
    count = size_bytes = 0
    for e, prior, offset, length in entries:
        if e["_eventid"]!=1:
            continue
        pattern = shape(e["_gameloop"]-prior,*info(e))
        pair = tuple(e[k] for k in FIELDS[:2])
        check(pattern.fill(*pair)==raw[offset:offset+length],"Independent birth encoder differs")
        count += 1
        size_bytes += length
    return entries,raw,dict(sha256=fingerprint,build=build,physical_births=count,physical_bytes=size_bytes)


def bindings(package, shared, core_root):
    pinned(package,2215779,MAP)
    library=pinned(core_root/"triggerlibs/nativelib.galaxy",230410,LIBRARY).decode("utf-8-sig").replace("\r\n","\n")
    core=ET.fromstring(pinned(core_root/"gamedata/unitdata.xml",17250,CORE))
    children=ET.fromstring(pinned(shared,188555,SHARED))
    native = definition(library,"void","libNtve_gf_CreateUnitsAtPoint2")
    check(native.count("UnitCreate(lp_count, lp_type, lp_flags, lp_player, lp_p, PointGetFacing(lp_p), lp_creatorUnit);")==1,
          "Different native create wrapper")
    parent, = core.findall("CUnit[@id='PATHINGBLOCKER']")
    for k in BLOCKER_TYPES:
        child, = children.findall(f"CUnit[@id='{k.decode()}']")
        check(child.get("parent")=="PATHINGBLOCKER" and not any("Death" in n.tag for n in child),
              "Different blocker parent or explicit death field")
    check(parent.get("default")=="1" and not any("Death" in n.tag for n in parent) and
          parent.find("FlagArray[@index='Untargetable']").get("value")=="1","Different blocker defaults")
    with closing(MPQArchive(package)) as arc:
        objects = read_member(arc,"Objects")
        data = read_member(arc,r"Base.StormData\GameData\UnitData.xml")
        script = read_member(arc,"MapScript.galaxy").decode("utf-8-sig").replace("\r\n","\n")
    document = ET.fromstring(data)
    check(not any(n.get("id") in {*(s.decode() for s in BLOCKER_TYPES),"PATHINGBLOCKER","FootmanMinion"}
                  for n in document),"Map overrides measured units")
    removal=definition(script,"void","gf_RemoveGateBlockersInOrder")
    spawn=definition(script,"void","gf_HistoricalMinionSpawnMinion")
    check("UnitRemove(selected);" in removal and
          "libNtve_gf_CreateUnitsAtPoint2(1, lv_minionUnitType, 0, lp_owner, lp_spawnPoint, null);" in spawn and
          "lv_minionUnitType = libCore_gf_DataMinionUnitTypeFromPreset(lp_type);" in spawn,"Different map call")
    placements=sorted(ET.fromstring(objects).findall("ObjectUnit"),key=lambda n:int(n.get("Id")))
    return placements,dict(map_sha256=MAP,objects_sha256=digest(objects),active_nativelib_sha256=LIBRARY,
                           active_shared_unit_sha256=SHARED,active_core_unit_sha256=CORE,
                           create_wrapper_sha256=digest(native.encode()),wave_create_sha256=digest(spawn.encode()),
                           gate_remove_sha256=digest(removal.encode()))


def ordered_inputs(package,ordered,library_dir):
    pinned(package,2215779,MAP)
    pinned(ordered,2220850,FINAL_MAP)
    def contents(p):
        with closing(MPQArchive(p)) as arc:
            names=arc.read_file("(listfile)").decode("ascii").splitlines()
            check(len(names)==len(set(names))==73,"Unexpected map directory")
            return {key:read_member(arc,key) for key in names}
    base=contents(package)
    final=contents(ordered)
    bpath="Base.StormData\\GameData\\"
    differences={
        bpath+"AbilData.xml":{"CAbilEffectInstant/AnubarakLocustSwarm"},
        bpath+"EffectData.xml":{"CEffectDamage/AnubarakLocustSwarmDamage","CEffectCreateHealer/AnubarakLocustSwarmHeal"},
        bpath+"HeroData.xml":{"CHero/Anubarak","CHero/Nova","CHero/Greymane","CHero/Barbarian"}}
    check(base.keys()==final.keys() and {k for k in final if base[k]!=final[k]}==differences.keys(),
          "Different map content outside declared hero, ability and effect files")
    def records(data):
        groups=defaultdict(list)
        for node in ET.fromstring(data):
            node.tail=None
            groups[node.tag+"/"+node.attrib["id"]].append(ET.tostring(node))
        return groups
    for k,admitted in differences.items():
        old,new=records(base[k]),records(final[k])
        check({i for i in old.keys()|new.keys() if old.get(i)!=new.get(i)}==admitted,
              "Unexpected effective-input record in "+k)
    inputs=("DocumentHeader","DocumentInfo","MapInfo","Objects","Regions","MapScript.galaxy",bpath+"UnitData.xml")
    libs={"gamelib.galaxy":(1179642,"a6384749fbe8f676cbd6ccb9ec1aeac004815d37a8e1c2f8f9f8f176b2bfca09"),
          "mapmechanicslib.galaxy":(428149,"d49dbde21198963f953efa16c8d8bb6b035d2d8bd8f0d41b5989fecbb4e35b1f"),
          "heroeslib.galaxy":(268519,"15f0314a1c48a0391e76e22360847e7ef0c91b12a29da15d79453045c175a683")}
    for name,(size,h) in libs.items():
        pinned(library_dir/name,size,h)
    return dict(parent_sha256=MAP,final_map_sha256=FINAL_MAP,final_map_bytes=2220850,equal_members=70,
                key_identical_members={k:dict(bytes=len(final[k]),sha256=digest(final[k])) for k in inputs},
                changed_records={k:sorted(names) for k,names in differences.items()},
                current_script_libraries={k:h for k,(s,h) in libs.items()})


def run(source,controls,extra,package,ordered,shared,core_root,library_dir,projection,previous,prefix_through_610,output):
    check(not output.exists(),"Choose a fresh output directory")
    model=json.loads(pinned(projection,31365,FIRST))
    anchor=pinned(previous,466,ANCHOR)
    parent=pinned(prefix_through_610,18753,"acfb5db557417be9a3ed71ae9b409ff49dd899906ede889b0cfac2604ae2bfad")
    placements,route=bindings(package,shared,core_root)
    final=ordered_inputs(package,ordered,library_dir)
    target=target_protocol()
    tid,_=target.tracker_event_types[1]
    fields=target.typeinfos[tid][1][0]
    check([k for k,t,i in fields]==list(FIELDS) and [i for k,t,i in fields]==list(range(7)) and
          [target.typeinfos[t] for k,t,i in fields]==[("_int",[(0,32)])]*2+[("_blob",[(0,10)])]+
          [("_int",[(0,4)])]*2+[("_int",[(0,8)])]*2,"Unsupported current birth grammar")
    events,raw,source_receipt=verify_case(source,SOURCE,635140,41810)
    contacts=[]
    sources=[(controls/(h+".StormReplay"),h,n) for h,n in sorted(CONTROLS.items())]
    sources += [(extra/(h+".private.StormReplay"),h,n) for h,n in sorted({**MORE,ABATHUR:971815}.items())]
    for path,h,n in sources:
        ref,_,measured=verify_case(path,h,n,98785)
        if h==DRAGON:
            first=next((e,i) for i,(e,prior,offset,size) in enumerate(ref) if e.get("m_unitTypeName")==b"FootmanMinion")
            measured["first_footman"]=dict(loop=first[0]["_gameloop"],ordinal=first[1],
                                           recorded_tag=[first[0][f] for f in FIELDS[:2]])
        contacts.append(measured)
    shapes=[]
    source_identity=[]
    for row in model["field_projection"]:
        ordinal=row["source_ordinal"]
        event,prior,offset,n=events[ordinal]
        payload=(row["unit_type"].encode(),row["control_player"],row["upkeep_player"],row["x"],row["y"])
        check(event["_gameloop"]==row["loop"] and payload==info(event),"Predicted fields differ from original")
        pattern=shape(row["loop"]-prior,*payload)
        slot,gen=(event[f] for f in FIELDS[:2])
        check(pattern.fill(slot,gen)==raw[offset:offset+n] and pattern.fill(slot,gen)==encode_tracker_events(
            [{**event,"_gameloop":row["loop"]-prior}],target),"Source-tag test case diverged")
        shapes.append(dict(ordinal=ordinal,loop=row["loop"],preceding_tracker_loop=prior,prefix=pattern.prefix.hex(),
                           between=pattern.between.hex(),suffix=pattern.suffix.hex()))
        if ordinal==328:
            first_pattern=pattern
        source_identity.append(pattern.fill(slot,gen))
    check(len(shapes)==42 and shapes[0]["ordinal"]==328,"Different first-wave projection")
    old_pair=(102,2)
    first=events[328][0]
    check(tuple(first[k] for k in FIELDS[:2])==old_pair,"Different source first footman")
    placed=placements[102]
    check((placed.get("Id"),placed.get("UnitType"),placed.get("Position"))==
          ("653","StormGameStartPathingBlocker","171,86,0"),"Different prior placed unit")
    history=[]
    for i,(r,prev,at,size) in enumerate(events):
        if (r.get("m_unitTagIndex"),r.get("m_unitTagRecycle")) not in ((102,1),old_pair):
            continue
        history.append(dict(ordinal=i,loop=r["_gameloop"],event=r["_eventid"],generation=r["m_unitTagRecycle"],
                            bytes=size,sha256=digest(raw[at:at+size])))
    with closing(MPQArchive(source)) as arc:
        game=arc.read_file("replay.game.events")
    mentions=Counter()
    first_mention=None
    for i,e in enumerate(load_protocol(41810).decode_replay_game_events(game)):
        tags=list(game_tags(e))
        if e["_eventid"]==39:
            tags.append(("unit_click",e["m_unitTag"]))
        for field,word in tags:
            if word==(102<<18)+2:
                mentions[field]+=1
                if first_mention is None:
                    first_mention=dict(ordinal=i,loop=e["_gameloop"],field=field)
    targets={r["m_unitTagIndex"] for r,_,_,_ in events if r["_gameloop"]==0 and
             r.get("m_unitTypeName") in BLOCKER_TYPES}
    high=max(r["m_unitTagIndex"] for r,_,_,_ in events if r["_eventid"] in (1,6) and r["_gameloop"]<691)
    counterfactual={first_pattern.fill(i,2) for i in targets}
    counterfactual.add(first_pattern.fill(high+1,1))
    check(len(counterfactual)==55 and high==182,"Unexpected source slot alternatives")
    guaranteed=first_pattern.prefix
    check(frames(anchor,target)[-1][0]["_gameloop"]+610==690 and shapes[0]["preceding_tracker_loop"]==690,
          "Prior segment does not anchor this birth")
    through_690=parent+anchor
    before=frames(through_690,target)
    check(len(before)==349 and before[-1][0]["_gameloop"]==690 and
          digest(through_690)=="5561ee2827766bf6be4793adf2df06e8c4fa4b40ed45523debe6bf95c20f43b6",
          "Different previously reconstructed tracker prefix")
    for pair in ((102,2),(high+1,1)):
        conditional=frames(through_690+first_pattern.fill(*pair),target)
        end=conditional[-1][0]
        check(len(conditional)==350 and tuple(end[f] for f in FIELDS[:2])==pair and
              end["_gameloop"]==691 and info(end)==info(first),"Conditional frame assembly differs")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"pieces"
        stage.mkdir()
        (stage/"anchored-to-first-unknown.partial.private.bin").write_bytes(anchor+guaranteed)
        (stage/"through-first-unknown.partial.private.bin").write_bytes(through_690+guaranteed)
        (stage/"wave-templates.private.json").write_bytes((json.dumps(shapes,indent=2)+"\n").encode())
        stage.rename(output)
    return dict(target_build=98785,target_root_key=ROOT_KEY,route=route,final_map_binding=final,source=source_receipt,
                controls=contacts,current_birth_frames=sum(x["physical_births"] for x in contacts),
                current_birth_bytes=sum(x["physical_bytes"] for x in contacts),source_slot_102_history=history,
                source_footman_mentions=dict(mentions),first_source_game_mention=first_mention,
                known_birth_shapes=len(shapes),tag_independent_bytes=sum((len(s["prefix"])+len(s["between"])+len(s["suffix"]))//2 for s in shapes),
                first_frame=dict(ordinal=328,loop=691,prefix_bytes=len(guaranteed),prefix_hex=guaranteed.hex(),
                                 separator_bytes=len(first_pattern.between),suffix_bytes=len(first_pattern.suffix)),
                anchored_partial_bytes=len(anchor+guaranteed),anchored_partial_sha256=digest(anchor+guaranteed),
                total_partial_bytes=len(through_690+guaranteed),total_partial_sha256=digest(through_690+guaranteed),
                prior_complete_frames=349,prior_prefix_uses_98348_startup_model=True,
                known_parent_bytes=len(anchor),candidate_counterfactual_wires=len(counterfactual),
                source_tag_identity_example_sha256=digest(source_identity[0]),verified_new_full_frames=0,
                verified_target_sync_records=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ("source","controls","extra","package","ordered","shared","core_root","library_dir","projection","previous","prefix_through_610","output"):
        cli.add_argument(arg,type=Path)
    print(json.dumps(run(**vars(cli.parse_args())),indent=2))
