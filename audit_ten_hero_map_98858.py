"""Independent XML and MPQ checks for the two-hero TEN variant. No client or executable map code."""
from argparse import ArgumentParser
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from literal_inputs_98785 import check, digest, pinned
from talent_path_98785 import catalogs
from verify_attackable_wells_98785 import archive

PARENT = (2242323, "5ef348208cd767b73954e5881e722ecd7e60f6f36a5b6477fce4ed9eeca9584e")
PACKAGE = (2246996, "bff17b362c715c4fc406f125661083190e8d51b3335df27aaf8d30ea9aa1804e")
TREES = "0aa6c6e0e3d731544e6ce4429cf506d6960ecd3800f4a789445e530440475349"
DLL = "4013071b5683ce8090096d84082879d34a30620ada741acc5841cb5bd89fa2ee"
ROOT = "38e51a5494abb1b49d61d36343cf9ec3"
CHARGE = "AnubarakBurrowCharge"
UNDER = "AnubarakMasteryUnderkingBurrowCharge"
EPIC = "AnubarakMasteryEpicenterBurrowCharge"
SPEAR = "BarbarianAncientSpear"
MYSTIC = "BarbarianMysticalSpear"
COST = "KaelthasVerdantSpheresDeactivateLivingBombModifyPlayer"
DIRECTORY = "Base.StormData\\GameData\\"
ADDED = {
    "Abil": [("CAbilEffectTarget", CHARGE)],
    "Behavior": [("CBehaviorBuff", name) for name in ("BarbarianNervesOfSteel", "BarbarianIgnorePain")],
    "Talent": [("CTalent", name) for name in (UNDER, EPIC, MYSTIC)],
    "Effect": [("CEffectSet", SPEAR+"InitialPersistentFinalSet"),
               ("CEffectModifyUnit", SPEAR+"MysticalSpearTalentModifyCooldown"),
               ("CEffectDamage", CHARGE+"Damage"), ("CEffectApplyBehavior", CHARGE+"ApplySlowBehavior"),
               ("CEffectDamage", "AnubarakLocustSwarmMasteryDamage"),
               ("CEffectCreateHealer", "AnubarakLocustSwarmMasteryCreateHealer")],
}
DELTA = {("HeroBarbarian", 9): ("BarbarianBattleRage", "GenericTalentFollowThrough", 3, 3),
         ("HeroAnubarak", 11): ("AnubarakMasteryUrticatingSpines", "GenericTalentBurningRage", 5, 1)}


def changed_content(before, after):
    """Check all reversible changes against the previous bytes, including pre-existing overrides."""
    names = {DIRECTORY+kind+"Data.xml" for kind in [*ADDED, "Hero"]}
    check(before.keys() == after.keys() and len(before) == 73 and
          {n for n in before if before[n] != after[n]} == names, "Unexpected map changes")
    for kind in ADDED:
        name = DIRECTORY+kind+"Data.xml"
        a, b = before[name], after[name]
        marker = b"</Catalog>\r\n"
        check(a.endswith(marker) and b.startswith(a[:-len(marker)]) and b.endswith(marker), "Lost prior entry")
        suffix = b[len(a)-len(marker):-len(marker)]
        check(b"<!" not in suffix and b"<?" not in suffix and b"&" not in suffix, "Other XML")
        additions = ET.fromstring(b"<delta>"+suffix+b"</delta>")
        prior = {n.get("id") for n in ET.fromstring(a)}
        check([(n.tag, n.get("id")) for n in additions] == ADDED[kind] and
              all(n.get("id") not in prior for n in additions), "Other override")
    name = DIRECTORY+"HeroData.xml"
    child = ET.fromstring(after[name])
    sonya, = child.findall("CHero[@id='Barbarian']/TalentTreeArray[@index='9']")
    anub, = child.findall("CHero[@id='Anubarak']")
    rage, = anub.findall("TalentTreeArray[@index='11']")
    check(sonya.attrib == dict(index="9", Talent="GenericTalentFollowThrough", Tier="3", Column="3") and
          rage.attrib == dict(index="11", Talent="GenericTalentBurningRage", Tier="5", Column="1") and
          not len(rage) and not len(sonya), "Unexpected position or prerequisite")
    sonya.set("Talent", "BarbarianBattleRage")
    anub.remove(rage)
    check(ET.tostring(child) == ET.tostring(ET.fromstring(before[name])), "Other tree changes")
    return {k: {"before": digest(before[k]), "after": digest(after[k])} for k in sorted(names)}


