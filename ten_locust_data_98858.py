"""Follow the Abathur locust paths and the inherited unit lifetime in the 98858 data."""
from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from literal_inputs_98785 import check, pinned
from ten_bomb_cost_98858 import item
from ten_hero_effects_98858 import DATA, OLD, TEXT, XML, one, value

STOCK = (309244, "757008e78542e0e291977695711a724b5811caba2a3328d66068f432dad2a9ea")
NAME = DATA+"heroes/abathurdata/abathurdata.xml"
HERO = "Abathur"
BROOD = "AbathurCombatStyleLocustBrood"
OLD_BROOD = "AbathurCombatStyleLocustSwarm"
NEST = "AbathurMasteryLocustMaster"
BOMBARD = "AbathurCombatStyleBombardStrain"
SWARM = "AbathurLocustSwarm"
BUILD = "AbathurLocustNest"
SPAWN = "AbathurSpawnLocusts"
TIMER = "LocustTimedLife"
NORMAL, SPECIAL = "AbathurLocustNormal", "AbathurLocustBombardStrain"
HEAL = "HealLocust"
EFFECTS = ("AbathurLocustWeaponDamage", "AbathurLocustBombardWeaponDamage")
CELLS = {3: (1, 4, BROOD, "AbathurCombatStyleSurvivalInstincts"),
         18: (6, 3, "AbathurVolatileMutation", BROOD),
         19: (6, 4, "AbathurCombatStyleSurvivalInstincts", "AbathurVolatileMutation")}


def historical(path):
    old, = [r for r in json.loads(pinned(path, *OLD)) if r["id"] == HERO]
    trait, = [s for s in old["abilities"][HERO] if s["id"] == SPAWN]
    check(trait["trait"] and trait["cooldown"] == 15 and "15 seconds" in trait["description"]
          and "25 seconds" in trait["description"], "Earlier lifetime")
    talents = old["talents"]
    check([r["id"] for r in talents["16"]] == ["AbathurMasteryEnvenomedSpikes",
          "AbathurMasteryAdrenalineBoost", OLD_BROOD, "AbathurVolatileMutation"] and
          any(r["id"] == CELLS[3][3] for r in talents["1"]), "Earlier locations")
    brood, nest = talents["16"][2], talents["20"][3]
    check(nest["id"] == NEST and brood["cooldown"] == nest["cooldown"] == 45 and
          "3 Locusts" in brood["description"] and "periodically spawns" in nest["description"]
          and "Only one" in nest["description"], "Different 41810 abilities")
    return brood["name"], nest["name"]


def timed_life(a, buffs, effects):
    parent = item(buffs, "CBehaviorBuff", "StormTimedLife")
    buff = item(a, "CBehaviorBuff", TIMER)
    check(buff.get("parent") == parent.get("id") and value(buff, "Duration") == "-1" and
          not buff.findall("ExpireEffect") and value(parent, "ExpireEffect") == "TimedLifeFate" and
          value(parent, "BuffFlags[@index='DurationRepresentsUnitLifetime']") == "1", "Other timer")
    kill = item(effects, "CEffectDamage", "TimedLifeFate")
    check(value(kill, "Flags[@index='Kill']") == value(kill, "Flags[@index='NoKillCredit']") == "1" and
          value(kill, "Death") == "Timeout", "Different expiry")
    unit = item(a, "CUnit", "AbathurLocust")
    tags = [v.get("Link") for v in unit.findall("BehaviorArray")]
    check(tags == [TIMER, "AbathurLocustKillCreditAura"] and value(unit, "LifeRegenRate") ==
          "-$AbathurLocustLifeDecayRate", "Locust base")
    normal, siege = [item(a, "CUnit", key) for key in (NORMAL, SPECIAL)]
    check(all(u.get("parent") == unit.get("id") and not u.findall("BehaviorArray") for u in (normal, siege))
          and not normal.findall("LifeRegenRate") and value(siege, "LifeRegenRate") ==
          "-$AbathurLocustBombardLifeDecayRate", "Life rate override")
    constants = {e.attrib["id"]: e.attrib["value"] for e in a.findall("const")}
    check(all(constants["$AbathurLocust"+k] == v for k, v in (
        ("Health", "225"), ("DecayDuration", "17"), ("BombardDecayModifier", "0.6"),
        ("LifeDecayRate", "/($AbathurLocustHealth $AbathurLocustDecayDuration)"),
        ("BombardLifeDecayRate", "*($AbathurLocustLifeDecayRate $AbathurLocustBombardDecayModifier)"))),
        "Decay terms")
    for kind in (NORMAL, SPECIAL):
        changes = [r for r in item(a, "CHero", HERO).findall("LevelScalingArray/Modifications")
                   if value(r, "Entry") == kind and value(r, "Field") == "LifeRegenRate"]
        check(len(changes) == 1 and value(changes[0], "Value") == "0.040000" and
              not changes[0].findall("Type"), "Other life rate scaling")
    return dict(duration=["-1", "25"], decay_duration=17, bombard_decay_factor="0.6",
                base_rate_override="0", bombard_rate_override="0", inherited_expiry="TimedLifeFate",
                base_health_retained=225, original_health_verified=False)


