"""Separate a conditional cloak from the unit identity used in the replay."""
from copy import deepcopy
import unittest
from xml.etree import ElementTree as ET

from audit_nova_decoys_98858 import translate_operand
from nova_decoy_controls_98858 import catalog, correlate
from nova_decoy_inputs_98858 import check_cast

NOVA = """<Catalog>
<CAbilEffectTarget id="NovaHoloDecoy"><Effect value="NovaHoloDecoyInitialSet"/></CAbilEffectTarget>
<CAbilEffectInstant id="NovaGhostProtocol"><Effect value="NovaGhostProtocolSet"/></CAbilEffectInstant>
<CEffectSet id="NovaGhostProtocolSet"><EffectArray value="NovaHoloDecoyInitialSet"/></CEffectSet>
<CEffectSet id="NovaHoloDecoyInitialSet">
 <EffectArray value="DestroyPingUnit"/><EffectArray value="NovaHoloCloneCreateUnit"/>
 <EffectArray value="NovaOneintheChamberApplyBehavior"/><TargetLocationType value="Point"/>
</CEffectSet>
<CEffectCreateUnit id="NovaHoloCloneCreateUnit">
 <WhichLocation Value="TargetPoint"/><SpawnUnit value="NovaHoloClone"/><SpawnEffect value="HoloCloneSpawnSet"/>
</CEffectCreateUnit>
<CEffectSet id="HoloCloneSpawnSet">
 <EffectArray value="NovaCloneVitalAliasAddTrackedUnit"/><EffectArray value="HoloCloneTimedLifeApplyBehavior"/>
 <EffectArray value="NovaHoloCloneRemovePersistentCloak"/><EffectArray value="HoloDecoyApplyActiveBehavior"/>
 <EffectArray value="HoloCloneNormalSoundController"/>
</CEffectSet>
<CEffectApplyBehavior id="HoloCloneTimedLifeApplyBehavior"><Behavior value="NovaHoloDecoyTimedLife"/></CEffectApplyBehavior>
<CBehaviorBuff id="NovaHoloDecoyTimedLife"><Duration value="5"/><FinalEffect value="HoloCloneExpireSet"/></CBehaviorBuff>
<CUnit id="NovaHoloClone"><BehaviorArray Link="NovaPermanentCloak"/></CUnit>
<CEffectRemoveBehavior id="NovaHoloCloneRemovePersistentCloak">
 <BehaviorLink value="NovaPermanentCloak"/><ValidatorArray value="SourceIsNotCloaked"/>
</CEffectRemoveBehavior>
<CTalent id="NovaNewRemoteDelivery"><AbilityModificationArray>
 <Modifications><Entry value="NovaHoloDecoy"/><Field value="Range[0]"/></Modifications>
 <Modifications><Entry value="NovaHoloDecoyRangeSplat"/><Field value="Scale"/></Modifications>
 <Modifications><Entry value="NovaHoloClone"/><Field value="Sight"/></Modifications>
</AbilityModificationArray></CTalent>
</Catalog>"""
FILTERS = """<Catalog><CValidatorUnitFilters id="SourceIsNotCloaked">
 <WhichUnit Value="Source"/><Filters value="-;Cloaked"/>
</CValidatorUnitFilters></Catalog>"""


class DecoyTests(unittest.TestCase):
    def test_spawn_uses_one_unit(self):
        proof = catalog(ET.fromstring(NOVA), ET.fromstring(FILTERS))
        self.assertEqual(proof["created"], "NovaHoloClone")
        self.assertFalse(proof["actual_cloak_verified"])
        for bad in (NOVA.replace('SpawnUnit value="NovaHoloClone"', 'SpawnUnit value="NovaHoloCloneCloaked"'),
                    NOVA.replace("TargetPoint", "CasterPoint"), NOVA.replace("Sight", "Duration"),
                    NOVA.replace('Link="NovaPermanentCloak"', 'Link="Missing"'),
                    NOVA.replace('value="5"', 'value="6"'),
                    NOVA.replace("</Catalog>", '<CUnit id="NovaHoloCloneCloaked"/></Catalog>')):
            with self.assertRaises(ValueError):
                catalog(ET.fromstring(bad), ET.fromstring(FILTERS))

    def test_source_controls_removal(self):
        for bad in (FILTERS.replace('"Source"', '"Target"'), FILTERS.replace('"-;Cloaked"', '"Cloaked"')):
            with self.assertRaises(ValueError):
                catalog(ET.fromstring(NOVA), ET.fromstring(bad))

    def test_require_exact_time_point_and_owner(self):
        key = (3, 70, 5, 6)
        self.assertEqual(correlate({41: key}, {(4, 2): key}, set()), {(4, 2): 41})
        for i in range(4):
            other = key[:i] + (key[i]+1,) + key[i+1:]
            self.assertFalse(correlate({41: key}, {(4, 2): other}, set()))

    def test_no_ties_or_second_ability(self):
        key = (3, 70, 5, 6)
        self.assertFalse(correlate({1: key, 2: key}, {3: key}, set()))
        self.assertFalse(correlate({1: key}, {3: key, 4: key}, set()))
        self.assertFalse(correlate({1: key}, {3: key}, {(3, 70)}))

    def test_order_must_already_be_present(self):
        source = dict(_eventid=27, _gameloop=18, _userid={"m_userId": 2}, m_sequence=6,
                      m_abil={"m_abilLink": 244}, m_data={"TargetPoint": dict(x=55, y=12, z=78)})
        dest = deepcopy(dict(source, m_abil={"m_abilLink": 521}, m_vector=None))
        case = dict(source=[source], mapping=[0], rows=[dest])
        check_cast(case, 0)
        for bad in (dict(dest, _gameloop=20), dict(dest, m_sequence=7), dict(dest, m_abil={"m_abilLink": 520}),
                    dict(dest, m_data={"TargetPoint": dict(x=55, y=12, z=79)})):
            with self.assertRaises(ValueError):
                check_cast(dict(case, rows=[bad]), 0)
        with self.assertRaises(ValueError):
            check_cast(dict(case, mapping=[None]), 0)

    def test_keep_generation_and_exact_position(self):
        old = dict(m_tag=20*262144+15, m_snapshotUnitLink=207, m_targetUnitFlags=111, m_timer=0,
                   m_snapshotControlPlayerId=5, m_snapshotUpkeepPlayerId=5, m_snapshotPoint=dict(x=1, y=9, z=12))
        life = {(20, 15): (7, 88)}
        for t in (8, 87):
            self.assertEqual(translate_operand(old, t, life), dict(old, m_tag=20*4194304+15, m_snapshotUnitLink=743))
        for t in (6, 7, 88, 89):
            with self.assertRaises(ValueError):
                translate_operand(old, t, life)
        for field in old.keys()-{"m_snapshotPoint"}:
            with self.assertRaises(ValueError):
                translate_operand(dict(old, **{field: old[field]+1}), 30, life)


if __name__ == "__main__":
    unittest.main()
