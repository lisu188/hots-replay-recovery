"""Rebuild two attached Symbiote instant-issue families using exact tracker killer tags."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from encoders import encode_game_events, encode_tracker_events
from first_tier_inputs_98785 import stripped
from literal_inputs_98785 import ROOT_KEY, check, digest, native_row, pinned
from match_selections import remove_items
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from symbiote_release_98785 import ABILITY as CANCEL, simple, tracker_state
from symbiote_stab_98785 import BLAST, CONTROLS, GALAXY, HISTORICAL, MONSTER, SYM, XML, catalog as stab_catalog

BURST, SHIELD = SYM+"SpikeBurst", SYM+"Carapace"


def catalog(historical, xml, galaxy, package):
    stab_catalog(historical,xml,galaxy,package)
    old,=[h for h in json.loads(pinned(historical,417280,HISTORICAL)) if h["id"]=="Abathur"]
    card={a["id"]:a for a in old["abilities"][SYM]}
    check(card[BURST]["shortcut"]=="W" and "damage to nearby enemies" in card[BURST]["description"]
          and card[SHIELD]["shortcut"]=="E" and "Shields the assisted ally" in card[SHIELD]["description"],
          "Different historical instant actions")
    root=ET.fromstring(pinned(xml,309244,XML))
    unit,=root.findall(f"CUnit[@id='{SYM}']")
    tree={n.get("id"):n for n in root if n.tag.startswith("CAbil")}
    builtins={r.get("Link") for r in unit.findall("AbilArray")}
    instant={i for i in builtins if i in tree and tree[i].tag=="CAbilEffectInstant"}
    check(instant=={CANCEL,BURST,SHIELD},"Different ordinary hero-specific instant set")
    edges=[
        (BURST,"Effect[@value='SpikeBurstCastSearch']"),
        ("SpikeBurstCastSearch","AreaArray[@Effect='AbathurSpikeBurstHostPersistent']"),
        ("AbathurSpikeBurstHostPersistent","PeriodicEffectArray[@value='AbathurSymbioteSpikeBurstDamageSearch']"),
        (BURST+"DamageSearch",f"AreaArray[@Effect='{BURST}ImpactSet']"),
        (BURST+"ImpactSet",f"EffectArray[@value='{BURST}DamageSwitch']"),
        (BURST+"DamageSwitch",f"CaseDefault[@value='{BURST}Damage']"),
        (BURST+"Damage","Amount[@value='120']"),
        (SHIELD,"Effect[@value='CarapaceEvolutionSearchArea']"),
        ("CarapaceEvolutionSearchArea","SearchFilters[@value='-;Neutral,Enemy']"),
        ("CarapaceEvolutionSearchArea","AreaArray[@Effect='CarapaceEvolutionApplySet']"),
        ("CarapaceEvolutionApplySet",f"EffectArray[@value='{SHIELD}ApplyShieldSet']"),
        (SHIELD+"ApplyShieldSet",f"EffectArray[@value='{SHIELD}ApplyShieldSwitch']"),
        (SHIELD+"ApplyShieldSwitch","CaseDefault[@value='CarapaceEvolutionApplyShield']"),
        ("CarapaceEvolutionApplyShield","Behavior[@value='CarapaceEvolutionShield']"),
        ("CarapaceEvolutionShield","DamageResponse/ModifyScoreArray[@Value='Healing']")]
    for ability,slot in ((BURST,"Ability2"),(SHIELD,"Ability3")):
        check(unit.find(f"CardLayouts/LayoutButtons[@Slot='{slot}'][@AbilCmd='{ability},Execute']") is not None
              and tree[ability].find("Cost/Cooldown").attrib=={"TimeStart":"0.5","TimeUse":"6"},
              "Unexpected command button or stock cooldown")
    for id_,query in edges:
        check(any(n.find(query) is not None for n in root if n.get("id")==id_),id_+" "+query)
    ids={id_ for id_,query in edges}|{SYM,CANCEL}
    with closing(MPQArchive(package)) as arc:
        for key in read_member(arc,"(listfile)").decode("ascii").splitlines():
            if key.lower().startswith("base.stormdata\\gamedata\\") and key.lower().endswith(".xml"):
                check(not any(n.get("id") in ids for n in ET.fromstring(read_member(arc,key))),"Map changes instant route")


def damage_witness(life, tick, commands, prior, birth_node, team):
    """Keep the one contemporaneous instant if the new generation had no other command.

    An exact repeat of the allied unit attachment that preceded birth is admissible.
    """
    relevant=[r for r in commands if life.born<=r["_gameloop"]<=tick]
    concurrent=[r for r in relevant if r["_gameloop"]==tick and simple(r)]
    if len(concurrent)!=1:
        return None
    own=concurrent[0]
    earlier=[r for r in relevant if r is not own]
    if not earlier:
        return own["m_abil"]["m_abilLink"],False
    if len(earlier)!=1 or len(prior)!=1:
        return None
    echo=earlier[0]
    base=prior[0]
    target=echo["m_data"].get("TargetUnit")
    if (target is None or echo["m_abil"] is None or not life.born<echo["_gameloop"]<tick or
        not all(echo.get(k)==base.get(k) for k in ("m_abil","m_data","m_cmdFlags","m_otherUnit","m_unitGroup")) or
        target["m_snapshotControlPlayerId"]!=11+team or
        (target["m_snapshotPoint"]["x"]//4096,target["m_snapshotPoint"]["y"]//4096)!=(birth_node["m_x"],birth_node["m_y"])):
        return None
    return own["m_abil"]["m_abilLink"], True


def sample(path,key,size,build):
    pinned(path,size,key)
    p=load_protocol(41810) if build==41810 else target_protocol()
    bits=18 if build==41810 else 22
    with closing(MPQArchive(path)) as arc:
        h=p.decode_replay_header(arc.header["user_data_header"]["content"])
        check(h["m_version"]["m_build"]==h["m_version"]["m_baseBuild"]==h["m_dataBuildNum"]==build and
              (build==41810 or h["m_ngdpRootKey"]["m_data"].hex()==ROOT_KEY),"Build differs")
        lobby=p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        track,raw=(read_member(arc,k) for k in ("replay.tracker.events","replay.game.events"))
    uid,owner,lives=tracker_state(p,track,lobby)
    team=lobby[owner-1]["m_teamId"]
    by_key={life.key:life for life in lives}
    born={}
    dead={}
    kills=defaultdict(list)
    rewards=[]
    prev=off=0
    for r in p.decode_replay_tracker_events(track):
        kind,tick=r["_eventid"],r["_gameloop"]
        n,rest=divmod(r["_bits"],8)
        check(n>0 and not rest,"Invalid tracker frame")
        tag=r.get("m_unitTagIndex"),r.get("m_unitTagRecycle")
        if kind in (1,6):
            born[tag]=r
        if kind==2:
            dead[tag]=tick
            killer=r["m_killerUnitTagIndex"],r["m_killerUnitTagRecycle"]
            if killer in by_key and r["m_killerPlayerId"]==owner:
                check(encode_tracker_events([{**stripped(r),"_gameloop":tick-prev}],p)==track[off:off+n],
                      "Physical killer assignment differs")
                kills[killer,tick].append(tag)
        if r.get("m_eventName")==b"TalentChosen" and any(v["m_key"]==b"PlayerID" and v["m_value"]==owner for v in r["m_intData"]):
            rewards.extend(v["m_value"] for v in r["m_stringData"] if v["m_key"]==b"PurchaseName")
        prev,off=tick,off+n
    check(all(b"Hivemind" not in name for name in rewards),"Secondary hat auto-casts require separate accounting")
    monsters=[(r["_gameloop"],dead.get(k,2**32)) for k,r in born.items() if r["m_unitTypeName"]==MONSTER.encode() and
              r["m_controlPlayerId"]==owner]
    held=set()
    instant=[]
    users=defaultdict(set)
    outside=defaultdict(list)
    commands=defaultdict(list)
    by_loop=defaultdict(list)
    prev=off=0
    for ordinal,e in enumerate(p.decode_replay_game_events(raw)):
        eid,tick,user=e["_eventid"],e["_gameloop"],e["_userid"]["m_userId"]
        n,rest=divmod(e["_bits"],8)
        check(n>0 and not rest,"Invalid game frame")
        if eid==27 and e["m_abil"]:
            users[e["m_abil"]["m_abilLink"]].add(user)
        if user==uid:
            if eid==29:
                raise ValueError("Unmodeled control-group event")
            if eid==28:
                check(e["m_controlGroupId"]==10,"Different selection bank")
                d=e["m_delta"]
                held=set(remove_items(sorted(held),d["m_removeMask"]))|set(d["m_addUnitTags"])
                check(encode_game_events([{**stripped(e),"_gameloop":tick-prev}],p)==raw[off:off+n],"Physical selection differs")
            if eid==27:
                row=stripped(e)
                by_loop[tick].append(row)
                active=[l for l in lives if l.born<=tick<l.died]
                check(len(active)<=1,"Overlapping Symbiotes")
                if active:
                    life=active[0]
                    commands[life.key].append(row)
                    if simple(row) and life.born==tick:
                        outside[row["m_abil"]["m_abilLink"]].append((ordinal,tick))
                    elif simple(row):
                        tag=(life.key[0]<<bits)|life.key[1]
                        check(tag in held and type(row["m_sequence"]) is int,"Absent selection or sequence")
                        check(encode_game_events([{**row,"_gameloop":tick-prev}],p)==raw[off:off+n],"Physical instant issue differs")
                        if build==98785:
                            check(native_encode([native_row(row,prev,p)])==raw[off:off+n],"Native physical issue differs")
                        instant.append((ordinal,row,life))
                elif simple(row):
                    outside[row["m_abil"]["m_abilLink"]].append((ordinal,tick))
        prev,off=tick,off+n
    check(off==len(raw),"Incomplete game")
    witnesses=[]
    for (killer,tick),victims in kills.items():
        life=by_key[killer]
        if not (life.born<tick<life.died) or any(start<=tick<end for start,end in monsters):
            continue
        hostile=[]
        for v in victims:
            r=born[v]
            pid=r["m_controlPlayerId"]
            if (pid in (11,12) and pid!=team+11) or (1<=pid<=10 and lobby[pid-1]["m_teamId"]!=team):
                hostile.append(r["m_unitTypeName"].decode())
        if not hostile:
            continue
        found=damage_witness(life,tick,commands[killer],by_loop[life.born-1],born[killer],team)
        if found:
            link,echo=found
            witnesses.append(dict(loop=tick,born=life.born,link=link,hostile_victims=sorted(hostile),earlier_attachment_echo=echo))
    damage,={r["link"] for r in witnesses}
    counts=Counter(row["m_abil"]["m_abilLink"] for _,row,life in instant)
    # Identify Cancel from killings of the selected hat, separately from victims killed by the hat.
    ends=Counter(row["m_abil"]["m_abilLink"] for _,row,life in instant if life.died==row["_gameloop"]+1 and not life.killer_reported)
    cancel,=[k for k,n in counts.items() if n>=2 and ends[k]==n]
    shield,=set(counts)-{damage,cancel}
    links={BURST:damage,SHIELD:shield}
    check(all(users[k]=={uid} for k in links.values()),"Another issuer used an admitted link")
    withheld=[dict(link=k,ordinal=i,loop=t,loops_since_previous_death=min((t-l.died for l in lives if l.died<=t),default=None))
              for k in links.values() for i,t in outside[k]]
    flags,={r["m_cmdFlags"] for _,r,l in instant if r["m_abil"]["m_abilLink"] in links.values()}
    return instant,links,flags,dict(replay_sha256=key,attached_instant_counts=dict(sorted(counts.items())),
               outside_selected_lifetimes=withheld,cancel_link=cancel,independent_killer_witnesses=sorted(witnesses,key=lambda r:r["loop"]),
               same_generation_kill_events=sum(map(len,kills.values())),remaining_ordinary_instant_link=shield)


def write_rows(stage, rows, p):
    stage.mkdir()
    ledger=json.dumps([[i,r["_gameloop"],27] for i,r in rows],separators=(",",":")).encode()
    native=[native_row(r,rows[j-1][1]["_gameloop"] if j else 0,p) for j,(i,r) in enumerate(rows)]
    values=[r for i,r in rows]
    data=encode_game_events(values,p)
    check(native_encode(native)==data and [f.event for f in iter_game_events(data)]==native and
          [stripped(r) for r in p.decode_replay_game_events(data)]==values,"Sparse target encoding differs")
    (stage/"game-inputs.private.bin").write_bytes(data)
    (stage/"ordinals.private.json").write_bytes(ledger)
    return dict(rows=len(rows),game_bytes=len(data),game_sha256=digest(data),ledger_bytes=len(ledger),ledger_sha256=digest(ledger))


def run(source,controls,historical,xml,galaxy,package,output):
    check(not output.exists() and len(controls)==2,"Supply two recordings and a fresh output directory")
    catalog(historical,xml,galaxy,package)
    files={digest(f.read_bytes()):f for f in controls}
    check(files.keys()==CONTROLS.keys(),"Wrong pair of current replays")
    references=[]
    models=[]
    for key,path in sorted(files.items()):
        _,links,flag,rec=sample(path,key,CONTROLS[key],98785)
        models.append((links,flag))
        references.append(rec)
    check(models[0]==models[1],"Independent current assignments differ")
    dest,flags=models[0]
    original,src,oldflag,summary=sample(source,SOURCE,635140,41810)
    target=target_protocol()
    translate={src[n]:dest[n] for n in (BURST,SHIELD)}
    rows=[(i,{**r,"m_abil":{**r["m_abil"],"m_abilLink":translate[r["m_abil"]["m_abilLink"]]},
              "m_cmdFlags":flags,"m_vector":None}) for i,r,l in original if r["m_abil"]["m_abilLink"] in translate]
    check(src=={BURST:171,SHIELD:170} and dest=={BURST:201,SHIELD:200} and len(rows)==166,"Different assignment or coverage")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"instant"
        stage.mkdir()
        outputs={"combined":write_rows(stage/"combined",rows,target)}
        for n in (BURST,SHIELD):
            subset=[(i,r) for i,r in rows if r["m_abil"]["m_abilLink"]==dest[n]]
            outputs[n]=write_rows(stage/n,subset,target)
        stage.rename(output)
    return dict(target_build=98785,map_sha256=BLAST,stock_xml_sha256=XML,stock_galaxy_sha256=GALAXY,
                historical_catalog_sha256=HISTORICAL,source=summary,current_controls=references,
                source_links=src,target_links=dest,source_flags=oldflag,target_flags=flags,outputs=outputs,
                shield_assignment="remaining ordinary hero-specific instant after damage and cancel anchors",
                per_cast_shield_or_damage_verified=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ("source","historical","xml","galaxy","package","output"):cli.add_argument(n,type=Path)
    cli.add_argument("--controls",nargs=2,type=Path,required=True)
    print(json.dumps(run(**vars(cli.parse_args())),indent=2))