def healing(a):
    for name in EFFECTS:
        damage = item(a, "CEffectDamage", name)
        check(value(damage, "LeechFraction[@index='Life']") == "0.2" and value(damage, "Amount") == "36",
              "Other weapon healing")
    aura = item(a, "CBehaviorBuff", "AbathurLocustKillCreditAura")
    search = item(a, "CEffectEnumArea", value(aura, "PeriodicEffect"))
    apply = item(a, "CEffectApplyBehavior", value(search, "AreaArray", "Effect"))
    handler = item(a, "CBehaviorBuff", value(apply, "Behavior"))
    check(value(handler, "DamageResponse/Fatal") == "1" and value(handler, "DamageResponse/Handled") == HEAL,
          "Other fatal response")
    recharge = item(a, "CEffectCreateHealer", HEAL)
    check(value(recharge, "RechargeVitalFraction") == "0.2" and value(recharge, "ImpactUnit", "Value") == "Caster",
          "Other fatal heal")
    return dict(weapon_leech=["0.2", "0"], fatal_response_heal=["0.2", "0"], base_damage_retained=36,
                historical_damage_verified=False)


def slots(a):
    rows = item(a, "CHero", HERO).findall("TalentTreeArray")
    check(len(rows) == 24 and rows[23].get("Talent") == NEST and rows[15].get("Talent") == BOMBARD,
          "Different talent schedule")
    for slot, (tier, col, old, target) in CELLS.items():
        check(rows[slot].attrib == dict(Talent=old, Tier=str(tier), Column=str(col)) and
              not len(rows[slot]), "Talent position or prerequisite changed")
        item(a, "CTalent", target)
    check({v[2] for v in CELLS.values()} == {v[3] for v in CELLS.values()}, "Removed or duplicated talent")
    return [dict(index=i, tier=t, column=c, previous=v, current=w) for i, (t, c, v, w) in CELLS.items()]


def cast(a, texts, key, button, ability, cooldown, name):
    talent = item(a, "CTalent", key)
    behavior = item(a, "CBehaviorAbility", value(talent, "RankArray/BehaviorArray"))
    check(value(talent, "Face") == button and value(talent, "Abil") == ability and
          value(talent, "Active") == "1" and one(behavior, "Buttons").attrib ==
          dict(Face=button, Type="AbilCmd", AbilCmd=ability+",Execute"), "Different active item")
    check(texts.count("Button/Name/"+button+"="+name) == 1, "Historical and retail labels differ")
    target = item(a, "CAbilEffectTarget", ability)
    check(value(target, "Range") == "6" and value(target, "Cost/Cooldown", "TimeUse") == str(cooldown) and
          value(target, "CmdButtonArray[@index='Execute']", "DefaultButtonFace") == button, "Cast properties")
    return value(target, "Effect")


