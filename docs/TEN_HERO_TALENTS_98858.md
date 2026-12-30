# TEN choices for Sonya and Anub'arak at 98858

[Input changes](../observations/ten-hero-talents-98858.json) · [Recorder](../observations/recorder-ten-hero-98858.json) · [Independent audit](../observations/audit-ten-hero-talents-98858.json) · [Map](TEN_HERO_MAP_98858.md)

Eight more of the 70 recorded talent purchases have current event 110 records and a separate matching tracker award one loop later. All 41 earlier pairs are unchanged. The two heroes now have all seven choices each. The 49-pair stream is conditional on the [two-hero map](TEN_HERO_MAP_98858.md), the source level timeline and availability of the conventional talent tiers. The 21 open selections stay absent. The awards are a sparse tracker subset and have not been added to the contiguous opening tracker.

| Source ordinal | Loop | Current talent | Index change | Tier, column | Stock samples of that tier, column and index |
| ---: | ---: | --- | ---: | ---: | ---: |
| 23457 | 4307 | GenericTalentFollowThrough | 10 → 9 | 3, 3 | 5 |
| 36521 | 6458 | BarbarianHeroicAbilityWrathoftheBerserker | 13 → 11 | 4, 2 | 9 |
| 50051 | 8677 | BarbarianMysticalSpear | 16 → 12 | 5, 1 | 5 |
| 55188 | 9446 | GenericTalentBurningRage | 14 → 11 | 5, 1 | 279 |
| 65350 | 11478 | AnubarakMasteryEpicenterBurrowCharge | 18 → 14 | 6, 1 | 211 |
| 67563 | 11940 | BarbarianNervesOfSteel | 21 → 17 | 6, 3 | 27 |
| 81111 | 14776 | AnubarakLocustSwarmHiveMaster | 22 → 17 | 7, 1 | 139 |
| 83327 | 15241 | BarbarianIgnorePain | 25 → 21 | 7, 4 | 3 |

## Evidence and bounds

The [projection](../ten_hero_talents_98858.py) removes every selection index from the historical game events, reconstructs the original stream from the 70 recorded awards and the historical data, and requires exact bytes. It compares the effective catalog before and after the map change. Each admitted selection must pass the recovered [purchase checks](TALENT_SELECTOR_GATE_98858.md) for level, tier and prior state. The eight additions each have a matching tier, column and index among [5,267 stock selections](TALENT_FOURTH_98858.md). Counts include other heroes.

The [independent pass](../audit_ten_hero_talents_98858.py) uses 447 purchases in seven pinned recordings and the effective tree order to project the same 49 selections and 49 tracker awards. It requires the same coordinates and checks earlier tiers and prerequisites. Of the eight additions, only Epicenter has the exact hero, index, tier, column and talent in these seven controls. No reference data replaces a TEN user, timestamp or award.

Scanning the source in purchase order, the first gaps are four unavailable names and one wrong tier, which block another 16 selections. Checking every missing selection individually gives 13 unavailable identifiers after the limited aliases, two moved tiers and six otherwise available selections held back by an earlier tier. A displayed name alone cannot establish that the effect is equivalent.

The new sparse projection contains 86,532 physical events for 101,931 inputs. The recorder form contains 80,863 events. Of 104,257 recorded inputs, 95,865 have a physical destination, 6,067 need no new target, 258 have no target object and 2,067 remain open. Both archives preserve the previous input bytes on reversal. The earliest gap remains sound event 46 at ordinal 33, loop 68. All 308 source sync records are retained and zero target values are established. Native playback remains unverified.

## Reproduction

Use a fresh private GROUP folder, the [map inputs and readers](TEN_HERO_MAP_98858.md), the prior [gate projection and recorder](GATE_ORDER_98858.md), and the seven recordings identified by the digest table in [the earlier extension audit](../audit_talent_extension_98858.py). ALL_HEROES is the extracted roster with members.json. GROUP contains the projection, all 49 pairs, the eight additions separately and the receipt. Keep all private data local.

```text
python ten_hero_talents_98858.py TEN ROSTER PARENT NEW_MAP MANIFEST SELECTED observations PRIOR_PROJECTION GROUP
python recorder_form_98858.py TEN GROUP/projection.private.zip --rules observations/recorder-rules-98858.json --private-output NEW_RECORDER
python audit_ten_hero_talents_98858.py TEN ROSTER NEW_MAP MANIFEST SELECTED ALL_HEROES observations PRIOR_PROJECTION GROUP PRIOR_RECORDER NEW_RECORDER SEVEN_RECORDINGS
python -m unittest test_ten_hero_talents_98858 test_talent_extension_98858 test_recorder_form_98858 test_sparse_closure_census_98858 test_gate_order_98858 test_check_talent_selector_path_98858 test_talent_selector_gate_98858 test_source_talent_path_41810
```
