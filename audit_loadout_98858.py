"""Rebuild loadout choices against source slots, catalog data, archives and setup sentinels."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from struct import Struct
from xml.etree import ElementTree
from zipfile import ZipFile

from audit_battlelobby_mod_metadata import audit_member
from battlelobby_attribute_layer import decode_layer
from battlelobby_tail import decode_tail
from dialog_fields_98858 import COHORT
from encoders import encode_initdata
from first_sync_state_98858 import PARTS
from literal_inputs_98785 import SOURCE, check
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from project_resource_setup_98785 import render
from protocol_loader import load_protocol
from public_qm_fixtures import CASES


FIELDS = {4032: ("CBanner","m_banner"), 4033: ("CSpray","m_spray"),
          4034: ("CVoiceLine","m_voiceLine"), 4035: ("CAnnouncerPack","m_announcerPack")}
FIXED = {4032:"BannerDefault", 4033:"SprayStaticFluidDefault", 4035:"NoAnnouncerPack"}
HEADER, ROW = Struct("<BII"), Struct("<IIBI")
EXTRA = {"61eb4dbe95e4593a77f722e479c6bc015f6d0ec625b2329c088e1f559e4e996a",
         "dfd8454ed84aca3bd176097e0b84a003babf4676d59428762aee87cb2c920d1f"}
XML = "e6f5cb365585124eb9c01fbf8bfce68fdd9c4dd89a8c7fd4818c2df937bf593d"
PRIOR_WIRE = "85b44c196603415e3243ad9bdb9355eb2ec9762de82e1300080564ae88be260c"


def digest(b):
    return sha256(b).hexdigest()


def physical(raw):
    header = HEADER.unpack_from(raw)
    rows = list(ROW.iter_unpack(raw[HEADER.size:]))
    check(header[2] == len(rows) == len({row[:3] for row in rows}), "Attribute count or repeated key")
    return rows


def source(path):
    check(digest(path.read_bytes())==SOURCE and path.stat().st_size==635140, "Original")
    with closing(MPQArchive(path)) as arc:
        p = load_protocol(41810)
        lobby = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]
        battle = read_member(arc,"replay.server.battlelobby")
        tail = decode_tail(battle,audit_member(battle,"legacy-10","historical-fixed")["terminal_handles_end_bit"],
                           "historical-tail")
        tokens = {t.path:t.value for t in tail.tokens}
    players = [slot for slot in lobby["m_lobbyState"]["m_slots"] if slot["m_control"]==2]
    check(len(players)==10 and players[0]["m_hero"]==b"FaerieDragon" and players[0]["m_skin"]==b"Random",
          "Unexpected source roster or first skin")
    check(all(not u["m_hero"] and not u["m_skin"] for u in lobby["m_userInitialData"]), "Initial hero strings")
    names = {tokens[f"/collections/{i}/value"]:tokens[f"/availability/{i}"] for i in range(tokens["/collections/count"])}
    for label in (b"BrightwingSkinFlyingMonkey",b"BrightwingSkinMaster",b"BrightwingSkinMonarch"):
        check(names[label]==bytes(32),"Historical availability rows changed")
    return players


def catalog_picks(xml, slots):
    check(digest(xml.read_bytes())==XML,"Different current XML archive")
    fields = defaultdict(lambda:defaultdict(set))
    kinds = {"CHero","CSkin","CVoiceLine","CBanner","CAnnouncerPack","CSpray"}
    with ZipFile(xml) as archive:
        check(len(archive.namelist()) == len(set(archive.namelist())) == 5518, "XML members")
        for path in archive.namelist():
            raw = archive.read(path)
            if not any(marker in raw for marker in (b"<CSkin", b"<CHero ", b"<CVoiceLine", b"<CAnnouncerPack",
                                                      b"<CBanner", b"<CSpray")):
                continue
            for entry in ElementTree.fromstring(raw):
                if entry.tag not in kinds or not entry.get("id"):
                    continue
                dest = fields[entry.tag,entry.get("id")]
                if entry.get("parent"):
                    dest["parent"].add(entry.get("parent"))
                for k in ("VoiceLineArray", "AttributeId", "HyperlinkId"):
                    seq = tuple(c.get("value") for c in entry.findall(k))
                    if seq:
                        dest[k].add(seq)
    def effective(kind,name,field):
        seen = set()
        while name:
            check(name not in seen and (kind,name) in fields,"Unknown or cyclic catalog owner")
            seen.add(name)
            item = fields[kind,name]
            if item[field]:
                values, = item[field]
                return values
            if not item["parent"]:
                break
            name, = item["parent"]
        return ()
    result = {}
    check(effective("CBanner","BannerDefault","HyperlinkId")==("NexusBanner",) and
          effective("CSpray","SprayStaticFluidDefault","HyperlinkId")==("NexusCrest",),"Default items")
    for scope,slot in enumerate(slots,1):
        hero,skin = slot["m_hero"].decode(),slot["m_skin"].decode()
        chosen = FIXED.copy()
        if scope!=1:
            lines = effective("CSkin",skin,"VoiceLineArray") if skin else ()
            if len(lines)<2:
                lines = effective("CHero",hero,"VoiceLineArray")
            check(len(lines)>1,"Missing hero voice lines")
            chosen[4034]=lines[0]
        for i,name in chosen.items():
            code, = effective(FIELDS[i][0],name,"AttributeId")
            result[scope,i] = name,code
    alternatives = {}
    for skin in ("BrightwingCommon","BrightwingLuxMonkey"):
        lines = effective("CSkin",skin,"VoiceLineArray")
        if len(lines)<2:
            lines = effective("CHero","FaerieDragon","VoiceLineArray")
        code, = effective("CVoiceLine",lines[0],"AttributeId")
        alternatives[skin]=code
    check(alternatives=={"BrightwingCommon":"BW01","BrightwingLuxMonkey":"BWM1"},"Voice alternatives")
    return result,alternatives


def inspect(path, build, wanted):
    p = target_protocol() if build==98858 else load_protocol(build)
    with closing(MPQArchive(path)) as arc:
        hdr = p.decode_replay_header(arc.header["user_data_header"]["content"])
        version = hdr["m_version"]
        check((version["m_baseBuild"],version["m_build"],hdr["m_dataBuildNum"])==(build,)*3,"Replay build")
        if build==98858:
            check(hdr["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Current root")
        lobby = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]
        rows = physical(read_member(arc,"replay.attributes.events"))
        battle = decode_layer(read_member(arc,"replay.server.battlelobby"),"observed-11")
    attrs = {a.identifier:a for a in battle.attributes if a.namespace==999}
    read = {a.identifier:a.choice.values for a in battle.selections if a.namespace==999}
    tables = {}
    seen = defaultdict(set)
    for i,link,code in wanted:
        word = int.from_bytes(code.encode(),"big")
        tables[i,link] = tuple(j for j,v in enumerate(attrs[i].values) if v==word)
    slots, users = lobby["m_lobbyState"]["m_slots"], lobby["m_userInitialData"]
    comparisons = 0
    for n,i,s,w in rows:
        if n!=999 or i not in FIELDS or s==16:
            continue
        index,_ = read[i][s-1]
        check(attrs[i].values[index]==w,"Physical attribute and chosen BattleLobby index")
        slot = slots[s-1]
        if slot["m_userId"] is None:
            continue
        user = users[slot["m_userId"]]
        check(user["m_banner"]==user["m_spray"]==b"" and
              set(user).isdisjoint({"m_voiceLine","m_announcerPack"}),"Initial-user record differs")
        link = slot[FIELDS[i][1]].decode()
        for field,name,code in wanted:
            if field==i and name==link:
                check(w.to_bytes(4,"big").decode()==code,"Slot equipment and physical FourCC")
                seen[i,link].add(index)
        comparisons += 1
    return [r[:3] for r in rows],tables,seen,comparisons


def audit(original, xml, prior_setup, prior_attr, output, recordings):
    slots = source(original)
    picks,alternatives = catalog_picks(xml,slots)
    wanted = {(i,name,code) for (_,i),(name,code) in picks.items()}
    paths = {digest(p.read_bytes()):p for p in recordings}
    qm = {CASES[0][1]:75589,CASES[1][1]:95301}
    main = sorted(paths.keys()-qm.keys()-EXTRA)
    check(len(paths)==len(recordings)==21 and EXTRA|qm.keys()<=paths.keys() and
          digest(("\n".join(main)+"\n").encode())==COHORT,"Unexpected fixture set")
    positions = defaultdict(set)
    chosen = defaultdict(set)
    compared = Counter()
    prior_layout = None
    for h,path in sorted(paths.items()):
        group = "earlier_qm" if h in qm else "additional_98858" if h in EXTRA else "original_17"
        layout,tables,seen,count = inspect(path,qm.get(h,98858),wanted)
        compared[group]+=count
        if h in qm:
            continue
        if prior_layout is None:
            prior_layout=layout
        check(prior_layout==layout,"Current layout mismatch")
        for k,pos in tables.items():
            positions[k].add(pos)
        for k,pos in seen.items():
            chosen[k].update(pos)
    ledger = []
    duplicates = {}
    for (s,i),(link,code) in sorted(picks.items()):
        table, = positions[i,link]
        check(table and chosen[i,link].issubset(table),"No current choice")
        if len(table)==1:
            index=table[0]
        else:
            witnesses = sorted(chosen[i,link])
            index = witnesses[0] if len(witnesses)==1 else None
            duplicates[link]=dict(fourcc=code,indices=list(table),observed=witnesses)
        ledger.append([s,i,link,code,index])
    check(ledger==json.loads((output/"loadout-choices.private.json").read_bytes()),"Different selected entries")
    old_wire=prior_attr.read_bytes()
    check(digest(old_wire)==PRIOR_WIRE and len(physical(old_wire))==402,"Different old attributes")
    merged={r[:3]:r[3] for r in physical(old_wire)}
    for s,i,link,code,index in ledger:
        key=(999,i,s)
        check(key not in merged,"Overwritten old attribute")
        merged[key]=int.from_bytes(code.encode(),"big")
    check(len(prior_layout)==582 and len(merged)==441,"Sparse coverage")
    sparse=HEADER.pack(0,999,441)+b"".join(ROW.pack(*k,merged[k]) for k in prior_layout if k in merged)
    check(sparse==(output/"qualified-attributes.private.bin").read_bytes(),"Independent 441-entry wire")
    check(digest(prior_setup.read_bytes())==PARTS,"Different setup parent")
    old=json.loads(prior_setup.read_bytes())
    new=json.loads((output/"setup-parts.private.json").read_bytes())
    p=target_protocol()
    sentinels=[0,0xffffffff,0x68b08d35]+[1<<i for i in range(32)]
    for word in sentinels:
        left = p.decode_replay_initdata(render(old,word))
        right = p.decode_replay_initdata(render(new,word))
        sync = left["m_syncLobbyState"]
        check(sync["m_gameDescription"]["m_modFileSyncChecksum"]==word,"Checksum sentinel readback")
        for s,i,link,code,index in ledger:
            slot=sync["m_lobbyState"]["m_slots"][s-1]
            name=FIELDS[i][1]
            check(slot[name]==b"" and slot["m_hero"]==slots[s-1]["m_hero"] and
                  slot["m_skin"]==slots[s-1]["m_skin"] and slot["m_userId"]==slots[s-1]["m_userId"],
                  "Unexpected preexisting slot field")
            slot[name]=link.encode()
        check(left==right and encode_initdata(left,p)==render(new,word),"Unrelated setup change")
    return dict(control_replays=len(recordings),scope_field_checks=dict(compared),layout=len(prior_layout),
                sparse_attributes=len(merged),old_attributes=402,loadout_assignments=len(ledger),sentinels=len(sentinels),
                wire_sha256=digest(sparse),setup_parent_sha256=PARTS,setup_parts_sha256=digest((output/"setup-parts.private.json").read_bytes()),
                duplicate_voice_choices=duplicates,source_random_distinct_voice_codes=alternatives,
                historical_availability_rows_all_zero=3,current_semantics_of_source_availability_unverified=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("original","xml","prior_setup","prior_attr","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("recordings",type=Path,nargs="+")
    print(json.dumps(audit(**vars(cli.parse_args())),indent=2,sort_keys=True))
