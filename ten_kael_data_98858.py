"""Compare the effective Kael'thas choices with the 41810 roster and current XML."""
from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from literal_inputs_98785 import check, digest, pinned
from ten_bomb_cost_98858 import CATALOG, item
from ten_hero_effects_98858 import DATA, OLD, TEXT, XML, one, value

NAME = DATA+"heroes/kaelthasdata/kaelthasdata.xml"
BOMB = "KaelthasLivingBomb"
CRUSH = "KaelthasGravityCrush"
LAPSE = "KaelthasGravityLapse"
FURY = BOMB+"SunKingsFury"
POWER = "GenericArcanePower"
ARCANE = "TalentArcanePower"
REFUND = LAPSE+"NetherWindRestoreMana"
PASSIVE = "KaelthasHasLivingBombSunKingsFury"
OWN = "KaelthasTargetHasLivingBombOrChainBomb"
MARK = "TENGravityCrush"
CAN_MARK = "TENHasGravityCrush"
APPLY = "TENApplyGravityCrush"
VICTIM = "TENOwnGravityCrush"
BONUS = "TENSunKingsFuryDamage"
EMPOWERED = "TENEmpoweredFlamestrikeDamage"
SLOTS = {7: (3, 2, FURY, CRUSH), 15: (6, 2, BOMB+"Ignite", FURY),
         20: (7, 4, "KaelthasMasteryFlamethrower", POWER)}
LIVING = {BOMB+"ImpactDamage": ("Target", 42, 76), BOMB+"DoTDamage": ("Target", 42, 76),
          BOMB+"ExplosionDamage": ("Source", 215, 114)}
PYRO = ("KaelthasPyroblastDamage", "KaelthasPyroblastSplashDamage")
WEAPON = "KaelthasWeaponDamage"
NORMAL = "KaelthasFlamestrikeDamage"


def historical(roster):
    k, = [r for r in json.loads(pinned(roster, *OLD)) if r["id"] == "Kaelthas"]
    levels = (1, 4, 7, 10, 13, 16, 20)
    talents = {row["id"]: row for group in k["talents"].values() for row in group}
    data = {row["id"]: row for row in k["abilities"]["Kaelthas"]}
    for t, c, _, expected in SLOTS.values():
        check(k["talents"][str(levels[t-1])][c-1]["id"] == expected, "Other source talent")
    for title, tokens in ((CRUSH, ("25%", "4 seconds", "from Kael'thas")),
                          (FURY, ("Basic Attacks", "190", "0.04 per level", "bonus damage", "Living Bomb")),
                          (LAPSE+"NetherWind", ("30%", "85 Mana")), (BOMB+"FissionBomb", ("20%",)),
                          (POWER, ("400 Mana", "15%", "10 seconds"))):
        check(all(s in talents[title]["description"] for s in tokens), "Unknown old effect")
    check(talents[POWER]["cooldown"] == 60 and "228 " in data[BOMB]["description"] and
          "3 seconds" in data[BOMB]["description"] and "114 " in data[BOMB]["description"] and
          "810 " in data["KaelthasPyroblast"]["description"] and "405 " in data["KaelthasPyroblast"]["description"]
          and "213 " in data["KaelthasFlamestrike"]["description"], "Other reference amounts")
    return dict(bomb_over_time=228, explosion=114, spell_power_duration=10, mana_restored=400,
                ability_power_percent=15, fury_damage=190, crush_percent=25, crush_seconds=4, wind_refund=85)


