"""Independent MPQ comparison, tree reconstruction and retail-plus-map field audit for TEN."""
from argparse import ArgumentParser
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from audit_ten_hero_map_98858 import DLL, PACKAGE as PARENT, ROOT, TREES, catalog_trees, field
from literal_inputs_98785 import check, digest, pinned
from verify_attackable_wells_98785 import archive

CANDIDATE = (2251375, "7550db3c8c88bf27a997228b561f3fdabe082c4889318f3d90186497793f25d0")
RESOLVED = "9552676b7670695fe061d3be55c2b7f8f43c416e8f8c545cf1a20b0e3bccaa89"
FOLDER = "Base.StormData\\GameData\\"
BROOD = "AbathurCombatStyleLocustBrood"
SURVIVAL = "AbathurCombatStyleSurvivalInstincts"
MUTATION = "AbathurVolatileMutation"
NEST = "AbathurMasteryLocustMaster"
ABILITY = "AbathurLocustSwarm"
CELLS = {3: (BROOD, SURVIVAL), 18: (MUTATION, BROOD), 19: (SURVIVAL, MUTATION)}


def content(a, b):
    """Retain the complete previous byte prefix of every revised catalog."""
    targets = {"Hero": ["Abathur"], "Abil": [ABILITY], "Behavior": ["LocustTimedLife"],
               "Unit": ["AbathurLocust", "AbathurLocustBombardStrain"],
               "Effect": ["AbathurLocustWeaponDamage", "AbathurLocustBombardWeaponDamage", "HealLocust"]}
    changed = {FOLDER+k+"Data.xml" for k in targets}
    check(a.keys() == b.keys() and len(a) == 73 and {k for k in a if a[k] != b[k]} == changed,
          "Other archive content changed")
    for kind, ids in targets.items():
        name = FOLDER+kind+"Data.xml"
        end = b"</Catalog>\r\n"
        check(a[name].endswith(end) and b[name].startswith(a[name][:-len(end)]) and b[name].endswith(end),
              "Lost earlier overrides")
        old, new = ET.fromstring(a[name]), ET.fromstring(b[name])
        check(not {r.get("id") for r in old}.intersection(ids) and
              [r.get("id") for r in new[len(old):]] == ids, "Other catalog changes")
    return {k: {"before": digest(a[k]), "after": digest(b[k])} for k in sorted(changed)}


def trees(before, after):
    check(len(before) == 8 and before.keys() == after.keys() and
          sum(map(len, before.values())) == 177, "Unexpected hero registry")
    for h in before:
        if h != "HeroAbathur":
            check(before[h] == after[h], "Another hero changed")
    old, new = before["HeroAbathur"], after["HeroAbathur"]
    check(len(old) == len(new) == 24 and len({q.talent for q in new}) == 24 and
          {q.talent for q in old} == {q.talent for q in new}, "Talent set changed")
    check(all((p.tier, p.column, p.requires) == (q.tier, q.column, q.requires)
              for p, q in zip(old, new)), "Moved another property")
    check({i: (p.talent, q.talent) for i, (p, q) in enumerate(zip(old, new)) if p != q} == CELLS and
          (new[18].tier, new[18].column, new[18].requires) == (6, 3, ()) and
          (new[23].tier, new[23].column, new[23].talent, new[23].requires) == (7, 4, NEST, ()),
          "Unexpected choices")


def single(table, label):
    name = label.split("/")[1]
    check(label in table, "Missing "+label)
    node = ET.fromstring(table[label])
    check(node.get("id") == name and node.tag.startswith("C"+label.split("/")[0]), "Wrong "+label)
    return node


