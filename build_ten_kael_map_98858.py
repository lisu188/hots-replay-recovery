"""Build the separate two-Kael'thas 98858 TEN catalog variant from the locust map."""
from argparse import ArgumentParser
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from audit_ten_locust_map_98858 import CANDIDATE
from build_ten_hero_map_98858 import ABILITY, BEHAVIOR, EFFECT, FOLDER, HERO, TALENT, append
from build_ten_locust_map_98858 import UNIT, checked_report, produce
from literal_inputs_98785 import check
from ten_kael_data_98858 import (APPLY, BOMB, BONUS, CAN_MARK, CRUSH, EMPOWERED, FURY, LAPSE, LIVING,
                                 MARK, NORMAL, OWN, PASSIVE, POWER, PYRO, REFUND, SLOTS, VICTIM, WEAPON, inspect)

VALIDATOR = FOLDER+"ValidatorData.xml"
TERMS = (2184, "70ea4515c73bdf550b14d75de0831b57ab5750fe13397337703a85f6a6be7b89")
TRACE = (3285, "99a8b886742d64f4ed29381d173f7787b168f8853e617c70575a5fb575afda0c")


def field(parent, name, value, **attrs):
    return ET.SubElement(parent, name, value=str(value), **attrs)


def hero_changes():
    hero = ET.Element("CHero", id="Kaelthas")
    for slot, (tier, column, _, selected) in SLOTS.items():
        ET.SubElement(hero, "TalentTreeArray", index=str(slot), Talent=selected, Tier=str(tier), Column=str(column))
    for index, ability, effect in ((6, BOMB, BONUS), (7, "KaelthasFlamestrike", EMPOWERED)):
        scale = ET.SubElement(hero, "LevelScalingArray", index=str(index), Ability=ability)
        mod = ET.SubElement(scale, "Modifications")
        for key, value in (("Catalog", "Effect"), ("Entry", effect), ("Field", "Amount"), ("Value", "0.040000"),
                           ("AffectedByAbilityPower", "1"), ("AffectedByOverdrive", "1")):
            field(mod, key, value)
    unit = ET.Element("CUnit", id="HeroKaelthas")
    for key, v in (("LifeStart", 1465), ("LifeMax", 1465), ("LifeRegenRate", "3.0507")):
        field(unit, key, v)
    ability = ET.Element("CAbilEffectTarget", id=LAPSE)
    pay = ET.SubElement(ability, "Cost")
    field(pay, "Vital", 85, index="Energy")
    ET.SubElement(pay, "Cooldown", TimeUse="13")
    return hero, unit, ability


def mark():
    talent = ET.Element("CTalent", id=CRUSH)
    # Use the existing Gravity Lapse face for this private reconstruction.
    field(talent, "Face", LAPSE)
    field(talent, "Abil", LAPSE)
    ET.SubElement(talent, "AbilityModificationArray")
    has = ET.Element("CValidatorPlayerTalent", id=CAN_MARK)
    ET.SubElement(has, "WhichPlayer", Value="Caster")
    field(has, "Find", 1)
    field(has, "Value", CRUSH)
    status = ET.Element("CBehaviorBuff", id=MARK)
    field(status, "Duration", 4)
    apply = ET.Element("CEffectApplyBehavior", id=APPLY)
    field(apply, "ValidatorArray", CAN_MARK)
    field(apply, "Behavior", MARK)
    impact = ET.Element("CEffectSet", id=LAPSE+"ImpactTalentSet")
    field(impact, "EffectArray", APPLY, index="2")
    check_owner = ET.Element("CValidatorUnitCompareBehaviorCount", id=VICTIM)
    field(check_owner, "Value", 1)
    field(check_owner, "Behavior", MARK)
    ET.SubElement(check_owner, "RequireOriginPlayer", Value="Caster")
    return talent, status, [has, check_owner], [apply, impact]


def effects():
    refund = ET.Element("CEffectCreateHealer", id=REFUND)
    field(refund, "RechargeVitalRate", 85)
    q = ET.Element("CEffectSet", id="KaelthasFlamestrikeVerdantSpheresImpactSet")
    field(q, "EffectArray", EMPOWERED, index="1")
    attack = ET.Element("CEffectSet", id="KaelthasWeaponPostImpactSet")
    field(attack, "EffectArray", BONUS, index="0")
    rows = [refund, q, attack]
    for name in (NORMAL, EMPOWERED, *LIVING, *PYRO, WEAPON, BONUS):
        effect = ET.Element("CEffectDamage", id=name)
        if name in (EMPOWERED, BONUS):
            # The two added damage effects are explicit hypotheses, with normal 4% scaling.
            effect.set("parent", "StormSpell")
            if name == BONUS:
                field(effect, "ValidatorArray", PASSIVE)
                field(effect, "ValidatorArray", OWN)
                field(effect, "SourceButtonFace", FURY)
                field(effect, "Amount", 190)
            else:
                field(effect, "Amount", "320.4")
        elif name == NORMAL:
            field(effect, "Amount", 213)
        elif name in LIVING:
            side, _, amount = LIVING[name]
            field(effect, "Amount", amount)
            ET.SubElement(effect, "MultiplicativeModifierArray", index=side+"HasSunKingsDebuff", removed="1")
        ET.SubElement(effect, "MultiplicativeModifierArray", index=MARK, Validator=VICTIM, Modifier="0.25")
        rows.append(effect)
    # The Phoenix owner chose Burned Flesh. The one Crush owner chose Pyroblast.
    for name, amount in (("MissileDamage", 78), ("WeaponDamage", 78), ("WeaponSplashDamage", 39)):
        hit = ET.Element("CEffectDamage", id="KaelthasPhoenix"+name)
        field(hit, "Amount", amount)
        rows.append(hit)
    return rows


def patches(files):
    hero, unit, ability = hero_changes()
    talent, status, conditions, triggers = mark()
    return {f: append(files[f], rows) for f, rows in ((HERO, [hero]), (UNIT, [unit]), (ABILITY, [ability]),
            (TALENT, [talent]), (BEHAVIOR, [status]), (VALIDATOR, conditions), (EFFECT, triggers+effects()))}


def build(parent, roster, archive, texts, data, trace, output, stormlib):
    check(checked_report(data, TERMS) == inspect(roster, archive, texts), "Changed retail comparison")
    study = checked_report(trace, TRACE)
    chosen = {(r["player"], r["level"]): r["talent"] for r in study["choices"]}
    check(len(chosen) == 14 and all(chosen[p, 16] == FURY for p in (4, 7)) and
          chosen[4, 7] == CRUSH and chosen[4, 10] == "KaelthasHeroicAbilityPyroblast" and
          chosen[4, 20] == POWER and chosen[7, 7] == "KaelthasFlamestrikeBurnedFlesh" and
          chosen[7, 10] == "KaelthasHeroicAbilityPhoenix" and study["recorder_frames_checked"] == 4,
          "Different source selections")
    result = produce(parent, CANDIDATE, output, stormlib, patches)
    return dict(result, format="ten-kael-map-v1", source_trace=TRACE[1], catalog_evidence=TERMS[1],
                new_catalog_ids=[CRUSH, MARK, CAN_MARK, VICTIM, APPLY, EMPOWERED, BONUS], changed_talent_positions=3,
                new_ability_or_unit_ids=0, gravity_effects=9, bonus_damage_type_verified=False,
                proc_order_verified=False, outcome_verified=False)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("parent", "roster", "archive", "texts", "data", "trace", "output", "stormlib"):
        cli.add_argument(name, type=Path)
    print(json.dumps(build(**vars(cli.parse_args())), indent=2, sort_keys=True))
