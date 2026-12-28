# Historical attempts aimed at lane units

The [order receipt](../observations/lane-targets-98858.json) adds **202 orders** to the 27,268-input baseline. The [field receipt](../observations/lane-fields-98858.json) adds **1,858 detached targets**. A field supplies no evidence that the game accepted its command or that a sequence was active.

| Historical unit | Type link change | Orders | Detached targets |
| --- | --- | ---: | ---: |
| Footman | 421 → 201 | 78 | 596 |
| Ranged minion | 594 → 335 | 74 | 782 |
| Wizard | 420 → 200 | 26 | 232 |
| Catapult | 378 → 159 | 0 | 3 |
| Captured knight | 562 → 318 | 12 | 123 |
| Captured mage | 529 → 292 | 5 | 58 |
| Captured giant | 558 → 314 | 7 | 64 |

## Checks

* Use the [wave forecast](../observations/soldier-schedule-98858.json) and [capture model](../observations/laner-births-98858.json) for the historical births. Exclude all 42 first-wave soldiers and eight later displaced spawns. The original controller and upkeep must agree with the enemy team and describe a living generation that predates the request. Require agreement across all reports in the same loop and exact agreement with two independent terrain readers.
* All seven type links have [current examples](MOBILE_TARGET_CONTROLS_98858.md) for ordinary implicit orders, attacks and updates on Dragon Shire. Carry the original tag components into the 22-bit recycle layout. The allocator and subsequent movement remain unverified. Keep XYZ unchanged.
* The original single-hero selection must already be projected and the issuer must control that living hero. Use the same user's established mapping for that ability and flag combination. Of the 202 orders, 92 are implicit, 78 Living Bomb, 18 Slam, seven ordinary attacks and seven Darkflight. Modern controls show the same ability mode on the same target class for 95 of 110 explicit attempts. The other 15 Living Bomb attempts rely on separate type and spell evidence. Seven attacks lack the required issuer evidence and stay out.
* Three implicit pairs repeat the same key and payload within one to three loops. Each pair accounts for every reference to that user and key. Preserve both physical attempts. Keep two other orders with reused keys out.
* The original contains 327 orders and 2,584 target updates for these seven types. Of those, 125 orders and 726 fields remain outside this projection, including 69 orders and 492 fields with a height discrepancy. Among the 1,858 accepted updates, 995 omit a sequence and 863 contain one. None becomes a complete input. The combined 7,498 fields include 27 targets already represented in the input stream.

Two independent runs matched on all six files. The audit reconstructs all 6,453 order bytes and the 3,325-byte ordinal list, checks the 154-bit field layout, restores the earlier 5,640 entries, reproduces the exclusion counts and rejects 45 mutations.

```text
python lane_targets_98858.py TEN LEGACY STOCK GATE WELLS MECHANICS CURVE CATALOGS observations INTERVALS PATHS INPUTS27268 FIELDS5640 FRESH
python audit_lane_targets_98858.py TEN WELLS CURVE INTERVALS observations INPUTS27268 FIELDS5640 FRESH
python -m unittest test_lane_targets_98858 test_defender_targets_98858
```

Use the same stock and adapted Dragon Shire maps, game mechanics and private path index as the wave and capture analyses. Use the [defender composition](CHECKPOINT_27268_98858.md) and its matching field directory as parents.
