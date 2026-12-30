"""Audit the recorded and current effects behind eight later Sonya and Anub'arak choices."""
from argparse import ArgumentParser
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from literal_inputs_98785 import check, pinned
from ten_bomb_cost_98858 import item

OLD = (417280, "aaf264de6c3e31ce4bee1b1a5d658d695036393e4077e539630dd553698e9bbb")
XML = (10377149, "e6f5cb365585124eb9c01fbf8bfce68fdd9c4dd89a8c7fd4818c2df937bf593d")
TEXT = (2623076, "4a1ea412af951ff2d325b4ebb527380f5868ef5e5ea614c440c09905e745ec03")
HELPER = (1381072, "947590b406ae9e2b6af956976c444455d081964c79b6d49dff57ad034acdc6d0")
DATA = "mods/heroesdata.stormmod/base.stormdata/gamedata/"
ANUB, SONYA = "Anubarak", "Barbarian"
FOLLOW, RAGE = "GenericTalentFollowThrough", "GenericTalentBurningRage"
WRATH, STEEL, PAIN = "BarbarianHeroicAbilityWrathoftheBerserker", "BarbarianNervesOfSteel", "BarbarianIgnorePain"
MYSTIC = "BarbarianMysticalSpear"
UNDER, EPIC = "AnubarakMasteryUnderkingBurrowCharge", "AnubarakMasteryEpicenterBurrowCharge"
HIVE = "AnubarakLocustSwarmHiveMaster"
CHARGE, SPEAR = "AnubarakBurrowCharge", "BarbarianAncientSpear"
FINAL = SPEAR+"InitialPersistentFinalSet"
OLD_APPLY, APPLY = SPEAR+"ApplyFollowThroughBehavior", "TalentBucketFollowThroughApplyBehavior"
CARRY, BUFF = "TalentBucketFollowThroughCarryBehavior", "TalentBucketFollowThrough"
ALIAS = {"BarbarianMasteryMysticalSpearAncientSpear": MYSTIC, "SonyaTalentNervesOfSteel": STEEL,
         "SonyaTalentIgnorePain": PAIN, "AnubarakMasteryHiveMasterCarrionSwarm": HIVE}
# The two restored positions and the contiguous later selections of the two actors.
CHOICES = {SONYA: [(7, FOLLOW), (10, WRATH), (13, MYSTIC), (16, STEEL), (20, PAIN)],
           ANUB: [(13, RAGE), (16, EPIC), (20, HIVE)]}
DELTA = {SONYA: (9, 3, 3, "BarbarianBattleRage", FOLLOW),
         ANUB: (11, 5, 1, "AnubarakMasteryUrticatingSpines", RAGE)}


def read_xml(archive):
    pinned(archive, *XML)
    with ZipFile(archive) as z:
        names = [name for name in z.namelist() if name.lower().endswith(".xml")]
        check(len(names) == len(set(names)) == 5518, "Unexpected XML inventory")
        absent = [name for name in names if OLD_APPLY.encode() in z.read(name)]
        check(absent == [DATA+"heroes/barbariandata/barbariandata.xml"], "Additional ability-specific definition")
        roots = {kind: ET.fromstring(z.read(DATA+key+".xml")) for kind, key in (
            (SONYA, "heroes/barbariandata/barbariandata"), (ANUB, "heroes/anubarakdata/anubarakdata"),
            ("talent", "talentdata"), ("behavior", "behaviordata"), ("effect", "effectdata"),
            ("valid", "validatordata"), ("hero", "herodata"))}
    return roots


def one(node, path):
    sites = node.findall(path)
    check(len(sites) == 1, "Missing or duplicate " + path)
    return sites[0]


def value(node, path, attr="value"):
    return one(node, path).attrib[attr]


