"""Audit the Kael'thas MPQ, recovered talent tree and a second reader's catalog values."""
from argparse import ArgumentParser
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from audit_ten_hero_map_98858 import DLL, ROOT, catalog_trees, field
from audit_ten_locust_map_98858 import CANDIDATE as PARENT, FOLDER, RESOLVED as TREES, single
from literal_inputs_98785 import check, digest, pinned
from verify_attackable_wells_98785 import archive

CANDIDATE = (2257915, "ec016457d56343fbb7c760c6a2e7de21a8a92b48c3b03a7d7b5c672f127f1f01")
RESOLVED = "8d7fb68af12fa6bac3f30c0038f395c4e9fd19a6a9435841b62acc0b85c729e5"
FURY = "KaelthasLivingBombSunKingsFury"
POWER = "GenericArcanePower"
CRUSH = "KaelthasGravityCrush"
CHANGED = {7: (FURY, CRUSH), 15: ("KaelthasLivingBombIgnite", FURY), 20: ("KaelthasMasteryFlamethrower", POWER)}
IMPACTS = ("KaelthasFlamestrikeDamage", "TENEmpoweredFlamestrikeDamage", "KaelthasLivingBombImpactDamage",
           "KaelthasLivingBombDoTDamage", "KaelthasLivingBombExplosionDamage", "KaelthasPyroblastDamage",
           "KaelthasPyroblastSplashDamage", "KaelthasWeaponDamage", "TENSunKingsFuryDamage")
PHOENIX = ("KaelthasPhoenixMissileDamage", "KaelthasPhoenixWeaponDamage", "KaelthasPhoenixWeaponSplashDamage")
PREFIX = ("TENApplyGravityCrush", "KaelthasGravityLapseImpactTalentSet", "KaelthasGravityLapseNetherWindRestoreMana",
          "KaelthasFlamestrikeVerdantSpheresImpactSet", "KaelthasWeaponPostImpactSet")


def content(a, b):
    targets = {"Hero": ["Kaelthas"], "Abil": ["KaelthasGravityLapse"], "Behavior": ["TENGravityCrush"],
               "Talent": [CRUSH], "Unit": ["HeroKaelthas"], "Validator": ["TENHasGravityCrush", "TENOwnGravityCrush"],
               "Effect": [*PREFIX, *IMPACTS, *PHOENIX]}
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
    check(len(before) == 8 and before.keys() == after.keys() and sum(map(len, before.values())) == 177,
          "Other hero registry")
    for hero in before:
        if hero != "HeroKaelthas":
            check(before[hero] == after[hero], "Changed other hero")
    old, new = before["HeroKaelthas"], after["HeroKaelthas"]
    check(len(new) == len(old) == len({row.talent for row in new}) == 21 and
          all((a.tier, a.column, a.requires) == (b.tier, b.column, b.requires)
              for a, b in zip(old, new)), "Moved Kael'thas prerequisite or coordinate")
    check({n: (a.talent, b.talent) for n, (a, b) in enumerate(zip(old, new)) if a != b} == CHANGED and
          [(new[i].tier, new[i].column, new[i].requires) for i in CHANGED] == [(3, 2, ()), (6, 2, ()), (7, 4, ())],
          "Wrong restored choices")


