# 58 selections and paired awards in TEN at 98858

[Input changes](../observations/ten-kael-talents-98858.json) · [Recorder](../observations/recorder-ten-kael-98858.json) · [Independent audit](../observations/audit-ten-kael-talents-98858.json) · [Map](TEN_KAEL_MAP_98858.md)

Seven additions complete both Kael'thas paths. The first player can select Gravity Crush and Arcane Power, the second keeps Burned Flesh and Master of Flames, and both can select the old Sun King's Fury. Each selection retains its original index on this particular [derivative](TEN_KAEL_MAP_98858.md). The [trace](../observations/ten-kael-trace-98858.json) checks the award names and records four later Arcane Power attempts. The remaining twelve choices belong to Brightwing and Tyrande. Each has five absent talents and one heroic blocked by an earlier tier.

The [converter](../ten_talent_steps_98858.py) retains all [51 earlier pairs](TEN_LOCUST_TALENTS_98858.md). It checks the source player, time and selector, the effective tree on the [new map](TEN_KAEL_MAP_98858.md) and each award one tick after its command. This assumes the recorded level progression and enabled tiers. 12 selections remain open.

| Ordinal | Input loop | Tier, column | Talent ID on the map | Index change | Coordinate and index | Exact pick |
| ---: | ---: | ---: | --- | ---: | ---: | --- |
| 25892 | 4692 | 3, 2 | KaelthasGravityCrush | 7 → 7 | 242 | no |
| 40645 | 7071 | 4, 2 | KaelthasHeroicAbilityPyroblast | 10 → 10 | 370 | no |
| 55612 | 9640 | 5, 3 | KaelthasLivingBombFissionBomb | 13 → 13 | 263 | yes |
| 65471 | 11539 | 6, 2 | KaelthasLivingBombSunKingsFury | 15 → 15 | 236 | no |
| 67525 | 11930 | 6, 2 | KaelthasLivingBombSunKingsFury | 15 → 15 | 236 | no |
| 83965 | 15394 | 7, 3 | KaelthasMasterOfFlames | 19 → 19 | 87 | no |
| 84674 | 15548 | 7, 4 | GenericArcanePower | 20 → 20 | 91 | no |

The coordinate and index count uses the [5,267-choice sample](TALENT_FOURTH_98858.md) and can include other heroes. Exact pick means that [the reference set](../audit_talent_extension_98858.py) contains the same hero, talent and position. The [separate check](../audit_ten_talent_steps_98858.py) rebuilds the choices by tree order using 447 selections across 7 reference recordings. Undoing this step recovers all 1,278,398 earlier sparse input bytes and 1,123,277 recorder bytes. All 397 prior release adjustments remain unchanged.

The sparse projection holds 86,541 frames for 101,940 inputs. Its recorder form holds 80,872 frames. Of 104,257 input records, 95,874 map to records, 6,067 need no new target, 258 have no target object and 2,058 are open. Event 46 at ordinal 33, loop 68 remains the first gap. The awards remain separate from the rest of the tracker stream. The original 308 sync records are intact. No target synchronization value, effect execution or native playback is verified.

## Offline reproduction

Use the original TEN, its 41810 roster, the [map and catalog inputs](TEN_KAEL_MAP_98858.md), the prior pair directory GROUP51, the corresponding RECORDER51, the extracted ALL_HEROES roster and the seven pinned reference recordings. Choose private destinations for GROUP58 and RECORDER58.

```text
python ten_talent_steps_98858.py kael TEN ROSTER LOCUST_MAP KAEL_MAP MANIFEST SELECTED GROUP51 observations GROUP58
python recorder_form_98858.py TEN GROUP58/projection.private.zip --rules observations/recorder-rules-98858.json --private-output RECORDER58
python audit_ten_talent_steps_98858.py kael TEN ROSTER KAEL_MAP MANIFEST SELECTED ALL_HEROES observations GROUP51/projection.private.zip GROUP58 RECORDER51 RECORDER58 SEVEN_RECORDINGS
python -B -m unittest test_ten_talent_steps_98858 test_ten_locust_talents_98858 test_ten_hero_talents_98858 test_talent_extension_98858 test_recorder_form_98858 test_sparse_closure_census_98858 test_gate_order_98858 test_check_talent_selector_path_98858 test_talent_selector_gate_98858 test_source_talent_path_41810
```