def merged(table):
    def get(label):
        return single(table, label)
    check(len(table) == 16, "Other set of inspected entries")
    for name, cmd, cd in ((BROOD, ABILITY, "45"), (NEST, "AbathurLocustNest", "45")):
        field(get("Talent/"+name), "Abil", cmd)
        field(get("Talent/"+name), "Active", "1")
        field(get("Abil/"+cmd), "Cost/Cooldown/TimeUse", cd)
        field(get("Abil/"+cmd), "Range", "6")
    field(get("Abil/AbathurSpawnLocusts"), "Cost/Cooldown/TimeUse", "15")
    field(get("Behavior/LocustSpawnTimer"), "Period", "0.5")
    field(get("Behavior/LocustTimedLife"), "Duration", "25")
    field(get("Effect/AbathurLocustSwarmCreatePersistent"), "PeriodCount", "3")
    field(get("Effect/AbathurLocustSwarmCreatePersistent"), "InitialDelay", "0.25")
    field(get("Effect/HealLocust"), "RechargeVitalFraction", "0")
    field(get("Behavior/LocustFatalResponse"), "DamageResponse/Handled", "HealLocust")
    for suffix in ("WeaponDamage", "BombardWeaponDamage"):
        hit = get("Effect/AbathurLocust"+suffix)
        field(hit, "LeechFraction[@index='Life']", "0")
        field(hit, "Amount", "36")
    for unit in ("AbathurLocust", "AbathurLocustBombardStrain"):
        field(get("Unit/"+unit), "LifeRegenRate", "0")
    field(get("Unit/AbathurLocust"), "BehaviorArray[@index='0']/Link", "LocustTimedLife")
    field(get("Unit/AbathurLocustNest"), "AbilArray/Link", "AbathurSpawnLocusts")
    field(get("Unit/AbathurLocustNest"), "BehaviorArray/Link", "LocustSpawnTimer")
    # The independent reader does not flatten inherited fields of the normal unit.
    normal = get("Unit/AbathurLocustNormal")
    check(not normal.findall("LifeRegenRate"), "Different normal inheritance")
    field(normal, "WeaponArray/Link", "AbathurLocustWeapon")
    return len(table)


def rejected(table):
    cases = [
        ("Abil/AbathurLocustSwarm", 'TimeUse value="45"', 'TimeUse value="75"'),
        ("Abil/AbathurLocustNest", 'TimeUse value="45"', 'TimeUse value="75"'),
        ("Behavior/LocustTimedLife", 'Duration value="25"', 'Duration value="-1"'),
        ("Effect/AbathurLocustSwarmCreatePersistent", 'PeriodCount value="3"', 'PeriodCount value="2"'),
        ("Effect/AbathurLocustWeaponDamage", 'LeechFraction index="Life"', 'LeechFraction index="Energy"'),
        ("Effect/AbathurLocustBombardWeaponDamage", 'LeechFraction index="Life"', 'LeechFraction index="Energy"'),
        ("Effect/HealLocust", 'RechargeVitalFraction value="0"', 'RechargeVitalFraction value="0.2"'),
        ("Unit/AbathurLocust", 'LifeRegenRate value="0"', 'LifeRegenRate value="-1"'),
        ("Unit/AbathurLocustBombardStrain", 'LifeRegenRate value="0"', 'LifeRegenRate value="-1"'),
        ("Talent/"+BROOD, 'Active value="1"', 'Active value="0"'),
        ("Talent/"+NEST, 'Active value="1"', 'Active value="0"')]
    for label, good, bad in cases:
        check(good in table[label], "Missing test field "+label)
        alternate = {**table, label: table[label].replace(good, bad, 1)}
        try:
            merged(alternate)
        except ValueError:
            continue
        raise ValueError("Missed altered "+label)
    return len(cases)


def audit(parent, package, receipt, manifest, selected, before, after, fields):
    pinned(parent, *PARENT)
    pinned(package, *CANDIDATE)
    report = json.loads(receipt.read_bytes())
    reader = json.loads(fields.read_bytes())
    prior = json.loads(before.read_bytes())
    current = json.loads(after.read_bytes())
    check((report["candidate_bytes"], report["candidate_sha256"]) == CANDIDATE and
          report["source_map"] == PARENT[1] and report["build"] == 98858 and report["root"] == ROOT and
          prior["resolved_tree_sha256"] == TREES and current["resolved_tree_sha256"] == RESOLVED and
          all(q["reader_sha256"] == DLL and (q["map_bytes"], q["map_sha256"]) == CANDIDATE
              for q in (current, reader)) and reader["stock_heroes"] == 8, "Unexpected evidence")
    hashes = content(archive(parent), archive(package))
    check(hashes == report["changed"] and report["unchanged_members"] == 68, "Different member hashes")
    original, source = catalog_trees(parent, manifest, selected, before)
    target, defined = catalog_trees(package, manifest, selected, after)
    check(source == defined, "Other definitions")
    trees(original, target)
    count = merged(reader["resolved"])
    invalid = rejected(reader["resolved"])
    return dict(format="ten-locust-map-audit-v1", map_sha256=CANDIDATE[1], prior_map=PARENT[1], build=98858,
                resolved_tree=RESOLVED, reader_sha256=DLL, inspected_entries=count, merged_mutations_rejected=invalid,
                retained_content_members=68, changed_cells=3, processed_cells=177, hero_count=8,
                normal_lifetime_inferred_from_parent=True, target_sync_values=0, simulation_verified=False,
                native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("parent", "package", "receipt", "manifest", "selected", "before", "after", "fields"):
        cli.add_argument(name, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