def historical(path):
    heroes = {e["id"]: e for e in json.loads(pinned(path, *OLD))}
    prior = {}
    for who, purchases in CHOICES.items():
        for level, current in purchases:
            talent, = [e for e in heroes[who]["talents"][str(level)] if ALIAS.get(e["id"], e["id"]) == current]
            prior[current] = talent
        original = heroes[who]["talents"][str(purchases[0][0])]
        check(original[DELTA[who][2]-1]["id"] == purchases[0][1], "Different historical column")
    check(all(all(word in prior[t]["description"] for word in phrases) for t, phrases in {
        RAGE: ["23 (+0.04 per level)", "per second"], EPIC: ["impact area and damage", "85%"],
        HIVE: ["3 seconds", "153 (+0.04 per level)", "37 (+0.04 per level)"],
        FOLLOW: ["next Basic Attack", "6 seconds", "40%"], WRATH: ["40%", "50%", "15 seconds", "10 Fury"],
        MYSTIC: ["4 seconds", "even if you"], STEEL: ["30%", "5 seconds"], PAIN: ["75%", "4 seconds"]
    }.items()), "Historical effect description")
    check(all(prior[k]["cooldown"] == 60 for k in (STEEL, PAIN, WRATH)), "Original active cooldown")
    under, = [e for e in heroes[ANUB]["talents"]["4"] if e["id"] == UNDER]
    check("20%" in under["description"] and "2 seconds" in under["description"], "Underlying charge talent")
    for hero, name, cooldown, dmg in [(ANUB, CHARGE, 16, 107), (SONYA, SPEAR, 13, 173)]:
        skill, = [q for q in heroes[hero]["abilities"][hero] if q["id"] == name]
        check(skill["cooldown"] == cooldown and str(dmg)+" (+0.04 per level)" in skill["description"],
              "Historical base amount")
        if hero == ANUB:
            check(skill["manaCost"] == 65, "Charge energy")
        else:
            check("40 Fury" in skill["description"], "Spear resource")
    return prior


def names(roots, prior, texts):
    entries = pinned(texts, *TEXT).decode("utf-8-sig").splitlines()
    result = []
    for hero, buys in CHOICES.items():
        for level, key in buys:
            root = roots["talent" if key in (RAGE, FOLLOW) else hero]
            name = value(item(root, "CTalent", key), "Face")
            key_text = "Button/Name/"+name+"="
            label, = [v[len(key_text):].strip() for v in entries if v.startswith(key_text)]
            check(label == prior[key]["name"].strip(), "Different talent title")
            result.append(dict(hero=hero, level=level, source=prior[key]["id"], current=key, face=name))
    return result


def scaled(hero, entry, field):
    rows = [r for r in hero.findall("LevelScalingArray/Modifications") if
            value(r, "Entry") == entry and value(r, "Field") == field]
    check(len(rows) == 1 and value(rows[0], "Value") == "0.040000", "Missing level coefficient")

def follow_through(roots, galaxy):
    s, fx, behavior, validators = (roots[n] for n in (SONYA, "effect", "behavior", "valid"))
    check(value(item(roots["talent"], "CTalent", FOLLOW), "RankArray/BehaviorArray") == CARRY,
          "Not the carrier")
    gate = item(validators, "CValidatorUnitCompareBehaviorCount", "HasFollowThroughCarryBehavior")
    check(value(gate, "Behavior") == CARRY and value(gate, "WhichUnit", "Value") == "Source"
          and value(gate, "Value") == "1", "Carrier condition")
    apply = item(fx, "CEffectApplyBehavior", APPLY)
    check(value(apply, "Behavior") == BUFF and value(apply, "WhichUnit", "Value") == "Caster" and
          value(apply, "ValidatorArray") == gate.get("id"), "Wrong generic effect")
    buff = item(behavior, "CBehaviorBuff", BUFF)
    check(value(buff, "Duration") == "6" and
          value(buff, "Modification/DamageDealtFraction[@index='Basic']") == "0.4"
          and value(buff, "DamageResponse/Location") == "Attacker" and
          value(buff, "DamageResponse/Kind[@index='Ability']") == "0" and
          value(buff, "DamageResponse/Handled") == BUFF+"Set", "Follow Through duration or response")
    check([n.get("value") for n in item(fx, "CEffectSet", BUFF+"Set")] ==
          [BUFF+"ApplyCooldown", BUFF+"RemoveBehavior"] and
          value(item(fx, "CEffectRemoveBehavior", BUFF+"RemoveBehavior"), "BehaviorLink") == BUFF,
          "Must consume the buff")
    check(value(item(s, "CAbilEffectTarget", SPEAR), "Effect") == SPEAR+"InitialPersistent" and
          value(item(s, "CEffectCreatePersistent", SPEAR+"InitialPersistent"), "FinalEffect") == FINAL and
          [n.get("value") for n in item(s, "CEffectSet", FINAL).findall("EffectArray")] ==
          ["BarbarianFuryTraitApplyMoveSpeedBuff", OLD_APPLY] and
          sum(OLD_APPLY in n.attrib.values() for n in s.iter()) == 1, "Other spear terminal path")
    trigger = "libGDHL_gt_TalentFollowThrough"
    body = galaxy.split("bool "+trigger+"_Func (", 1)[1].split("void "+trigger+"_Init", 1)[0]
    reject = 'AbilityCommand("BarbarianAncientSpear", 0)) != AbilityCommandGetAbility(EventUnitAbility())'
    check(body.index("UnitHasBehavior2") < body.index(reject) < body.index("return false;", body.index(reject))
          < body.index('UnitBehaviorAdd(lv_hero, "TalentBucketFollowThrough", lv_hero, 1)') and
          'UnitHasBehavior2(EventUnit(), "'+CARRY+'")' in body and
          "TriggerAddEventUnitAbility("+trigger+", null, null, c_abilEffectStageFinish, false)" in galaxy and
          galaxy.count(trigger+"_Init();") == 1, "Check the separate spear exception")
    return dict(seconds=6, bonus="0.4", terminal=FINAL, unresolved_link=OLD_APPLY, substitute=APPLY,
                source_requires=CARRY, ordinary_trigger_excludes_spear=True)