def arcane(docs):
    def lookup(kind, key):
        e, = [r for d in docs for r in d.findall(f"{kind}[@id='{key}']")]
        return e
    t = lookup("CTalent", POWER)
    b = lookup("CItemAbil", ARCANE)
    u = lookup("CUnit", ARCANE)
    a = lookup("CAbilEffectInstant", ARCANE)
    route = lookup("CEffectSet", value(a, "Effect"))
    check(value(t, "Active") == "1" and value(t, "Abil") == ARCANE and
          value(t, "Face") == value(b, "Face") == value(a, "CmdButtonArray", "DefaultButtonFace")
          and u.get("parent") == "ITEM" and value(a, "Cost/Cooldown", "TimeUse") == "60",
          "Active ability path")
    status, mana = [r.get("value") for r in route.findall("EffectArray")]
    effect = lookup("CEffectModifyUnit", mana)
    buff = lookup("CBehaviorBuff", value(lookup("CEffectApplyBehavior", status), "Behavior"))
    check(value(effect, "ImpactUnit", "Value") == "Source" and
          value(effect, "VitalArray[@index='Energy']/Change") == "400" and value(buff, "Duration") == "10" and
          value(buff, "Modification/DamageDealtFraction[@index='Ability']") == "0.15", "Other bonus")
    return dict(active=True, unit=ARCANE, mana=400, cooldown=60, ability_percent=15, seconds=10)


def entries(node, field="EffectArray"):
    return [t.get("value") for t in node.findall(field)]


def modifications(node):
    return [(value(r, "Entry"), value(r, "Field"), value(r, "Value"))
            for r in node.findall("AbilityModificationArray/Modifications") if value(r, "Catalog") == "Effect"]


def bomb(k):
    for suffix in ("Target", "ChainBombTarget"):
        status = item(k, "CBehaviorBuff", BOMB+suffix)
        check([value(status, key) for key in ("Duration", "Period", "PeriodCount", "InitialEffect", "PeriodicEffect")]
              == ["3", "1", "2", BOMB+"ImpactSet", BOMB+"TicSet"], "Unknown damage schedule")
    for group, n in (("ImpactSet", "ImpactDamage"), ("TicSet", "DoTDamage")):
        check(entries(item(k, "CEffectSet", BOMB+group)).count(BOMB+n) == 1, "Other damage count")
    for n, (side, base, _) in LIVING.items():
        dmg = item(k, "CEffectDamage", n)
        mod = one(dmg, "MultiplicativeModifierArray")
        check(value(dmg, "Amount") == str(base) and mod.get("index") == side+"HasSunKingsDebuff" and
              mod.get("Modifier") == "0.35" and mod.get("Validator") == "KaelthasHasSunKingsFuryTalentDebuff"+
              ("Source" if side == "Source" else ""), "Different current spread bonus")
    check(entries(item(k, "CValidatorCombine", OWN), "CombineArray") ==
          ["KaelthasTargetHasLivingBomb", "KaelthasTargetHasLivingBombChainBomb"], "Other variants")
    for middle in ("", "ChainBomb"):
        cond = item(k, "CValidatorUnitCompareBehaviorCount", "KaelthasTargetHasLivingBomb"+middle)
        check(value(cond, "Behavior") == BOMB+middle+"Target" and value(cond, "Value") == "1"
              and value(cond, "RequireOriginPlayer", "Value") == "Caster", "Other bomb owner")
    passive = item(k, "CValidatorPlayerTalent", PASSIVE)
    check(value(passive, "WhichPlayer", "Value") == "Caster" and value(passive, "Value") == FURY and
          value(passive, "Find") == "1", "Other Fury owner")
    fission = modifications(item(k, "CTalent", BOMB+"FissionBomb"))
    areas = {BOMB+m+"SearchArea"+target for m in ("Explosion", "ChainBomb")
             for target in ("Source", "Target", "TargetDead")}
    check(len(fission) == 6 and set(fission) == {(name, "AreaArray[0].Radius", "1.200000") for name in areas}
          and all(value(item(k, "CEffectEnumArea", a), "AreaArray/Radius") == "3.3" for a in areas),
          "Unknown explosion radius")
    spread = "KaelThasLivingBombMasterOfFlameApplyChainBombTarget"
    enable = item(k, "CEffectSet", spread)
    check(modifications(item(k, "CTalent", "KaelthasMasterOfFlames")) == [(spread, "Chance", "1.000000")] and
          value(enable, "Chance") == "0" and entries(enable) == [BOMB+"ChainBombApplyTargetBehaviorDelayPersistent"],
          "Other spread route")
    return dict(periodic=2, initial=1, current_bomb=126, restored_bomb=3*LIVING[BOMB+"ImpactDamage"][2],
                modern_spread_bonus_percent=35, current_radius="3.3", fission_radius_percent=20,
                fission_routes=6, master_of_flames_chance=[0, 1], explosion=[215, 114])