def merged(table):
    def get(label):
        return single(table, label)
    check(len(table) == 37, "Other set of inspected entries")
    for path, want in (("LifeStart", "1465"), ("LifeMax", "1465"), ("LifeRegenRate", "3.0507")):
        field(get("Unit/HeroKaelthas"), path, want)
    ability = get("Abil/KaelthasGravityLapse")
    field(ability, "Cost/Vital[@index='Energy']", "85")
    field(ability, "Cost/Cooldown/TimeUse", "13")
    for path, want in (("Face", "KaelthasGravityLapse"), ("Abil", "KaelthasGravityLapse")):
        field(get("Talent/"+CRUSH), path, want)
    field(get("Talent/"+POWER), "Abil", "TalentArcanePower")
    field(get("Talent/"+POWER), "Active", "1")
    for skill in (FURY, "KaelthasMasterOfFlames", "KaelthasLivingBombFissionBomb"):
        field(get("Talent/"+skill), "Abil", "KaelthasLivingBomb")
    for n, title in (("TENHasGravityCrush", CRUSH), ("KaelthasHasLivingBombSunKingsFury", FURY)):
        data = get("Validator/"+n)
        field(data, "WhichPlayer", "Caster")
        field(data, "Find", "1")
        field(data, "Value", title)
    field(get("Behavior/TENGravityCrush"), "Duration", "4")
    field(get("Validator/TENOwnGravityCrush"), "Behavior", "TENGravityCrush")
    field(get("Validator/TENOwnGravityCrush"), "RequireOriginPlayer", "Caster")
    field(get("Validator/TENOwnGravityCrush"), "Value", "1")
    for suffix in ("", "ChainBomb"):
        tag = get("Validator/KaelthasTargetHasLivingBomb"+suffix)
        field(tag, "RequireOriginPlayer", "Caster")
        field(tag, "Behavior", "KaelthasLivingBomb"+suffix+"Target")
        b = get("Behavior/KaelthasLivingBomb"+suffix+"Target")
        for what, v in (("PeriodCount", "2"), ("Duration", "3"), ("Period", "1"),
                        ("InitialEffect", "KaelthasLivingBombImpactSet"), ("PeriodicEffect", "KaelthasLivingBombTicSet")):
            field(b, what, v)
    field(get("Effect/"+PREFIX[0]), "ValidatorArray", "TENHasGravityCrush")
    field(get("Effect/"+PREFIX[0]), "Behavior", "TENGravityCrush")
    field(get("Effect/"+PREFIX[2]), "RechargeVitalRate", "85")
    for kind, name, key, required in (
            ("Validator", "KaelthasTargetHasLivingBombOrChainBomb", "CombineArray",
             ["KaelthasTargetHasLivingBomb", "KaelthasTargetHasLivingBombChainBomb"]),
            ("Effect", PREFIX[1], "EffectArray", ["KaelthasGravityLapseEnergyRoilModifyCooldown", PREFIX[2], PREFIX[0]]),
            ("Effect", PREFIX[4], "EffectArray", [IMPACTS[8]]),
            ("Effect", IMPACTS[8], "ValidatorArray",
             ["KaelthasHasLivingBombSunKingsFury", "KaelthasTargetHasLivingBombOrChainBomb"])):
        check([n.get("value") for n in get(kind+"/"+name).findall(key)] == required, "Other route " + name)
    for name, pos, wanted in ((PREFIX[3], 1, IMPACTS[1]), ("KaelthasWeaponImpactSet", 3, PREFIX[4]),
                              ("KaelthasLivingBombImpactSet", 0, IMPACTS[2]), ("KaelthasLivingBombTicSet", 1, IMPACTS[3])):
        field(get("Effect/"+name), f"EffectArray[@index='{pos}']", wanted)
    for n, v in zip(IMPACTS+PHOENIX, ("213", "320.4", "76", "76", "114", "810", "405", "65", "190", "78", "78", "39"),
                    strict=True):
        e = get("Effect/"+n)
        field(e, "Amount", v)
        mods = e.findall("MultiplicativeModifierArray")
        if n in PHOENIX:
            check(not mods, "Crush on Phoenix")
        else:
            check(len(mods) == 1 and mods[0].get("index") == "TENGravityCrush", "Other multiplier " + n)
            field(mods[0], "Validator", "TENOwnGravityCrush")
            field(mods[0], "Modifier", "0.25")
    h = get("Hero/Kaelthas")
    check(len(h.findall("LevelScalingArray")) == 8, "Unexpected scaling count")
    for i, effect in ((6, IMPACTS[8]), (7, IMPACTS[1])):
        for key, value in (("Entry", effect), ("Field", "Amount"), ("Catalog", "Effect"),
                           ("Value", "0.040000"), ("AffectedByAbilityPower", "1"), ("AffectedByOverdrive", "1")):
            site, = h.findall(f"LevelScalingArray[@index='{i}']/Modifications")
            field(site, key, value)
    return len(table)


def rejected(table):
    mutations = [
        ("Unit/HeroKaelthas", "LifeMax", "1595"),
        ("Abil/KaelthasGravityLapse", "Cost/Cooldown/TimeUse", "12"),
        ("Abil/KaelthasGravityLapse", "Cost/Vital[@index='Energy']", "90"),
        ("Talent/"+POWER, "Active", "0"),
        ("Talent/"+CRUSH, "Abil", "KaelthasLivingBomb"),
        ("Behavior/TENGravityCrush", "Duration", "3"),
        ("Validator/TENOwnGravityCrush", "RequireOriginPlayer", "Target"),
        ("Validator/KaelthasTargetHasLivingBombChainBomb", "RequireOriginPlayer", "Target"),
        ("Effect/"+PREFIX[0], "ValidatorArray", "Other"),
        ("Effect/"+PREFIX[2], "RechargeVitalRate", "80"),
        ("Effect/"+PREFIX[4], "EffectArray", "Other"),
        ("Effect/"+IMPACTS[2], "MultiplicativeModifierArray/Modifier", "0.35"),
        ("Effect/"+IMPACTS[6], "MultiplicativeModifierArray/Validator", "Other"),
        ("Hero/Kaelthas", "LevelScalingArray[@index='6']/Modifications/Entry", "Unknown")]
    mutations += [("Effect/"+n, "Amount", "0") for n in IMPACTS+PHOENIX]
    for label, field_name, wrong in mutations:
        e = single(table, label)
        target = e.find(field_name)
        check(target is not None and target.get("value") != wrong, "Missing mutation site "+field_name)
        target.set("value", wrong)
        try:
            merged({**table, label: ET.tostring(e, encoding="unicode")})
        except ValueError:
            continue
        raise ValueError("Missed altered "+label)
    return len(mutations)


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
    check(hashes == report["changed"] and report["unchanged_members"] == 66, "Different member hashes")
    original, source = catalog_trees(parent, manifest, selected, before)
    target, defined = catalog_trees(package, manifest, selected, after)
    check(CRUSH not in source and POWER in source and defined == source | {CRUSH}, "Other definitions")
    trees(original, target)
    count = merged(reader["resolved"])
    invalid = rejected(reader["resolved"])
    return dict(format="ten-kael-map-audit-v1", map_sha256=CANDIDATE[1], prior_map=PARENT[1], build=98858,
                resolved_tree=RESOLVED, reader_sha256=DLL, inspected_entries=count, merged_mutations_rejected=invalid,
                retained_content_members=66, changed_cells=3, processed_cells=177, hero_count=8,
                new_talent_definitions=1, bonus_damage_type_verified=False, target_sync_values=0, simulation_verified=False,
                native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("parent", "package", "receipt", "manifest", "selected", "before", "after", "fields"):
        cli.add_argument(name, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