def sonya(roots):
    s = roots[SONYA]
    base = item(s, "CAbilEffectTarget", SPEAR)
    check(value(base, "Cost/Cooldown", "TimeUse") == "13" and
          value(item(s, "CEffectDamage", SPEAR+"Damage"), "Amount") == "173" and
          value(item(s, "CEffectModifyUnit", SPEAR+"RegenFuryModifyUnit"), "VitalArray[@index='Energy']/Change")
          == "40", "Spear base changed")
    scaled(item(s, "CHero", SONYA), SPEAR+"Damage", "Amount")
    changed = item(s, "CEffectModifyUnit", SPEAR+"MysticalSpearTalentModifyCooldown")
    check(one(changed, "Cost").attrib == {"Abil": SPEAR+",Execute", "CooldownOperation": "Add",
          "CooldownTimeUse": "-5"} and len(one(item(s, "CTalent", MYSTIC), "AbilityModificationArray")) == 0,
          "Spear refund changed")
    check(value(item(s, "CValidatorPlayerTalent", "HasBarbarianMasteryMysticalSpearAncientSpear"), "Value")
          == MYSTIC, "Spear talent validator")
    for name in (STEEL, PAIN, "BarbarianWrathoftheBerserker"):
        check(value(item(s, "CAbilEffectInstant", name), "Cost/Cooldown", "TimeUse") == "60", "Active cooldown")
    for name in (STEEL, PAIN):
        talent = item(s, "CTalent", name)
        check(value(talent, "Abil") == name and value(talent, "Active") == "1", "Active talent")
    nerves, ignore = [item(s, "CBehaviorBuff", k) for k in (STEEL, PAIN)]
    check(value(nerves, "Duration") == "3" and value(nerves,
          "DamageResponse/ModifyLimitVitalMaxFractionArray[@index='Life']") == "0.25" and
          value(ignore, "Duration") == "4" and value(ignore, "ArmorModification/AllArmorBonus") == "60",
          "Shield or armor")
    wrath = item(s, "CBehaviorBuff", "BarbarianWrathoftheBerserkerBase")
    check(value(wrath, "Duration") == "15" and all(value(wrath,
          f"Modification/DamageDealtFraction[@index='{kind}']") == "0.4" for kind in ("Basic", "Ability")),
          "Wrath multiplier or duration")
    return dict(spear=dict(amount=173, fury=40, base_cooldown=13, miss_refund=5, intended_talent_cooldown=9),
                shield=dict(seconds=[3, 5], maximum_life_percent=[25, 30]), armor=dict(seconds=4, values=[60, 75]),
                wrath=dict(seconds=15, bonus="0.4", disables_verified=False))


def burning_rage(roots):
    check(value(item(roots["talent"], "CTalent", RAGE), "RankArray/BehaviorArray") == "TalentBucketBurningRage",
          "Burning Rage talent")
    burn = item(roots["behavior"], "CBehaviorBuff", "TalentBucketBurningRage")
    check(value(burn, "Period") == "1" and value(burn, "PeriodicEffect") == "BurningRageSearch", "Period")
    fx = roots["effect"]
    search = item(fx, "CEffectEnumArea", "BurningRageSearch")
    check(value(search, "AreaArray", "Effect") == "TalentBurningRageimpactSet" and
          "BurningRageDamage1" in [e.get("value") for e in item(fx, "CEffectSet", "TalentBurningRageimpactSet")]
          and value(item(fx, "CEffectDamage", "BurningRageDamage1"), "Amount") == "23", "Periodic amount")
    default, = [h for h in roots["hero"].findall("CHero[@default='1']") if
                any(t.get("value") == "BurningRageDamage1" for t in h.iter("Entry"))]
    scaled(default, "BurningRageDamage1", "Amount")
    return dict(period=1, base_damage=23, per_level="0.04", stock_radius=value(search, "AreaArray/Radius"),
                historical_radius_verified=False)