def field(entry, path, expected):
    nodes = entry.findall(path)
    # Heroes.XmlData can expose a Value shortcut as well as an explicit Value element.
    count = (1, 2) if path == "Value" else (1,)
    check(len(nodes) in count and all(n.get("value") == expected for n in nodes), "Different "+path)


def modifications(talent, subject, expected):
    field(talent, "Abil", subject)
    group, = talent.findall("AbilityModificationArray")
    rows = group.findall("Modifications")
    check(group.get("index") == "0" and [v.get("index") for v in rows] == list(map(str, range(len(expected)))),
          "Wrong modification indices")
    if subject == SPEAR or len(rows) == 5:
        field(group, "ModifyAbil", subject)
    for row, (catalog, key, path, val) in zip(rows, expected, strict=True):
        if not catalog:
            check(not row.findall("Catalog"), "Unexpected catalog")
        else:
            field(row, "Catalog", catalog)
        field(row, "Type", "MultiplyLevelModification" if path.endswith(".Radius") else "FlatModification")
        field(row, "Entry", key)
        field(row, "Field", path)
        field(row, "Value", val)


def verify_fields(resolved):
    expected = {k+"/"+v: t for k, entries in ADDED.items() for t, v in entries}
    expected.update({"Talent/GenericTalentFollowThrough": "CTalent", "Talent/GenericTalentBurningRage": "CTalent",
                     "Effect/"+COST: "CEffectModifyPlayer"})
    check(resolved.keys() == expected.keys(), "Different readback scope")
    xml = {}
    for key, text in resolved.items():
        node = ET.fromstring(text)
        check(node.tag == expected[key] and node.get("id") == key.split("/")[1], "Different resolved id")
        xml[key] = node
    field(xml["Abil/"+CHARGE], "Cost/Vital[@index='Energy']", "65")
    field(xml["Abil/"+CHARGE], "Cost/Cooldown/TimeUse", "16")
    modifications(xml["Talent/"+UNDER], CHARGE, [
        ("Effect", CHARGE+"Persistent", "PeriodicOffsetArray[0]", "-2.000000"),
        ("Effect", CHARGE+"OffsetPersistent", "ExpireDelay", "0.200000"),
        ("Behavior", CHARGE+"Caster", "Duration", "0.187500"),
        ("Actor", CHARGE+"Guide", "Height", "2.000000"),
        (None, CHARGE, "Cost[0].Cooldown.TimeUse", "-2.000000")])
    modifications(xml["Talent/"+EPIC], CHARGE, [
        ("Effect", CHARGE+"ImpactSearch", "AreaArray[0].Radius", "1.850000"),
        ("Effect", CHARGE+"EpicenterModifyCooldown", "Chance", "0.000000"),
        ("Actor", CHARGE+"CursorSplat", "Scale", "0.850000")])
    modifications(xml["Talent/"+MYSTIC], SPEAR, [(None, SPEAR, "Cost[0].Cooldown.TimeUse", "-4.000000")])
    for link in ("RankArray/BehaviorArray", "RankArray/Value"):
        field(xml["Talent/GenericTalentBurningRage"], link, "TalentBucketBurningRage")
        field(xml["Talent/GenericTalentFollowThrough"], link, "TalentBucketFollowThroughCarryBehavior")
    finish = xml["Effect/"+SPEAR+"InitialPersistentFinalSet"]
    check([(e.get("index"), e.get("value")) for e in finish.findall("EffectArray")] ==
          [("0", "BarbarianFuryTraitApplyMoveSpeedBuff"), ("1", "TalentBucketFollowThroughApplyBehavior")],
          "Spear final set")
    miss = xml["Effect/"+SPEAR+"MysticalSpearTalentModifyCooldown"]
    for k, v in (("Abil", SPEAR+",Execute"), ("CooldownOperation", "Add"), ("CooldownTimeUse", "0")):
        field(miss, "Cost/"+k, v)
    hit = xml["Effect/"+CHARGE+"Damage"]
    field(hit, "Amount", "107")
    gate, = hit.findall("MultiplicativeModifierArray")
    check(gate.get("index") == "Underking", "Duplicate or new modifier")
    field(gate, "Validator", "AnubarakHas"+EPIC)
    field(gate, "Modifier", "0.85")
    field(xml["Effect/"+CHARGE+"ApplySlowBehavior"], "Chance", "0")
    field(xml["Effect/AnubarakLocustSwarmMasteryDamage"], "Amount", "153")
    heal = xml["Effect/AnubarakLocustSwarmMasteryCreateHealer"]
    field(heal, "ImpactUnit", "Caster")
    field(heal, "RechargeVitalRate", "37")
    field(xml["Behavior/BarbarianNervesOfSteel"], "Duration", "5")
    field(xml["Behavior/BarbarianNervesOfSteel"],
          "DamageResponse/ModifyLimitVitalMaxFractionArray[@index='Life']", "0.30")
    field(xml["Behavior/BarbarianIgnorePain"], "Duration", "4")
    field(xml["Behavior/BarbarianNervesOfSteel"], "DamageResponse/Value", "0.30")
    field(xml["Behavior/BarbarianIgnorePain"], "ArmorModification/AllArmorBonus", "75")
    field(xml["Behavior/BarbarianIgnorePain"], "ArmorModification/Value", "75")
    effect = xml["Effect/"+COST]
    field(effect, "WhichPlayer", "Caster")
    for pos, (entry, attr, value) in enumerate(zip(effect.findall("EffectArray"),
            ("Vital[Energy]", "Cooldown.TimeUse"), ("0", "0.000"), strict=True)):
        check(entry.get("index") == str(pos), "Order of cost writes")
        field(entry, "Operation", "Set")
        field(entry, "Reference", "Abil,KaelthasLivingBomb,Cost[0]."+attr)
        field(entry, "Value", value)
    return len(xml)


