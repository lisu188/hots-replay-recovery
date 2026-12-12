# Legacy command history around resets

[Audit](../legacy_reset_history_98858.py) · [Counts](../observations/legacy-reset-history-98858.json) · [Returning orders](RETURNING_ORDERS_98858.md)

The 33 historical recordings through 65006 contain 148,791 adjacent pairs of event 27 for the same wire user, ignoring other types. Of those, 148,765 have no intervening manager reset (event 25). **None of those 148,765 repeat the complete descriptor.** The other 26 contain a reset and 18 repeat the descriptor. For all 18 there is a game leave (101), a join (102) and a reset in that order. In the filtered stream the last event before the second order is always the reset. Two pairs span more than one reset.

Retain 25, 27, 28, 29, 101, 102, 103, 104 and 105 separately for each user in physical order. The descriptor consists of flags, the entire ability field, other unit, unit group and vector, treating unavailable vectors as absent. All repeated descriptors have flags 0x100108. Neither the two orders nor the final reset and the second order share a loop in any of these 18 cases.

| Group | Repeats | Loop gap between orders | Sequence increase | Point to point | Point to unit | Unit to point | Unit to unit |
|---|---:|---:|---:|---:|---:|---:|---:|
| 23 independent 41810 | 13 | 237–7,286 | 1–73 | 4 | 4 | 4 | 1 |
| 6 at 42178 | 5 | 232–4,578 | 2–46 | 4 | 0 | 1 | 0 |

TEN has no such repeats. Event 28 intervenes in 1,852 adjacent pairs across the cohort, with no equal descriptor. These data identify an observed boundary. They cannot isolate the effect of reset from leave and join.

## Keyed state 2 histories

Count each keyed state 2 once. A return means the same user later has an event 27 on that key. Compare the descriptor of the last order preceding the manager with the first such later order. All 2,060 return cases agree. A selection delta (28) occurs between the prior order and the manager in eight cases and between the manager and the returning order in 19. None crosses a 25, 29, 101 or 102 in either interval. The 563,327 managers without an order on the key include 2,467 with a selection delta and two with leave and join after the prior order. One additional history lacks any prior order and contains 28, 101 and 102.

For point pairs require an immediately preceding event 104 on the same loop and key. Ordinary means implicit, no optional other unit, group or vector, with flags 0x100108 on 41810 and 42178 or 0x80108 on the later builds. All 1,153 returning point pairs have an ordinary prior descriptor. Seven encounter a selection delta before the manager and 18 after it. None changes descriptor. Of 382,431 point pairs without a same-key order, 379,316 follow ordinary descriptors, 3,114 follow other descriptors and one lacks a preceding order.

| Ordinary prior descriptor | Returning | Never issued | TEN returning | TEN never issued |
|---|---:|---:|---:|---:|
| All point pairs | 1,153 | 379,316 | 13 | 10,457 |
| Immediately after a keyless state-zero close | 1,151 | 379,180 | 13 | 10,450 |
| Also at least one loop after that close | 1,063 | 363,764 | 13 | 10,215 |
| Also prior key unique among orders and new key one greater | 142 | 27,378 | 0 | 880 |
| Also only unkeyed updates allowed between prior order and close | 127 | 26,806 | 0 | 880 |

In the final row 103 of 127 returns have exactly one order on the returning key. All 127 restore the descriptor and 124 differ from the point update in target data. The 880 TEN histories in that row have no observable returning order to test. No original creator or target is synthesized.

The same wire pattern can follow other descriptors. In the independent 41810 matches, 468 point pairs without a same-key order follow flags 0x300100 and ability link 172 with no intervening marker. One 42178 pair follows flags 0x100100 and ability link 348 across leave and join. TEN has 38 after 0x110108. These observations prevent using point plus state 2 alone as an unconditional implicit-order rule. The observed histories are consistent with reuse of the prior descriptor within an uninterrupted stream. The original issue, timing and native behavior remain unverified.

## Reproduction

Use the [descriptor study](COMMAND_DESCRIPTOR_HISTORY_98858.md) inputs. The audit selects 33 historical recordings across five builds from the pinned cohort, verifies replay and game-member hashes and build-specific protocols, and checks complete bit consumption. Omitted counters are zero. Loop-gap and key-delta counters are separate histograms.

```text
python legacy_reset_history_98858.py TEN CONTROLS_JSON PUBLIC_FIXTURE_DIRECTORY --workers 4
python -m unittest test_legacy_reset_history_98858
```