def anubarak(roots):
    a = roots[ANUB]
    charge = item(a, "CAbilEffectTarget", CHARGE)
    check(value(charge, "Cost/Vital[@index='Energy']") == "65" and
          value(charge, "Cost/Cooldown", "TimeUse") == "14", "Charge expense")
    for talent in (UNDER, EPIC):
        gate = item(a, "CValidatorPlayerTalent", "AnubarakHas"+talent)
        check(value(gate, "WhichPlayer", "Value") == "Caster" and value(gate, "Find") == "1"
              and value(gate, "Value") == talent, "Other charge condition")
    damage = item(a, "CEffectDamage", CHARGE+"Damage")
    check(value(damage, "Amount") == "91" and one(damage, "MultiplicativeModifierArray").attrib ==
          {"index": "Underking", "Validator": "AnubarakHas"+UNDER, "Modifier": "1"}, "Charge damage source")
    check(len(one(item(a, "CTalent", UNDER), "AbilityModificationArray")) == 4, "Underking modifiers")
    entries = item(a, "CTalent", EPIC).findall("AbilityModificationArray/Modifications")
    check([(value(e, "Entry"), value(e, "Field"), value(e, "Value")) for e in entries] == [
        (CHARGE+"ImpactSearch", "AreaArray[0].Radius", "1.600000"),
        (CHARGE+"EpicenterModifyCooldown", "Chance", "1.000000"),
        (CHARGE+"CursorSplat", "Scale", "0.600000")], "Epicenter effects")
    refund = item(a, "CEffectModifyUnit", CHARGE+"EpicenterModifyCooldown")
    check(value(refund, "Chance") == "0" and value(refund, "Cost", "CooldownTimeUse") == "-1",
          "Unexpected per-hero refund")
    check(value(item(a, "CBehaviorBuff", CHARGE+"KnockUp"), "FinalEffect") == CHARGE+"ApplySlowBehavior" and
          value(item(a, "CEffectApplyBehavior", CHARGE+"ApplySlowBehavior"), "Behavior") == CHARGE+"Slow" and
          value(item(a, "CBehaviorBuff", CHARGE+"Slow"), "Modification/UnifiedMoveSpeedFactor") == "-0.25",
          "Slow path")
    check(value(item(a, "CBehaviorBuff", HIVE), "Period") == "3" and
          value(item(a, "CEffectDamage", "AnubarakLocustSwarmMasteryDamage"), "Amount") == "165" and
          value(item(a, "CEffectCreateHealer", "AnubarakLocustSwarmMasteryCreateHealer"), "RechargeVitalRate")
          == "80", "Hive Master")
    for entry, field in ((CHARGE+"Damage", "Amount"), ("AnubarakLocustSwarmMasteryDamage", "Amount"),
                         ("AnubarakLocustSwarmMasteryCreateHealer", "RechargeVitalRate")):
        scaled(item(a, "CHero", ANUB), entry, field)
    return dict(base_damage=[91, 107], base_cooldown=[14, 16], energy=65, underking_cooldown=14,
                epicenter_multiplier="1.85", per_hit_refund_removed=True, post_knockup_slow_removed=True,
                hive=dict(period=3, damage=[165, 153], heal=[80, 37]))


def inspect(roster, archive, texts, script):
    roots = read_xml(archive)
    prior = historical(roster)
    galaxy = pinned(script, *HELPER).decode("utf-8-sig")
    return dict(format="ten-two-hero-comparison-v1", original=OLD[1], xml=XML[1], texts=TEXT[1],
                game_data_helper=HELPER[1], choices=names(roots, prior, texts), follow=follow_through(roots, galaxy),
                burning=burning_rage(roots), sonya=sonya(roots), anubarak=anubarak(roots),
                data_matches_only=True, simulation_verified=False, native_playback_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("roster", "archive", "texts", "script"):
        cli.add_argument(name, type=Path)
    print(json.dumps(inspect(**vars(cli.parse_args())), sort_keys=True, indent=2))
