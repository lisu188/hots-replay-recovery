# Physical order and the missing command descriptor

[Audit](../command_descriptor_history_98858.py) · [Counts](../observations/command-descriptor-history-98858.json) · [Missing starts](SYMBOLIC_COMMAND_STARTS.md)

Keep the most recent event 27 separately for each wire user in physical order. Across 33 recordings with nonzero manager states, 602,673 of 602,674 state 1 or 2 records have such a predecessor. The remaining record occurs in an independent 41810 match. For every observable case the state equals 1 plus a single bit of the last order's flags. Use bit 20 for 41810 and 42178 and bit 19 for the three later historical builds, numbering the least significant bit zero. This includes all 16,435 TEN records, even the one without a sequence. Among keyed cases, substituting the greatest smaller sequence already issued yields 11,602 wrong states, including 351 in TEN.

For this comparison a descriptor consists of flags, the entire ability field, other unit, unit group and vector, treating unavailable vector fields as absent. Sequence, loop and target data are excluded. Compare adjacent orders ignoring intervening events. The last two columns concern only keyed nonzero managers with a single order on the same user and key anywhere in the member, occurring later. Counts measure manager records.

| Group | Adjacent orders | Equal flags | Equal descriptors | Later order matches prior descriptor | Later target data differs from prior order |
|---|---:|---:|---:|---:|---:|
| TEN | 4,548 | 372 | 0 | 40/40 | 32 |
| 23 other 41810 | 94,333 | 5,085 | 13 | 1,156/1,156 | 935 |
| 6 at 42178 | 25,521 | 843 | 5 | 325/325 | 276 |
| 47479 | 4,793 | 193 | 0 | 27/27 | 24 |
| 59799 | 8,107 | 194 | 0 | 219/219 | 219 |
| 65006 | 11,489 | 374 | 0 | 65/65 | 61 |
| 66488 | 24,857 | 19,236 | 19,040 | — | — |
| 68509 | 46,048 | 32,172 | 31,603 | — | — |
| 75589 | 1,234 | 961 | 951 | — | — |

All 1,832 later orders agree with the prior descriptor, including 59 cases with explicit abilities in independent 41810 matches and eight at 42178. The comparison excludes 228 other keyed histories. Historical adjacent descriptors repeat in 18 of 148,791 comparisons. Repeats become common in the three recordings without states 1 and 2. In 66488 alone 18,792 equal pairs have different sequence numbers.

These observations support a historical descriptor reuse hypothesis. The predicted state verifies only one bit. TEN has 16,394 keyed managers with no order for the key, including 1,438 state 1 and 87 state 2 cases with an explicit ability on the prior order. Those individual abilities remain unverified. A later order sharing a key need not be the creator. Neither the old dispatch path nor a target-build insertion rule follows from these statistics.

An independent check in 66488 masks a unique intervening order. Filter each user's stream to 27, 103, 104 and 105. Select an order on key K−1, a state-zero close, an order on K and a 105 update on K, requiring identical full unit records on the two outer events. In all four matches of this pattern the masked order fails to reproduce that unit tag. Copying an outer target would misidentify all four. This audit emits zero new commands.

## Reproduction

Use the original TEN replay, the private 62-record manifest from [the missing-start audit](SYMBOLIC_COMMAND_STARTS.md) and the six local Git-blob-named fixtures from [the transition study](PUBLIC_COMMAND_TRANSITION.md). The audit selects 29 independent historical controls from the manifest. It verifies both reference receipt fingerprints, replay hashes, build-specific protocol hashes, headers, distinct game-member hashes and complete bit consumption. Omitted counters are zero.

```text
python command_descriptor_history_98858.py TEN CONTROLS_JSON PUBLIC_FIXTURE_DIRECTORY --workers 4
python -m unittest test_command_descriptor_history_98858
```