def mutations(fields):
    failures = 0
    for where, old, wrong in [
        ("Abil/"+CHARGE, 'TimeUse value="16"', 'TimeUse value="14"'),
        ("Talent/"+UNDER, 'index="4"', 'index="3"'),
        ("Talent/"+UNDER, 'value="0.200000"', 'value="0.250000"'),
        ("Talent/"+EPIC, 'value="1.850000"', 'value="1.600000"'),
        ("Talent/"+EPIC, 'value="0.000000"', 'value="1.000000"'),
        ("Talent/"+MYSTIC, "Cost[0]", "Cost[1]"),
        ("Talent/"+MYSTIC, "-4.000000", "-5.000000"),
        ("Talent/GenericTalentFollowThrough", "CarryBehavior", "Behavior"),
        ("Talent/GenericTalentBurningRage", "Bucket", "Broken"),
        ("Talent/GenericTalentBurningRage", 'BehaviorArray index="0" value="TalentBucket', 'BehaviorArray index="0" value="Broken'),
        ("Talent/GenericTalentFollowThrough", 'BehaviorArray index="0" value="TalentBucket', 'BehaviorArray index="0" value="Broken'),
        ("Effect/"+SPEAR+"InitialPersistentFinalSet", 'index="1"', 'index="0"'),
        ("Effect/"+SPEAR+"MysticalSpearTalentModifyCooldown", 'CooldownTimeUse value="0"', 'CooldownTimeUse value="-5"'),
        ("Effect/"+CHARGE+"Damage", EPIC, UNDER),
        ("Effect/"+CHARGE+"Damage", "0.85", "1"),
        ("Effect/"+CHARGE+"ApplySlowBehavior", 'Chance value="0"', 'Chance value="1"'),
        ("Effect/AnubarakLocustSwarmMasteryDamage", "153", "165"),
        ("Effect/AnubarakLocustSwarmMasteryCreateHealer", "37", "80"),
        ("Behavior/BarbarianNervesOfSteel", 'index="Life"', 'index="Energy"'),
        ("Behavior/BarbarianIgnorePain", "75", "60"),
        ("Behavior/BarbarianIgnorePain", 'AllArmorBonus value="75"', 'AllArmorBonus value="60"'),
        ("Effect/"+COST, "0.000", "10.000")]:
        check(old in fields[where], "Invalid mutation fixture")
        try:
            verify_fields({**fields, where: fields[where].replace(old, wrong, 1)})
        except ValueError:
            failures += 1
        else:
            raise ValueError("Missed altered field "+where)
    return failures


