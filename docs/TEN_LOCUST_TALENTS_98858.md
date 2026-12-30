# TEN's Locust Brood and Locust Nest selections at 98858

[Input changes](../observations/ten-locust-talents-98858.json) · [Recorder](../observations/recorder-ten-locust-98858.json) · [Independent audit](../observations/audit-ten-locust-talents-98858.json) · [Map and timing](TEN_LOCUST_MAP_98858.md)

Two original commands and the corresponding TalentChosen awards one loop later complete Abathur's tree on the [locust variant](TEN_LOCUST_MAP_98858.md). The [projection](../ten_locust_talents_98858.py) retains all 49 [earlier selections](TEN_HERO_TALENTS_98858.md). All 51 are conditional on the variant, historical level progression and enabled talent tiers. The 19 withheld purchases comprise 12 missing talents, two on a different tier and five blocked by earlier gaps.

| Ordinal | Input loop | Tier, column | Talent ID on the map | Index change | Coordinate samples | Also exact index |
| ---: | ---: | ---: | --- | ---: | ---: | ---: |
| 67599 | 11946 | 6, 3 | AbathurCombatStyleLocustBrood | 20 → 18 | 254 | 0 |
| 85330 | 15709 | 7, 4 | AbathurMasteryLocustMaster | 25 → 23 | 99 | 3 |

Index 18 comes from the effective tree on this map and the reconstructed [selector logic](TALENT_SELECTOR_GATE_98858.md). No purchase in the [5,267-choice reference](TALENT_FOURTH_98858.md) uses that exact combination of tier, column and index. Samples include other heroes. The two positions have stock witnesses. Neither a name match nor a coordinate proves the old ability effects executed in the target game.

The [separate check](../audit_ten_locust_talents_98858.py) uses 447 selections across seven reference recordings, reprojects by tree order and tests the actual paired streams. It reverses the two added frames, recovering all 1,278,384 earlier input bytes and 1,123,263 earlier recorder bytes. All 397 release adjustments are unchanged. The sparse variant holds 86,534 frames for 101,933 inputs. Its separate recorder form holds 80,865 frames. Of 104,257 source inputs, 95,867 map to records, 6,067 need no new target, 258 have no target object and 2,065 are open. Event 46 at ordinal 33, loop 68 remains the first gap. The awards are separate sparse data. All 308 source sync records remain intact. Zero target values are established. Native playback remains unverified.

## Offline reproduction

Use the 41810 roster, the [map and catalog inputs](TEN_LOCUST_MAP_98858.md), the prior 49-choice folder GROUP49 and recorder RECORDER49, the extracted ALL_HEROES roster and the seven recordings pinned by [the reference audit](../audit_talent_extension_98858.py). Write GROUP51 and RECORDER51 to fresh private locations.

```text
python ten_locust_talents_98858.py TEN ROSTER HERO_MAP LOCUST_MAP MANIFEST SELECTED GROUP49 observations GROUP51
python recorder_form_98858.py TEN GROUP51/projection.private.zip --rules observations/recorder-rules-98858.json --private-output RECORDER51
python audit_ten_locust_talents_98858.py TEN ROSTER LOCUST_MAP MANIFEST SELECTED ALL_HEROES observations GROUP49/projection.private.zip GROUP51 RECORDER49 RECORDER51 SEVEN_RECORDINGS
python -B -m unittest test_ten_locust_talents_98858 test_ten_hero_talents_98858 test_talent_extension_98858 test_recorder_form_98858 test_sparse_closure_census_98858 test_gate_order_98858 test_check_talent_selector_path_98858 test_talent_selector_gate_98858 test_source_talent_path_41810
```
