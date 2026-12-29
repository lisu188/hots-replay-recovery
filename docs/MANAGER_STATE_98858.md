# What the missing TEN manager records represent

> **Answered on 29 December 2026.** States 1 and 2 are repeated orders. [Fire records](FIRE_RECORDS_98858.md) has the evidence and the conversion. The text below is the earlier analysis.

The 18,944-input build-98858 projection includes nine state-zero manager records. The other 33,537 source manager records have the following states. A pair means the user's preceding command-related record at the same loop is a target update. The lookup considers events 25, 27, 103, 104 and 105.

| Source manager state | All TEN records | Missing in the projection | Same-loop point update before manager, all TEN | Same-loop unit update before manager, all TEN |
|---|---:|---:|---:|---:|
| 0 | 17,111 | 17,102 | 6,350 | 2,200 |
| 1 | 1,446 | 1,446 | 382 | 1,064 |
| 2 | 14,989 | 14,989 | 10,508 | 3,515 |

All 24,019 paired TEN updates and managers have equal optional sequence fields. At loop 69, user 6 issues a point-target update at ordinal 235 followed by a state-2 manager at ordinal 236. Both refer to sequence 2. There is no preceding issue of that sequence by that user. All 17,111 state-zero managers omit their sequence, all 1,446 state-one managers carry a sequence, and 14,988 of the 14,989 state-two managers carry one. Ordinals in this analysis are zero-based.

Six complete build-98858 recordings contain 161,035 manager records, all in state 0 and all with explicit keys. For 161,033 there was an earlier issue with the same user and key. Of 56,409 same-user, same-loop update/manager pairs, 556 used different keys (551 point and five unit). In the Dragon Shire recording beginning `4420b31e`, user 8's point update at loop 943 (ordinal 5,384) targets key 11, previously issued at ordinal 4,659. The following manager record (ordinal 5,386) addresses key 12, previously issued at ordinal 5,204. Both frames were re-encoded and compared with the recorded bytes.

This example rules out assigning a target update its adjacent manager's sequence across builds. Both wire schemas permit a two-bit state and an optional sequence. In the verified 98348 listener, state 1 invokes the object's manager operation with 1 and then 0, and state 2 invokes it with 1. Deciding whether to preserve, replace or remove any historical state-one or state-two record requires a target-side account of the command object and these effects. [Static listener evidence](COMMAND_MANAGER_LOOKUP.md) · [Measured records](../observations/manager-state-98858.json)

The optional private output contains one compact `[source ordinal, loop, old state]` row for each of the 33,537 missing records. The public receipt pins the complete list by digest and contains individual counterexamples without account identities.

```sh
python manager_state_98858.py ORIGINAL_98348_PE STATIC_98348_TEXT ORIGINAL_TEN POINT_SESSIONS_98858_ORDINALS SIX_CURRENT_REPLAYS --private-missing NEW_PRIVATE_FILE
```