def tree(k):
    hero = item(k, "CHero", "Kaelthas")
    slots = hero.findall("TalentTreeArray")
    check(len(slots) == 21 and len(hero.findall("LevelScalingArray")) == 6, "Other tree or scaling group")
    for index, (t, c, old, target) in SLOTS.items():
        check(slots[index].attrib == dict(Talent=old, Tier=str(t), Column=str(c)) and not len(slots[index]),
              "Other position or prerequisite")
    for i, current in ((10, "KaelthasHeroicAbilityPyroblast"), (13, BOMB+"FissionBomb"),
                       (19, "KaelthasMasterOfFlames")):
        check(slots[i].get("Talent") == current and not len(slots[i]), "Other later selection")
    coeff = {value(r, "Entry"): value(r, "Value") for r in hero.findall("LevelScalingArray/Modifications")
             if value(r, "Catalog") == "Effect" and value(r, "Field") == "Amount"}
    check(all(coeff[n] == "0.040000" for n in (WEAPON, NORMAL, *LIVING)) and
          all(coeff[n] == "0.050000" for n in PYRO), "Other scaling rates")
    return [dict(index=i, tier=t, column=c, retail=name, historical=old)
            for i, (t, c, name, old) in SLOTS.items()]


def compare(k, old):
    hero = item(k, "CUnit", "HeroKaelthas")
    check([value(hero, s) for s in ("LifeStart", "LifeMax", "LifeRegenRate")] == ["1595", "1595", "3.3164"],
          "Other retail health")
    stats = old["stats"]["Kaelthas"]
    check((stats["hp"], stats["hpRegen"], stats["hpPerLevel"], stats["hpRegenPerLevel"]) ==
          (1465, 3.0507, 4, 4), "Other base stats")
    scale = item(k, "CHero", "Kaelthas").findall("LevelScalingArray/Modifications")
    life = {value(r, "Field"): value(r, "Value") for r in scale if value(r, "Entry") == "HeroKaelthas"}
    check(life == {k: "0.040000" for k in ("LifeStart", "LifeMax", "LifeRegenRate")}, "Other unit scaling")
    old_abilities = {e["id"]: e for e in old["abilities"]["Kaelthas"]}
    for n, energy, wait in (("KaelthasFlamestrike", 70, 7), (BOMB, 50, 10), (LAPSE, 85, 13),
                            ("KaelthasPyroblast", 80, 100), ("KaelthasPhoenix", 80, 60)):
        a = item(k, "CAbilEffectTarget", n)
        live = int(value(a, "Cost/Vital[@index='Energy']")), int(value(a, "Cost/Cooldown", "TimeUse"))
        check((old_abilities[n]["manaCost"], old_abilities[n]["cooldown"]) == (energy, wait)
              and live == ((90, 12) if n == LAPSE else (energy, wait)), "Other ability cost")
    check("78 " in old_abilities["KaelthasPhoenix"]["description"] and
          "50%" in old_abilities["KaelthasPhoenix"]["description"] and
          "320.4 " in old_abilities["KaelthasFlamestrike"]["description"], "Other historical spells")
    amounts = {r.attrib["id"]: r.find("Amount").get("value") for r in k.findall("CEffectDamage")
               if r.find("Amount") is not None}
    check([amounts[n] for n in (NORMAL, *PYRO, "KaelthasPhoenixMissileDamage", "KaelthasPhoenixWeaponDamage",
                                 "KaelthasPhoenixWeaponSplashDamage")] ==
          ["345", "810", "405", "84", "$KaelthasPhoenixWeaponDamageAmount", "$KaelthasPhoneixWeaponSplashDamageAmount"]
          and item(k, "const", "$KaelthasPhoenixWeaponDamageAmount").get("value") == "84"
          and item(k, "const", "$KaelthasPhoenixWeaponSplashModifier").get("value") == "0.5",
          "Other current damage")
    for group, i in (("KaelthasFlamestrikeImpactSet", 0), ("KaelthasFlamestrikeVerdantSpheresImpactSet", 1)):
        check(entries(item(k, "CEffectSet", group))[i] == NORMAL, "Other impact order")
    check(value(item(k, "CEffectLaunchMissile", "KaelthasWeaponLaunchMissile"), "ImpactEffect")
          == "KaelthasWeaponImpactSet" and entries(item(k, "CEffectSet", "KaelthasWeaponImpactSet"))[2:4]
          == [WEAPON, "KaelthasWeaponPostImpactSet"] and not len(item(k, "CEffectSet", "KaelthasWeaponPostImpactSet")),
          "Other basic attack order")
    current = item(k, "CEffectCreateHealer", REFUND)
    check(value(current, "RechargeVitalRate") == "80" and value(current, "Chance") == "0"
          and value(current, "ImpactUnit", "Value") == "Caster" and "TargetIsHero" in entries(current, "ValidatorArray")
          and (REFUND, "Chance", "1.000000") in modifications(item(k, "CTalent", LAPSE+"NetherWind"))
          and entries(item(k, "CEffectSet", LAPSE+"ImpactTalentSet")) == [LAPSE+"EnergyRoilModifyCooldown", REFUND]
          and LAPSE+"ImpactTalentSet" in entries(item(k, "CEffectSet", LAPSE+"ImpactSet")), "Other Gravity Lapse path")
    return dict(health=[1595, 1465], regeneration=["3.3164", "3.0507"], cost=[90, 85], cooldown=[12, 13],
                refund=[80, 85], normal_q=[345, 213], empowered_q=["345", "320.4"], phoenix=[84, 78],
                splash=[42, 39], pyroblast=[810, 405], base_range_restored=False)