def summon(a, old_names, texts):
    multi = cast(a, texts, BROOD, SWARM, SWARM, 75, old_names[0])
    nest = cast(a, texts, NEST, "AbathurLocustMasterHotbar", BUILD, 45, old_names[1])
    burst = item(a, "CEffectCreatePersistent", multi)
    check(value(burst, "PeriodCount") == "3" and value(burst, "InitialDelay") == "0.25" and
          value(burst, "PeriodicPeriodArray") == "0" and value(burst, "Flags[@index='RandomOffset']") == "1"
          and len(burst.findall("PeriodicOffsetArray")) == 6, "Brood offsets")
    mode = value(item(a, "CTalent", BOMBARD), "RankArray/BehaviorArray")
    gate = item(a, "CValidatorUnitCompareBehaviorCount", "HasAbathurBombardStrain")
    check(value(gate, "Behavior") == mode == BOMBARD and value(gate, "WhichUnit", "Value") == "Source"
          and value(gate, "Value") == "1", "Bombard condition")
    chain = item(a, "CEffectSet", nest)
    spawn = item(a, "CEffectCreateUnit", value(chain, "EffectArray"))
    check(value(spawn, "SpawnUnit") == BUILD and value(spawn, "WhichLocation", "Value") == "TargetPoint",
          "Nest creation")
    structure = item(a, "CUnit", BUILD)
    check(value(structure, "AbilArray", "Link") == SPAWN and value(structure, "BehaviorArray", "Link") ==
          "LocustSpawnTimer", "Nest ability")
    timer = item(a, "CBehaviorBuff", "LocustSpawnTimer")
    order = item(a, "CEffectIssueOrder", value(timer, "PeriodicEffect"))
    ability = item(a, "CAbilEffectInstant", SPAWN)
    check(value(timer, "Period") == "0.5" and value(order, "Abil") == SPAWN and
          value(ability, "Cost/Cooldown", "TimeUse") == "15", "Spawn timing")
    for switch, source in ((value(burst, "PeriodicEffectArray"), "TargetPoint"), (value(ability, "Effect"), "SourcePoint")):
        route = item(a, "CEffectSwitch", switch)
        check([c.get("Validator") for c in route.findall("CaseArray")] ==
              ["HasAbathurAssaultStrain", "HasAbathurBombardStrain"], "Other strain precedence")
        for effect, unit in ((value(route, "CaseDefault"), NORMAL),
                             (value(route, "CaseArray[@Validator='HasAbathurBombardStrain']", "Effect"), SPECIAL)):
            create = item(a, "CEffectCreateUnit", effect)
            check(value(create, "SpawnUnit") == unit and value(create, "WhichLocation", "Value") == source,
                  "Other spawn branch")
    return dict(brood_cooldown=[75, 45], brood_count=3, brood_delay="0.25", random_offset_count=6,
                nest_cooldown=45, nest_period="0.5", automatic_cooldown=15, only_one_nest_verified=False)


def inspect(roster, archive, texts):
    with ZipFile(BytesIO(pinned(archive, *XML))) as z:
        a = ET.fromstring(z.read(NAME))
        buffs = ET.fromstring(z.read(DATA+"behaviordata.xml"))
        fx = ET.fromstring(z.read("mods/core.stormmod/base.stormdata/gamedata/effectdata.xml"))
        check([k for k in z.namelist() if k.endswith(".xml") and HEAL.encode() in z.read(k)] == [NAME],
              "Other uses of locust heal")
    terms = pinned(texts, *TEXT).decode("utf-8-sig").splitlines()
    return dict(format="ten-locust-data-v1", original=OLD[1], xml=XML[1], strings=TEXT[1],
                cells=slots(a), casts=summon(a, historical(roster), terms), timed_life=timed_life(a, buffs, fx),
                healing=healing(a), native_playback_verified=False, simulation_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("roster", "archive", "texts"):
        cli.add_argument(name, type=Path)
    print(json.dumps(inspect(**vars(cli.parse_args())), indent=2, sort_keys=True))
