# Closures and point updates before higher command numbers

The [projection](../observations/activation-bound-inputs-98858.json) adds **146 state-zero closes and 27 point updates** to [26,861 earlier inputs](CHECKPOINT_26861_98858.md). The physical commands, loops, users, state and point coordinates are unchanged. Only the absent sequence field is filled. A higher number at the following activation need not immediately follow the earlier number.

## Measuring the boundary

[The historical test](../activation_boundaries_98858.py) retains 25, 27, 28, 29 and 101 through 105 in each user's physical order. It starts at a recorded ordinary issue or at a state-two activation prefixed by a point or unit observation under the prior ordinary descriptor. A right activation may also be bare. Use the same descriptor and reset conditions as the [earlier study](ORDINARY_INTERVALS_98858.md). A prefixed activation must include the same key and tick at adjacent input ordinals. Each endpoint must exceed all earlier keys. Its key may appear only on its own one or two records. No selection, participation change, intervening issue, nonzero manager or explicit intervening key is allowed.

The test admits the interval before counting state-zero records. Among 33 historical recordings there are [503,574 eligible intervals](../observations/activation-boundaries-98858.json). All have a single close after any updates. This includes 41,550 and 6,324 intervals starting with a physical issue, 332,589 and 11,073 with a point prefix, and 99,303 and 12,735 with a unit prefix. In each pair the first number is for consecutive keys and the second for a larger increase. All those closes lack the key. Their numbers cannot be observed in these historical data.

The [modern study](ORDINARY_COMMAND_CENSUS_98858.md) masks child keys between physical ordinary orders. [Twelve further 98858 recordings](../observations/december-interval-check-98858.json) add 201,216 immediately bounded intervals. Their 9,081 intervals with larger key increases have 12,003 updates, all with the preceding key. Two updates between consecutive keys have different numbers. All closes have the first key in this sample.

| Second order | Intervals across 83 modern controls | Different close key | Updates | Different update key |
| --- | ---: | ---: | ---: | ---: |
| Next number | 1,390,505 | 0 | 1,755,540 | 115 |
| Higher by at least two | 60,860 | 0 | 71,694 | 0 |

## Which inputs change

Require a projected physical issuer with an implicit point or unit target and historical flags 0x100108, mapped to 0x80108. Require the right-hand activation on a later loop than the close. Its key must be unused in the projection. Every projected use of the left key must be the issuer or an intervening update. Infer a missing close independently of any unprojected target. In TEN, 59 of these closes precede the next number and 87 precede a larger increase. The later activation stays outside this branch.

Add the missing point keys only in the second row of the table and only for runs consisting entirely of point updates. Verify the [point threshold](COMMAND_TARGET_WRITER_98858.md) for all comparable adjacent points, every original frame and the common map geometry. This recovers 27 points across 14 such runs. Across the 146 windows, 27 previously represented updates retain their numbers, and 41 points and 124 unit observations are still missing.

[The independent verifier](../observations/audit-activation-bound-inputs-98858.json) starts at physical closes and searches in both directions. It reconstructs the 1,529 bytes, 173 ordinals and 146 anchor lists and rejects ten changes. No hidden command is created here. These are inferences from the observed intervals and the current comparisons. They do not prove the unobserved lifetime in 41810, target simulation, synchronization or playback.

## Reproduction

Use the [33 historical files](COMMAND_DESCRIPTOR_HISTORY_98858.md) and [12 December files](UNIT_CLOSURES_98858.md). Pass a new directory for the twelve per-user indices. Omit the creation option when reusing the checked indices. PARENT is the 26,861-input directory. Use the checked gate-order and independent-well maps.

```text
python activation_boundaries_98858.py TEN CONTROLS PUBLIC OLD
python december_interval_check_98858.py observations/december-unit-controls-98858.json TWELVE_INDEX TWELVE... --create-index --output EXTRA
python activation_bound_inputs_98858.py TEN PARENT GATE WELLS OLD observations/ordinary-interval-controls-98858.json EXTRA FRESH_DIRECTORY
python audit_activation_bound_inputs_98858.py TEN PARENT FRESH_DIRECTORY
python -m unittest test_activation_bound_inputs_98858
```