def inspect(roster, archive, texts):
    old, = [v for v in json.loads(pinned(roster, *OLD)) if v["id"] == "Kaelthas"]
    with ZipFile(BytesIO(pinned(archive, *XML))) as z:
        raw = z.read(NAME)
        check((len(raw), digest(raw)) == CATALOG, "Wrong hero data")
        k = ET.fromstring(raw)
        docs = [ET.fromstring(z.read(DATA+key+"data.xml")) for key in
                ("abil", "effect", "behavior", "talent", "item", "unit")]
        fresh = (MARK, CAN_MARK, APPLY, VICTIM, BONUS, CRUSH, EMPOWERED)
        for key in z.namelist():
            if key.endswith(".xml"):
                blob = z.read(key)
                check(all(s.encode() not in blob for s in fresh), "Conflicting identifier")
    terms = pinned(texts, *TEXT).decode("utf-8-sig").splitlines()
    tooltip, = [t for t in terms if t.startswith("Button/Tooltip/KaelthasLivingBomb=")]
    check("KaelthasLivingBombDoTDamage,Amount * Behavior,KaelthasLivingBombTarget,Duration" in tooltip and
          "KaelthasLivingBombExplosionDamage,Amount" in tooltip, "Different per-second interpretation")
    return dict(format="ten-kael-data-v1", original=OLD[1], xml=XML[1], texts=TEXT[1], hero=CATALOG[1],
                earlier=historical(roster), active=arcane(docs), positions=tree(k), bomb=bomb(k),
                changes=compare(k, old), native_playback_verified=False, simulation_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("roster", "archive", "texts"):
        cli.add_argument(name, type=Path)
    print(json.dumps(inspect(**vars(cli.parse_args())), indent=2, sort_keys=True))
