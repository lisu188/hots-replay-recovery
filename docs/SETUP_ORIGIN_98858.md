# What the projected TEN setup preserves

The comparison walks every scalar and array length in the original build-41810 setup and the 98858 projection. Across both structures, 1,253 values match exactly. Of the 17 concrete changes, one is the known custom map handle and 16 are the per-slot allowed-control bit masks. The separate mod checksum is unresolved. Testing all 32 individual bits and the all-ones value changed only the decoded checksum field.

All 16 masks preserve the first ten bits of the original 255-bit value in protocol order. Ten slots use 1023 and six use 28. Each of the 17 physical 98858 control recordings has the same 16 masks in the same order. Of 80 removed occurrences, 16 are lengths of three-element artifact arrays, 48 are their zero values and 16 are lengths of empty license lists. These values remain accessible in the preserved original replay.

The newer schema contributes 163 occurrences. Of those, 162 encode an empty or zero value in the projection. The remaining one is matchmaking ID 50001. The historical recording sets the matchmaking flag but predates its numeric ID. These 17 tournament recordings all have matchmaking disabled and the ID absent. Separate evidence is needed to qualify that value for TEN. The published receipt contains field names, counts and recording hashes. [Field comparison](../observations/setup-origin-98858.json)

Run `python setup_origin_98858.py ORIGINAL CUSTOM_SETUP_PARTS NEW_JSON CURRENT_CONTROLS...` with the 17 pinned current recordings.

## Wider comparison: 83 recordings and three Quick Matches

[Script](../setup_cohort_98858.py) · [Receipt](../observations/setup-cohort-98858.json)

The 83 current recordings use 11 ordered resource lists. Each list comes with exactly one pair of checksums, and no two lists share a pair. No recording uses the adapted map's list of five resources, so its mod checksum remains unknown.

Of the 39 setup fields that do not depend on the match or the map, 34 have TEN's projected value in every one of these recordings. The other five differ:

| Field | Projected value | Current recordings | Quick Matches on 75589, 95301 and 98285 |
| --- | --- | --- | --- |
| Matchmaking, competitive, duplicate heroes allowed | true, as in 2016 | false | true |
| Matchmaking number | 50001, absent in 2016 | empty | 50001 |
| Colour mask of the ten player slots | one per team, as in 2016 | one per slot | one per slot |

All 83 recordings are tournament games. TEN is a Quick Match: its attributes `Amm`, `stan` and `fcfs` equal those of the three Quick Matches. That supports the first four values. The colour masks are recorded data, and the projection keeps them. No current example shows how the client treats one mask per team. The converted replay R5 carried the same masks on 98285, and the client [drew the map](../observations/r5-desync-2026-09-29.json) before it stopped.

```text
python setup_cohort_98858.py TEN SETUP_PARTS INDEX_OF_83 INDEX_OF_QUICK_MATCHES observations --output NEW_JSON
python -m unittest test_setup_cohort_98858
```
