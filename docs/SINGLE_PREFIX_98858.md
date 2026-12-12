# Point orders before the first ambiguous command

A player's latest issue does not necessarily own the next close. In 4491014c, a point update addresses 1427 after an issue without descriptor bit 19. A subsequent issue 1429 is followed by a close for 1427. In 467ed99b a close after 2345 addresses 2344. An earlier update addresses 2343 with no preceding issue of that number. The [physical counterexamples](../observations/prefix-counterexamples-98858.json) independently decode and re-encode both windows. The [paired factory](COMMAND_CREATOR_98858.md) helps explain why an increasing allocated number alone cannot determine ownership.

## Conditions and limits

Keep separate histories from the beginning of the match. For screening, count a possible opening for issue flag bit 20 in 41810 or bit 19 in retail, or 0x10a after clearing the respective modifier bit 16 or 15. Count an old state 2 as another potential opening, state 1 as a self-contained transition and state 0 as a close. This is a conservative filter on observed inputs. No state 1 or 2 is converted into an issued command.

Stop considering a user at a reset or participation change, a duplicate issue number, a second simultaneous opening, a close while empty or an update with no possible owner. An explicit historical update must itself have an immediate matching state 1 or 2 at the same tick. The screen does not use any current update or close number. It intentionally discards later recoverable runs after a single ambiguity.

Within this prefix require a unique implicit point order exceeding the maximum prior issue or explicitly activated number, then only point updates before an uninterrupted state-zero close. A new order, selection or unit update cancels this candidate. Admit only runs with the original issuing event already reconstructed in the 24,111-input baseline. Reuse its exact number, retain the original point and state and check the same candidate terrain as the other point orders.

## Evidence

[Controls](../observations/single-prefix-controls-98858.json) include 45 current development recordings and 12 [additional current recordings](../observations/lifetime-recordings-98858.json) from nine Heroes Lounge matches. The latter were excluded from rule development. They include [series 27917](https://heroeslounge.gg/match/view/27917) and [series 27840](https://heroeslounge.gg/match/view/27840). Earlier cohorts include 14 build 98785 controls and four other 41810 games. All 76 physical event members including TEN have different SHA-256 values.

| Group | Ordinary point updates | Ordinary closes | Modified closes | Conflicts |
| --- | ---: | ---: | ---: | ---: |
| 41810, absence only | 1,158 | 521 | 43 | 0 |
| 98785 | 108,412 | 58,759 | 222 | 0 |
| 98858 development | 429,696 | 241,114 | 1,055 | 0 |
| 98858 additional | 108,365 | 56,001 | 284 | 0 |

No modified point updates qualified. The additional recordings also confirmed 871 first unit switches and the five accepted [isolated-order predicates](ISOLATED_ORDERS_98858.md). Their overlapping rule counts cannot be added. Prior failures remain exclusions even when absent from the additional group.

[Projection](../observations/single-prefix-98858.json) adds 57 updates and 109 closes. Eight closes were withdrawn from the historical 23,790 result and now qualify independently. The [audit](../observations/audit-single-prefix-98858.json) rebuilds the history from all 104,257 source frames, compares 188 previously projected rows, checks named and physical encodings and rejects 12 altered cases. The predictions are conditional on the observed command histories. The original executable's command lifetimes, deterministic effects and checksums remain open.

Use the same FRAMES, ADDITIONAL and FINAL6 directories as the isolated-order study, plus the 12 new replay paths keyed by full digest in ALL76. Supply a fresh directory for TWELVE and the corresponding aggregate recordings JSON as LATEST. EARLIER is the original isolated-order controls JSON.

```text
python single_prefix_controls_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE EARLIER LATEST REPORT
python prefix_counterexamples_98858.py ALL76 FRAMES FINAL6 EARLIER EXAMPLES
python single_prefix_98858.py TEN INPUTS24111 FRAMES GATE WELLS REPORT PREFIX
python audit_single_prefix_98858.py TEN INPUTS24111 PREFIX
```