def catalog_trees(package, manifest, selected, reader):
    folder = selected/"members.private"
    base = folder/"mods/heroesdata.stormmod/base.stormdata"
    stock, trees, defined = catalogs(package, manifest, folder, base/"triggerlibs/gamelib.galaxy", reader)
    check(sum(map(len, trees.values())) == 177 and all(list(rows) == sorted(
          rows, key=lambda c: (c.tier, c.column)) for rows in trees.values()), "Different tree order")
    return trees, defined


def compare_trees(left, right):
    changes = {}
    check(left.keys() == right.keys() and len(left) == 8, "Missing actor")
    for hero in left:
        for i, (a, b) in enumerate(zip(left[hero], right[hero], strict=True)):
            if a == b:
                continue
            check((a.tier, a.column) == (b.tier, b.column) and a.requires == b.requires == (),
                  "Prerequisite or coordinate moved")
            changes[hero, i] = a.talent, b.talent, b.tier, b.column
    check(changes == DELTA, "Different effective talent changes")


def audit(parent, package, receipt, manifest, selected, earlier, reader, fields):
    pinned(parent, *PARENT)
    pinned(package, *PACKAGE)
    source = json.loads(receipt.read_bytes())
    independent = json.loads(fields.read_bytes())
    resolved = json.loads(reader.read_bytes())
    check(source["source_map"] == PARENT[1] and source["build"] == 98858 and source["root"] == ROOT and
          (source["candidate_bytes"], source["candidate_sha256"]) == PACKAGE and
          all((r["map_bytes"], r["map_sha256"]) == PACKAGE and r["reader_sha256"] == DLL
              for r in (independent, resolved)) and independent["stock_heroes"] == 8 and
          resolved["resolved_tree_sha256"] == TREES and resolved["cells"] == 177, "Unexpected readback")
    before, after = archive(parent), archive(package)
    changes = changed_content(before, after)
    check(len(changes) == 5 and source["changed"] == changes, "Unexpected content hashes")
    # Read the parent separately. The earlier digest belongs to the attackable-well ancestor.
    check(json.loads(earlier.read_bytes())["resolved_tree_sha256"] ==
          "e3649ded29efbcd3ae43a956cb5f6b003206835231184f473ddac3dbf0e446d7", "Earlier catalog receipt")
    old, names = catalog_trees(parent, manifest, selected, earlier)
    new, available = catalog_trees(package, manifest, selected, reader)
    check(names == available, "Different set of talent identifiers")
    compare_trees(old, new)
    count = verify_fields(independent["resolved"])
    rejected = mutations(independent["resolved"])
    return dict(format="ten-two-hero-audit-v1", map_sha256=PACKAGE[1], reader_sha256=DLL, build=98858,
                source_map=PARENT[1], effective_tree_sha256=TREES, processed_cells=177, changed_cells=len(DELTA),
                unchanged_members=len(before)-len(changes), resolved_entries=count, mutations_rejected=rejected,
                stock_heroes=8, prior_bomb_costs_preserved=True, simulation_verified=False, target_sync_values=0,
                native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("parent", "package", "receipt", "manifest", "selected", "earlier", "reader", "fields"):
        cli.add_argument(name, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
