"""Rebuild conditional 98785 talent selections up to each player's first missing tier."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from dataclasses import dataclass, replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from build_extended_spikes_map import HERO, HISTORICAL, TALENTS
from build_gate_order_map import definition
from combined_first_purchases import ALIAS
from encoders import encode_game_events, encode_tracker_events
from first_tier_inputs_98785 import ABATHUR, CATALOGS, COORDINATES, OPENING, stripped
from initial_talent_tracker import GAME, compare, history, load_case, stat
from literal_inputs_98785 import CONTROLS, CURRENT, ROOT_KEY, check, digest, native_row, pinned, read_case
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from opening_inputs_98785 import MORE
from predict_camp_captures import SOURCE
from source_talent_path_41810 import restore_talent_indices

MAP = "d01ac4fa183303b9b91481b7cff0849d26c5051db589476e3d9622346261bdc2"
READER_TREES = {
    MAP: (2208125, "7847dd43aa5a4635751a36d3d4a2c460a72cd3994661d974e98957a57563bffb"),
    "0c1f0de76f321c0b810531558c9b09bfe6d29f12b939e4e6bcb3254662f339ea":
        (2209935, "7847dd43aa5a4635751a36d3d4a2c460a72cd3994661d974e98957a57563bffb"),
    "b099caf05554cc2ba8c28ca6e2fffb0c5bde7201a4eeaf7b9bbb802507bcce36":
        (2210550, "f9150424ed3d5b568b58d6a99c3f16432b9004eb9043bc0b737a4ab517a78589"),
    "d05bf75cc5f3d636b3c25929f749a6e4375fa374c07743d54f567dc9d3cfa942":
        (2211210, "fb5a8bb9292ef298179106df13b37860d630ecdf4ddaff75ea1c9d47700cfd26"),
}
LEVELS = (1, 4, 7, 10, 13, 16, 20)
PARENTS = {
    "803a6d2ea8f66b8eaa2777aa9ccf4678abceaa61934da2e5064c4e31c3c79cab":
        (166468, 18907, "ac9bc72fba1ec46957c78e7364bcd9a35c8992fc0f085cb161a7a1a3bc9ccf1f", 310876),
    "1ee4171cca754fb2b3c56926815036da2485a2b60506195fb76b17f19791ded3":
        (178382, 20609, "27dff517ddf53c1625c1b82f7249a1544cb63aec37c3fe800e2d2703420a832c", 338775),
}


@dataclass(frozen=True)
class Choice:
    talent: str
    tier: int
    column: int
    requires: tuple


def tree(hero):
    rows = []
    for cell in hero.findall("TalentTreeArray"):
        check(set(cell.attrib) == {"Talent", "Tier", "Column"}, "Unknown stock selector")
        check(all(child.tag == "PrerequisiteTalentArray" and set(child.attrib) == {"value"}
                  for child in cell), "Unknown stock prerequisite")
        rows.append(Choice(cell.attrib["Talent"], int(cell.attrib["Tier"]), int(cell.attrib["Column"]),
                           tuple(child.attrib["value"] for child in cell)))
    return rows


def checked_tree(rows):
    check(len({c.talent for c in rows}) == len(rows) and
          len({(c.tier, c.column) for c in rows}) == len(rows) and
          {c.tier for c in rows} == set(range(1, 8)), "Ambiguous tree")
    for tier in range(1, 8):
        columns = sorted(c.column for c in rows if c.tier == tier)
        check(columns == list(range(1, len(columns)+1)), "Tier has a missing column")
    return tuple(rows)


def catalogs(package, manifest, directory, script, reader=None):
    map_hash = digest(package.read_bytes())
    if reader:
        receipt = json.loads(reader.read_bytes())
        check(receipt["map_sha256"]==map_hash and receipt["heroes"]==8 and
              receipt["reader_sha256"]=="4013071b5683ce8090096d84082879d34a30620ada741acc5841cb5bd89fa2ee",
              "Unexpected independent catalog reader")
        size, resolved = receipt["map_bytes"], receipt["resolved_tree_sha256"]
    else:
        size, resolved = READER_TREES[map_hash]
    pinned(package, size, map_hash)
    with closing(MPQArchive(package)) as archive:
        overrides = ET.fromstring(read_member(archive, HERO))
        custom = ET.fromstring(read_member(archive, TALENTS))
    docs = {}
    for path, spec in json.loads(pinned(manifest, 5119, CATALOGS)).items():
        spec = spec[str(CURRENT)]
        docs[path] = ET.fromstring(pinned(directory/path, spec["bytes"], spec["sha256"]))
    tiers = [(int(t.attrib["Tier"]), int(t.attrib["Level"])) for doc in docs.values()
             for t in doc.findall("CHero/TalentTierArray")]
    check(tiers == list(enumerate(LEVELS, 1)) and not overrides.findall("CHero/TalentTierArray"),
          "Different unlock levels")
    stock, patched = {}, {}
    defined = {e.attrib["id"] for root in [*docs.values(), custom] for e in root.findall("CTalent") if "id" in e.attrib}
    for path, doc in docs.items():
        if "/gamedata/heroes/" not in path:
            continue
        hero, = [h for h in doc.findall("CHero") if h.findall("TalentTreeArray")]
        name = hero.attrib["id"]
        rows = tree(hero)
        stock["Hero"+name] = checked_tree(rows)
        seen = set()
        for node in overrides.findall(f"CHero[@id='{name}']/TalentTreeArray"):
            index = int(node.attrib["index"])
            check(index not in seen and 0 <= index <= len(rows) and
                  set(node.attrib) <= {"Tier", "Column", "Talent", "index"}, "Unsupported map array change")
            seen.add(index)
            if index == len(rows):
                rows.append(Choice(node.attrib["Talent"], int(node.attrib["Tier"]), int(node.attrib["Column"]), ()))
            old = rows[index]
            req = old.requires
            if len(node):
                check(len(node)==1 and len(req)<=1 and node[0].tag=="PrerequisiteTalentArray"
                      and node[0].get("index")=="0", "Unsupported nested override")
                fields = node[0].attrib
                if fields == {"index":"0","removed":"1"}:
                    check(len(req)==1, "Missing prerequisite to remove")
                    req = ()
                else:
                    check(set(fields)=={"index","value"}, "Unsupported prerequisite override")
                    req = (fields["value"],)
            rows[index] = replace(old, talent=node.get("Talent", old.talent),
                                  tier=int(node.get("Tier", old.tier)), column=int(node.get("Column", old.column)),
                                  requires=req)
        patched["Hero"+name] = checked_tree(rows)
    check(len(stock) == 8, "Unexpected hero count")
    logical = "".join(f"{h}|{i}|{c.tier}|{c.column}|{c.talent}|{','.join(c.requires)}\n"
                      for h in sorted(patched) for i,c in enumerate(patched[h]))
    check(digest(logical.encode("ascii")) == resolved, "Resolved trees disagree with Heroes.XmlData")
    code = pinned(script, 1179642, GAME).decode("utf-8-sig").replace("\r\n","\n")
    setup = definition(code, "void", "libGame_gf_TalentsSetupTalentChoicesFromHeroDataForPlayer")
    update = definition(code, "void", "libGame_gf_TalentsUpdateChoicePanelForPlayer")
    callback = definition(code, "bool", "libGame_gt_TalentsChoiceSelected_Func")
    choose = definition(code, "void", "libGame_gf_TalentsChooseTalentForPlayer")
    check(all('"TalentTreeArray[" + IntToString((lv_itTalent - 1)) + "].'+f+'"' in setup
              for f in ("Column", "Talent", "Tier")) and
          "lv_talentData[lv_column].lv_talentCatalogLink = (lv_talentID);" in setup and
          "lv_itChoice = 1;" in update and ".lv_selection == 0" in update and
          "lv_playerLevel >=" in update and "GetTalentTierEnabled(lv_itChoice)" in update and
          "lv_currentChoice = lv_itChoice;\n            break;" in update and
          "TalentTreeGetSelectedHeroTalentTreeColumn(EventPlayer()" in callback and
          'StatEventCreate("TalentChosen")' in choose and
          any('"PurchaseName"' in s and "lv_talentData[lp_buttonIndex].lv_talentCatalogLink" in s
              for s in choose.splitlines()), "Unexpected 98785 selection route")
    return stock, patched, defined


def selections(protocol, raw):
    previous = offset = 0
    for ordinal, event in enumerate(protocol.decode_replay_game_events(raw)):
        size, remainder = divmod(event["_bits"], 8)
        check(not remainder and size > 0, "Invalid physical input")
        if event["_eventid"] == 110:
            row = stripped(event)
            frame = raw[offset:offset+size]
            check(encode_game_events([{**row, "_gameloop":row["_gameloop"]-previous}], protocol) == frame,
                  "Input frame differs")
            yield ordinal, row, previous, frame
        offset += size
        previous = event["_gameloop"]
    check(offset == len(raw), "Incomplete input stream")


def roster_trees(folders, build=CURRENT):
    from verify_fourth_column_98785 import read_path, verify_catalogs
    verify_catalogs(folders, build)
    trees = {}
    default_units = set()
    for folder in folders:
        for item in json.loads((folder/"members.json").read_bytes())["members"]:
            raw = read_path(folder/"members.private"/item["casc_path"])
            check(digest(raw)==item["sha256"], "Control catalog changed")
            for h in ET.fromstring(raw).findall("CHero"):
                unit = h.find("Unit")
                if h.get("default") and unit is not None:
                    default_units.add(unit.attrib["value"])
                if not h.findall("TalentTreeArray") or h.findall("TalentTierArray"):
                    continue
                name = unit.attrib["value"] if unit is not None else "Hero"+h.attrib["id"]
                check(name not in trees, "Duplicate control unit identity")
                trees[name] = checked_tree(tree(h))
    check(default_units=={"Hero##id##"} and len(trees)==89, "Unexpected stock unit binding")
    return trees


def control_case(args, build=CURRENT):
    path, fingerprint, size, trees = args
    protocol = target_protocol()
    raw, _, _, _ = read_case(path, fingerprint, size, build, protocol)
    with closing(MPQArchive(path)) as arc:
        if build == 98858:
            header = protocol.decode_replay_header(arc.header["user_data_header"]["content"])
            check(header["m_ngdpRootKey"]["m_data"].hex() == "38e51a5494abb1b49d61d36343cf9ec3", "Wrong target root")
        tracker = arc.read_file("replay.tracker.events")
    events = list(protocol.decode_replay_tracker_events(tracker))
    setup, heroes, levels = history(events)
    seen = defaultdict(list)
    awards, evidence = [], []
    for ordinal, row, previous, wire in selections(protocol, raw):
        tick, uid, index = row["_gameloop"], row["_userid"]["m_userId"], row["m_index"]
        if uid not in setup:
            continue
        player = setup[uid][1]
        if player not in heroes or heroes[player][1] not in trees:
            continue
        hero = heroes[player][1]
        choice = trees[hero][index]
        check(native_encode([native_row(row, previous, protocol)]) == wire, "Independent selector bytes differ")
        prior = seen[player]
        check(choice.tier == len(prior)+1 and set(choice.requires) <= set(prior), "Stock earlier path differs")
        level = max((value for loop, value in levels[player] if loop <= tick), default=0)
        check(level >= LEVELS[choice.tier-1], "Current reference level is insufficient")
        prior.append(choice.talent)
        awards.append(stat(tick+1, player, choice.talent))
        evidence.append((hero, index, choice.tier, choice.column, choice.talent))
    compare(awards, events, tracker, protocol)
    return dict(sha256=fingerprint, physical_pairs=len(awards)), evidence


def project(source, historical, trees, defined, references, aliases=ALIAS):
    pinned(source, 635140, SOURCE)
    protocol, raw, tracker, events = load_case(source, SOURCE, 41810)
    catalog = json.loads(pinned(historical, 417280, HISTORICAL))
    masked = [{k:v for k,v in r.items() if k != "m_index"} if r["_eventid"] == 110 else r
              for r in protocol.decode_replay_game_events(raw)]
    restored, path = restore_talent_indices(masked, events, catalog)
    check(encode_game_events(restored, protocol) == raw and len(path) == 70, "Source recovery differs")
    setup, _, _ = history(events)
    covered = {(tier, column) for _, _, tier, column, _ in references}
    admitted, awards, original, details = {}, [], [], []
    prior = defaultdict(list)
    stopped = {}
    for choice in path:
        ordinal = choice["game_event_ordinal"]
        row = stripped(restored[ordinal])
        tick, hero, old = row["_gameloop"], choice["hero"], choice["purchase"]
        player = setup[row["_userid"]["m_userId"]][1]
        original.append(stat(tick+1, player, old))
        wanted = aliases.get(old, old)
        tier = LEVELS.index(choice["catalog_level"])+1
        matches = [(i,c) for i,c in enumerate(trees[hero]) if c.talent == wanted]
        check(len(matches) <= 1, "Ambiguous named choice")
        index, cell = matches[0] if matches else (None, None)
        reason = None
        if not cell:
            reason = "missing_talent"
        elif cell.tier != tier:
            reason = "moved_tier"
        elif wanted not in defined:
            reason = "missing_definition"
        elif player in stopped:
            reason = "earlier_tier_unresolved"
        elif not set(cell.requires) <= set(prior[player]):
            reason = "missing_target_prerequisite"
        elif (tier, cell.column) not in covered and not (tier == 1 and ordinal in dict(COORDINATES)):
            reason = "no_physical_tier_column_reference"
        else:
            check(len(prior[player])+1 == tier and choice["recorded_prior_level"] >= LEVELS[tier-1],
                  "Earlier tier or source level differs")
            prior[player].append(wanted)
            admitted[ordinal] = {**row, "m_index":index}
            awards.append(stat(tick+1, player, wanted))
        if reason:
            stopped.setdefault(player, ordinal)
        details.append(dict(source_ordinal=ordinal, hero=hero, source_talent=old, target_talent=wanted,
                            source_index=row["m_index"], target_index=index, source_tier=tier,
                            target_tier=cell.tier if cell else None, target_column=cell.column if cell else None,
                            source_prior_level=choice["recorded_prior_level"], target_prerequisites=list(cell.requires) if cell else None,
                            native_exact_pick=bool(cell and (hero,index,cell.tier,cell.column,wanted) in references),
                            first_gap=stopped.get(player), result=reason or "projected"))
    compare(original, events, tracker, protocol)
    return admitted, awards, details


def join(parent, admitted, awards, output):
    check(not output.exists(), "Use a fresh output directory")
    p = target_protocol()
    raw = (parent/"game-inputs.private.bin").read_bytes()
    parent_hash = digest(raw)
    size, count, ledger_hash, ledger_size = PARENTS[parent_hash]
    check(len(raw) == size, "Parent length differs")
    ledger = json.loads(pinned(parent/"ordinals.private.json", ledger_size, ledger_hash))
    rows = {}
    for (i,t,k), row in zip(ledger, p.decode_replay_game_events(raw), strict=True):
        check(i not in rows and (t,k)==(row["_gameloop"],row["_eventid"]), "Invalid parent ledger")
        rows[i] = stripped(row)
    previous = set(rows)
    overlap = previous & admitted.keys()
    check(len(rows)==count and list(rows)==sorted(rows) and len(overlap)==10 and
          overlap == {i for i in rows if rows[i]["_eventid"]==110} and
          all(rows[i]==admitted[i] for i in overlap),
          f"Previously recovered selections differ: overlap={sorted(overlap)}, mismatches="
          f"{[i for i in overlap if rows[i] != admitted[i]]}")
    rows.update(admitted)
    order = sorted(rows)
    ordered = [rows[i] for i in order]
    data = encode_game_events(ordered, p)
    decoded = [stripped(r) for r in p.decode_replay_game_events(data)]
    check(decoded == ordered and encode_game_events([r for i,r in zip(order,decoded) if i in previous],p)==raw,
          "Parent or target grammar roundtrip differs")
    native = [native_row(r, ordered[j-1]["_gameloop"] if j else 0, p) for j,r in enumerate(ordered)]
    check(native_encode(native) == data and [f.event for f in iter_game_events(data)] == native and
          order[:33] == list(range(33)) and order[33]>33 and digest(data[:701])==OPENING, "Independent bytes differ")
    index = json.dumps([[i,rows[i]["_gameloop"],rows[i]["_eventid"]] for i in order],separators=(",",":")).encode()
    stats = encode_tracker_events(awards, p)
    check([stripped(r) for r in p.decode_replay_tracker_events(stats)]==awards, "Award wire differs")
    with TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp)/"inputs"
        stage.mkdir()
        for name, blob in (("game-inputs.private.bin",data),("ordinals.private.json",index),
                           ("talent-awards.sparse.private.bin",stats)):
            (stage/name).write_bytes(blob)
        stage.rename(output)
    return dict(parent_sha256=parent_hash,new_inputs=len(admitted)-len(overlap),projected_inputs=len(order),
                omitted_inputs=104257-len(order),game_bytes=len(data),game_sha256=digest(data),
                ledger_bytes=len(index),ledger_sha256=digest(index),awards=len(awards),award_sha256=digest(stats))


def verify_swarm_catalogs(catalog_files, stock):
    from build_greymane_talent_map import ABILITIES, EFFECTS
    from build_locust_swarm_98785 import Q, overrides

    # Include every stock Swarm ability/effect and named dependency, plus damage's shared base.
    # Comparing whole local subtrees catches unreviewed rates, targets, timing and extra validators.
    protected = {"StormDamage"}
    for node in stock:
        if node.get("id","").startswith(Q) and node.tag.startswith(("CAbil","CEffect")):
            protected.update(value for child in node.iter() for value in child.attrib.values() if value.isidentifier())

    def swarm_nodes(files):
        found = []
        for path, data in files:
            for node in ET.fromstring(data):
                if not node.tag.startswith(("CAbil","CEffect")):
                    continue
                name = node.get("id", "")
                if not name or node.get("default") or name.startswith(Q) or name in protected:
                    xml = ET.canonicalize(ET.tostring(node, encoding="unicode"), strip_text=True)
                    found.append((path, xml))
        return sorted(found)

    expected = overrides({ABILITIES:b"<Catalog></Catalog>", EFFECTS:b"<Catalog></Catalog>"})
    check(swarm_nodes(catalog_files) == swarm_nodes(expected.items()), "Different Locust Swarm effects or ability")


def generate(source,historical,package,manifest,catalog_dir,script,controls,extra,parent,output,jobs,
             reader=None,roster_catalogs=None,vikings=None,swarm=False,require_tier_order=False):
    stock, patched, defined = catalogs(package,manifest,catalog_dir,script,reader)
    unordered = [name for name,rows in patched.items() if list(rows)!=sorted(rows,key=lambda c:(c.tier,c.column))]
    check(not require_tier_order or not unordered, "Map has nonstandard flat talent order")
    aliases = dict(ALIAS)
    if swarm:
        from build_locust_swarm_98785 import ANUB, OLD, Q, plan
        stock_xml = catalog_dir/"mods/heroesdata.stormmod/base.stormdata/gamedata/heroes/anubarakdata/anubarakdata.xml"
        plan(historical, stock_xml)
        with closing(MPQArchive(package)) as arc:
            names = read_member(arc, "(listfile)").decode("utf-8-sig").splitlines()
            catalogs_in_map = ((name,read_member(arc,name)) for name in names
                               if name.lower().startswith("base.stormdata\\gamedata\\") and name.lower().endswith(".xml"))
            verify_swarm_catalogs(catalogs_in_map, ET.fromstring(pinned(stock_xml,232462,ANUB)))
        aliases[OLD] = Q
    check(bool(roster_catalogs)==bool(vikings), "Supply both the roster catalog and the ninth recording")
    if roster_catalogs:
        from verify_fourth_column_98785 import FIXTURE, LENGTH
        all_stock = roster_trees(roster_catalogs)
        check(all(all_stock[h]==tree for h,tree in stock.items()), "Disagreement on original eight hero trees")
        stock = all_stock
    cases = [(controls/(h+".StormReplay"),h,n,stock) for h,n in sorted(CONTROLS.items())]
    cases += [(extra/(h+".private.StormReplay"),h,n,stock) for h,n in sorted({**MORE,ABATHUR:971815}.items())]
    if vikings:
        cases.append((vikings,FIXTURE,LENGTH,stock))
    if jobs == 1:
        results = [control_case(case) for case in cases]
    else:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            results = list(pool.map(control_case, cases))
    references = {v for _, evidence in results for v in evidence}
    admitted, awards, details = project(source,historical,patched,defined,references,aliases)
    return dict(target_build=CURRENT,target_root_key=ROOT_KEY,source_sha256=SOURCE,map_sha256=digest(package.read_bytes()),
                controls=[r for r,_ in results],physical_pairs=sum(len(e) for _,e in results),
                witnessed_tier_columns=sorted({(t,c) for _,_,t,c,_ in references}),nonstandard_flat_order=unordered,
                counts=dict(Counter(r["result"] for r in details)),purchases=details,
                game=join(parent,admitted,awards,output),verified_target_sync_records=0,
                conditional_on=["selected map, unchanged player ownership, recorded team levels and enabled tiers",
                                "same award timing; game effect parity requires separate recovery"]+
                               (["native index must follow the unsorted effective array"] if unordered else []),
                target_simulation_verified=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("source","historical","package","manifest","catalog_dir","script","controls","extra","parent","output"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("--jobs",type=int,choices=(1,2,3,4),default=1)
    cli.add_argument("--reader",type=Path)
    cli.add_argument("--roster-catalogs",type=Path,nargs="+")
    cli.add_argument("--vikings",type=Path)
    cli.add_argument("--swarm",action="store_true",help="Verify the restored Locust Swarm identity and enable its alias.")
    cli.add_argument("--require-tier-order",action="store_true",help="Require stock tier and column order on all heroes.")
    print(json.dumps(generate(**vars(cli.parse_args())), indent=2))
