# Legacy unit updates and the preceding order

[Audit](../legacy_unit_history_98858.py) · [Aggregate counts](../observations/legacy-unit-history-98858.json) · [Reset and point comparison](LEGACY_RESET_HISTORY_98858.md)

Filter each wire user in physical order to events 25, 27, 28, 29, 101, 102, 103, 104 and 105. In the 33 recordings through 65006, all 144,285 keyed unit updates (105) immediately precede event 103 with the same loop and sequence. A returning key has at least one later order (27) on that user and sequence. Compare the first return to the last order preceding the pair. A descriptor includes flags, full ability, other unit, unit group and vector.

## State 1

All 15,005 pairs follow an explicit ability. None has a recorded order anywhere on the pair's key, so none directly tests whether the missing operation reused that ability. Four have an intervening selection delta (28). The 36 state 1 records following flags 0x10a, including eight in TEN, have no such unit pair.

In TEN, 702 of 1,064 pairs follow flags 0x100 and 362 follow 0x200100. The previous order targets a point in 101 cases and a different unit in 460. In 231 cases the tag agrees but the record differs, and in 272 the full unit record agrees. None of these pairs immediately follows a keyless state-zero close.

## State 2

An ordinary descriptor is implicit, with no optional other unit, group or vector and flags 0x100108 for 41810 and 42178 or 0x80108 for the later builds. All 742 returning pairs restore the preceding ordinary descriptor. Of these, 715 have exactly one returning order. The 11 exceptions to an ordinary predecessor occur in 47479 with flags 0x180100 and ability link 810. All 11 lack an order on the key and none immediately follows a keyless close.

| Ordinary prior descriptor | Returning | Never issued | TEN returning | TEN never issued |
|---|---:|---:|---:|---:|
| All unit pairs | 742 | 128,527 | 26 | 3,489 |
| Immediately after a keyless state-zero close | 742 | 128,500 | 26 | 3,488 |
| Also at least one loop after the close | 663 | 120,576 | 23 | 3,320 |
| Also prior key unique among orders and new key one greater | 134 | 9,283 | 7 | 275 |
| Also only unkeyed updates allowed between prior order and close | 133 | 9,170 | 7 | 275 |

Between the prior order and manager, one returning case and 404 never-issued cases include a selection delta. TEN has three such cases, all never issued. No selection delta intervenes between a manager and its first returning order. No reset, group update, leave or join (25, 29, 101, 102) intervenes in either interval.

| Observed first return compared with the unit update | Identical unit record | Same tag, different record | Different tag | Point instead |
|---|---:|---:|---:|---:|
| All historical | 368 | 208 | 51 | 115 |
| Historical final row above | 70 | 44 | 4 | 15 |
| TEN | 12 | 9 | 3 | 2 |
| TEN final row above | 5 | 1 | 1 | 0 |

All 133 final-row returns are unique. Even the seven TEN cases include a change of unit. These observations support descriptor reuse, while leaving the original target and action timing unresolved. No replay commands are added.

## Independent later-build check

The three recordings at 66488, 68509 and 75589 have 305 keyed unit updates and no historical unit-manager pairs. Each has exactly one earlier same-key order with ordinary descriptor. Four also have later orders on that key. The latest order regardless of key has an explicit ability in 12 cases and would give the wrong descriptor. The same-key order targets a point in 64 cases and a different unit in 227. Eight use the same tag with a different snapshot and six have an identical unit record. This check limits transfer across builds.

## Reproduction

Use the [descriptor study](COMMAND_DESCRIPTOR_HISTORY_98858.md) inputs. The audit verifies the pinned cohort, replay and game hashes, build-specific protocols and complete bit consumption across 36 recordings. Omitted counters are zero.

```text
python legacy_unit_history_98858.py TEN CONTROLS_JSON PUBLIC_FIXTURE_DIRECTORY --workers 4
python -m unittest test_legacy_unit_history_98858
```
