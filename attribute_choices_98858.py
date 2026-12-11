"""Reconstruct the original TEN attribute selections that resolve in current lobby tables."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path
from struct import Struct
from tempfile import TemporaryDirectory

from battlelobby_attribute_layer import decode_layer, encode_layer
from bounded_point_sequences_98858 import EXPECTED, EXTRA
from literal_inputs_98785 import SOURCE, check
from mod_word_98858 import ROOTS
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from public_qm_fixtures import CASES
from validate_point_sequences_98858 import CONTROLS
from well_resources_98785 import WELLS

HEADER = Struct("<BII")
RECORD = Struct("<IIBI")


def digest(raw):
    return sha256(raw).hexdigest()


def read_member_records(raw, protocol):
    check(len(raw)>=HEADER.size,"Truncated attribute header")
    source,namespace,count = HEADER.unpack_from(raw)
    check(len(raw)==HEADER.size+count*RECORD.size,"Attribute count does not match member length")
    rows = list(RECORD.iter_unpack(raw[HEADER.size:]))
    decoded = protocol.decode_replay_attributes_events(raw)
    check((source,namespace)==(decoded["source"],decoded["mapNamespace"]),"Attribute header differs")
    lookup = {(s,v["namespace"],i):v["value"] for s,entries in decoded["scopes"].items()
              for i,items in entries.items() for v in items}
    check(len(lookup)==count==len({(s,n,i) for n,i,s,_ in rows}) and
          all(lookup[s,n,i]==w.to_bytes(4,"big").strip(b"\0") for n,i,s,w in rows),
          "Independent attribute parsing or assignment uniqueness differs")
    return (source,namespace),rows


def resolve_slots(rows, tables, selections):
    """Intersect all the recorded player choices to identify the actual BattleLobby slot per wire scope."""
    grouped = defaultdict(dict)
    for ns,identifier,scope,word in rows:
        key = ns,identifier
        flag,values = selections[key][:2]
        if flag==0:
            check(scope==16 and values==[word],"Global BattleLobby attribute differs")
        else:
            check(flag==1 and scope!=16 and word in tables[key],"Unsupported player attribute")
            grouped[scope][key] = word
    result = {}
    for scope,assignments in sorted(grouped.items()):
        candidates = [s for s in range(16)
                      if all(s<len(selections[k][1]) and selections[k][1][s]==w for k,w in assignments.items())]
        check(len(candidates)==1,"No unique BattleLobby slot agrees with every selected player value")
        result[scope] = candidates[0]
    check(len(result)==len(set(result.values())),"Several physical scopes use the same BattleLobby slot")
    return result


def inspect(path, expected, build):
    check(digest(path.read_bytes())==expected,"Different physical recording")
    p = target_protocol() if build==98858 else load_protocol(build)
    with closing(MPQArchive(path)) as arc:
        h = p.decode_replay_header(arc.header["user_data_header"]["content"])
        version=h["m_version"]
        check((version["m_build"],version["m_baseBuild"],h["m_dataBuildNum"])==(build,)*3,"Mixed build")
        if build==98858:
            check(h["m_ngdpRootKey"]["m_data"].hex()==ROOTS[98858],"Different current content root")
        data=read_member(arc,"replay.attributes.events")
        battle=read_member(arc,"replay.server.battlelobby")
        details=p.decode_replay_details(read_member(arc,"replay.details"))
    header,rows=read_member_records(data,p)
    profile="legacy-10" if build==41810 else "observed-11"
    layer=decode_layer(battle,profile)
    check(encode_layer(layer,profile)==battle,"BattleLobby did not re-encode byte for byte")
    tables={(a.namespace,a.identifier):a.values for a in layer.attributes}
    selected={}
    defaults={}
    for attr in layer.attributes:
        defaults[attr.namespace,attr.identifier]={attr.values[i] for i,_ in attr.default_choice.values}
    for entry in layer.selections:
        k=entry.namespace,entry.identifier
        selected[k] = (entry.choice.tag,[tables[k][i] for i,_ in entry.choice.values],entry.choice.values)
    check(set(tables)==set(selected) and len(selected)==len(layer.selections),"Inconsistent catalogue")
    slots=resolve_slots(rows,tables,selected)
    order=list(dict.fromkeys((n,i) for n,i,_,_ in rows))
    check(set(order)==set(tables),"Unserialized attribute definition")
    metadata=dict(sha256=expected,bytes=path.stat().st_size,attribute_sha256=digest(data),
                  attribute_bytes=len(data),battlelobby_sha256=digest(battle),records=len(rows),
                  definitions=len(tables),header=list(header),
                  resolved_player_scopes=len(slots),identity_scope_map=all(s-1==slot for s,slot in slots.items()),
                  map_handle=details["m_cacheHandles"][-1][8:].hex())
    if build==41810:
        metadata["recorded_day"]=(date(1601,1,1)+timedelta(days=details["m_timeUTC"]//864000000000)).isoformat()
    expected_order=[(n,i,s) for n,i in order for s in ([16] if selected[n,i][0]==0 else sorted(slots))]
    check(expected_order==[(n,i,s) for n,i,s,_ in rows],"Physical attribute scope ordering differs")
    return metadata,rows,tables,selected,slots,order,defaults


def historical_features(old,source,slots,refs,queues):
    """Translate the original absence of draft bans and pre-2019 mastery rings."""
    data={(i,s):w for n,i,s,w in source if n==999}
    no=int.from_bytes(b"no","big")
    amm=int.from_bytes(b"Amm","big")
    ban_words={4043:0,4044:no,4045:0,4046:no}
    check(data[3009,16]==amm and data[4021,16]==0 and
          all(data[i,16]==0 for i in (4023,4025,4028,4030)) and
          all(data[i,16]==no for i in (4024,4026,4029,4031)),"Historical lobby used a different draft")
    for q in queues:
        assignments={(i,s):w for n,i,s,w in q[1] if n==999}
        check(assignments[3009,16]==amm and assignments[4021,16]==0 and
              all(assignments[i,16]==w for i,w in ban_words.items()),"A historical Quick Match contradicts the third-ban encoding")
    check(old["recorded_day"]<"2019-10-15" and all(4054!=i for _,i,_,_ in source),"Source does not predate mastery rings")
    delta={(999,i,16):w for i,w in ban_words.items()}
    delta.update({(999,4054,s):0 for s in slots})
    for r in refs:
        for (n,i,_),w in delta.items():
            check(r[6][n,i]=={w} and r[2][n,i].count(w)==1,"No unique current default for the historical feature")
    rings=Counter(w for r in refs for n,i,_,w in r[1] if (n,i)==(999,4054))
    check(rings[0] and len(rings)>1,"Missing positive or negative physical control for equipped rings")
    return delta,dict(no_ring=rings[0],equipped=sum(rings.values())-rings[0],old_quick_match_controls=len(queues))


def generate(original, wells, historical_queues, controls, output):
    check(not output.exists() and digest(wells.read_bytes())==WELLS,"Wrong map or an occupied destination")
    paths={digest(path.read_bytes()):path for path in controls}
    check(len(paths)==len(controls)==17 and set(paths)==set(EXPECTED)|EXTRA|CONTROLS,"Incorrect 98858 cohort")
    old,source,tables,selection,slots,_,_=inspect(original,SOURCE,41810)
    refs=[inspect(p,k,98858) for k,p in sorted(paths.items())]
    older_paths={digest(p.read_bytes()):p for p in historical_queues}
    old_queue_info={CASES[0][1]:75589,CASES[1][1]:95301}
    check(older_paths.keys()==old_queue_info.keys() and len(historical_queues)==2,"Different Quick Match controls")
    queues=[inspect(older_paths[key],key,build) for key,build in old_queue_info.items()]
    orders={tuple(r[5]) for r in refs}
    keys=set(refs[0][2])
    check(all(set(r[2])==keys for r in refs),"Current catalogue membership varies")
    check(len(orders)==1 and len({tuple(r[0]["header"]) for r in refs})==1,"Current attribute order or header varies")
    ordered=next(iter(orders))
    header=tuple(refs[0][0]["header"])
    check(all(tuple(q[0]["header"])==header for q in queues) and tuple(queues[-1][5])==ordered,
          "Recent Quick Match header or ordered attribute definitions disagree with 98858")
    accepted={}
    reasons={}
    selected_indices={}
    source_tags={k:e[0] for k,e in selection.items()}
    index_basis=Counter()
    for n,i,s,w in source:
        k=n,i
        key=n,i,s
        if k not in keys:
            reasons[key]="absent_current_definition"
            continue
        if any(r[3][k][0]!=source_tags[k] for r in refs):
            reasons[key]="different_current_scope"
            continue
        positions=[tuple(index for index,val in enumerate(r[2][k]) if val==w) for r in refs]
        if not all(positions):
            reasons[key]="missing_current_value"
            continue
        accepted[key]=w
        original_slot=0 if s==16 else slots[s]
        original_index=selection[k][2][original_slot][0]
        if len(set(positions))==1 and len(positions[0])==1:
            selected_indices[key]=positions[0][0]
            index_basis["unique_current_value"]+=1
        elif all(r[2][k]==tables[k] and r[2][k][original_index]==w for r in refs):
            selected_indices[key]=original_index
            index_basis["source_choice_identical_ordered_table"]+=1
        else:
            selected_indices[key]=None
            index_basis["value_only"]+=1
    # Use the current declaration order, with original TEN wire scopes for that declaration.
    # Never fill a target-only attribute with the selection of another player or replay.
    expected=sorted((*k,w) for k,w in accepted.items())
    projection=[(n,i,s,w) for n,i in ordered for s in sorted(slots.keys()|{16})
                if (w:=accepted.get((n,i,s))) is not None]
    check(sorted(projection)==expected,"Projection changed a retained selection")
    wire=HEADER.pack(*header,len(projection))+b"".join(RECORD.pack(*r) for r in projection)
    parsed,check_rows=read_member_records(wire,target_protocol())
    check(parsed==header and check_rows==projection,"Current-format readback failed")
    index={r[:3]:j for j,r in enumerate(source)}
    by_id=Counter()
    for (n,i,s),reason in reasons.items():
        by_id[f"{n}/{i}/{reason}"]+=1
    target_only=[k for k in ordered if k not in tables]
    private_indices=[[index[(n,i,s)],s,n,i,selected_indices[n,i,s]] for n,i,s,_ in projection]
    ledger=json.dumps(private_indices,separators=(",",":")).encode()
    slot_keys=[(n,i,s) for n,i in ordered for s in ([16] if refs[0][3][n,i][0]==0 else sorted(slots))]
    extra,evidence=historical_features(old,source,slots,refs,queues)
    check(accepted.keys().isdisjoint(extra),"Historical-only field listed twice")
    qualified=accepted|extra
    qualified_rows=[(*k,qualified[k]) for k in slot_keys if k in qualified]
    supplemental=HEADER.pack(*header,len(qualified_rows))+b"".join(RECORD.pack(*r) for r in qualified_rows)
    check(read_member_records(supplemental,target_protocol())==(header,qualified_rows),"Supplemental attribute readback differs")
    values=bytearray(HEADER.pack(*header,len(slot_keys)))
    masks=bytearray(b"\xff"*HEADER.size)
    catalogue_unknown=Counter()
    for n,i,s in slot_keys:
        key=(n,i,s)
        if key in qualified:
            value,variable=qualified[key],0
        else:
            possible={w for r in refs for w in r[2][n,i]}
            value=next(iter(possible))
            variable=0
            for other in possible:
                variable|=value^other
            value &= ~variable
            catalogue_unknown[f"{n}/{i}"]+=variable.bit_count()
        values.extend(RECORD.pack(n,i,s,value))
        masks.extend(b"\xff"*9+(0xffffffff^variable).to_bytes(4,"little"))
    check(len(masks)==len(values)==HEADER.size+len(slot_keys)*RECORD.size,"Masked wire length differs")
    report=dict(build=98858,root=ROOTS[98858],original=old,map_sha256=WELLS,
                controls=[r[0] for r in refs],older_quick_match=[r[0] for r in queues],
                physical_current_records=sum(r[0]["records"] for r in refs),
                source_selections=len(source),retained=len(projection),unresolved_or_retired=dict(by_id),
                source_definitions=len(tables),shared_definitions=len(tables.keys()&keys),
                current_definitions=len(ordered),target_only_definitions=[list(k) for k in target_only],
                index_basis=dict(index_basis),layout_records=len(slot_keys),masked_bytes=len(values),
                new_fields_by_id=dict(Counter(i for _,i,_ in extra)),feature_checks=evidence,
                qualified=len(qualified),unresolved_layout_rows=len(slot_keys)-len(qualified),
                qualified_bytes=len(supplemental),qualified_sha256=digest(supplemental),
                determined_layout_bits=sum(b.bit_count() for b in masks),catalogue_variables=dict(catalogue_unknown),
                known_value_sha256=digest(values),known_mask_sha256=digest(masks),
                sparse_wire_bytes=len(wire),sparse_wire_sha256=digest(wire),index_sha256=digest(ledger),
                target_complete=False,custom_map_published_lobby_available=False)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"lobby"
        stage.mkdir()
        (stage/"retained-attributes.private.bin").write_bytes(wire)
        (stage/"qualified-attributes.private.bin").write_bytes(supplemental)
        (stage/"source-rows-and-current-indices.private.json").write_bytes(ledger)
        (stage/"layout-values.private.bin").write_bytes(values)
        (stage/"layout-mask.private.bin").write_bytes(masks)
        (stage/"receipt.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
        stage.rename(output)
    return report


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("original","wells","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("historical_queues",nargs=2,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    r=generate(**vars(cli.parse_args()))
    print(json.dumps({k:r[k] for k in ("physical_current_records","retained","unresolved_or_retired","sparse_wire_sha256")}))
