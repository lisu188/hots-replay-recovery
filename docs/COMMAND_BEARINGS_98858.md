# A second player's view of a change in direction

In TEN's input 17,512, an ordinary point update and a state-two activation name the same user, loop 3,276 and key 438. No physical type 27 gives this key. Another player targets the issuing player's Sonya at the same loop and at each of the next three. This gives three consecutive displacements with which to test the [point-start hypothesis](PAIRED_POINT_STARTS_98858.md). It does not depend on camera position.

The [independent frame check](../verify_direction_switch_98858.py) compares that turn with a recorded 98858 order on Deckard at ordinal 37,087 in ba45a78b. The reference actually contains ordinary point orders 910, 911 and 912. Order 911 has one point update and a state-zero close. A second user supplies four unit observations on the same actor. Each input and observation is checked at its original physical offset. In both recordings the actor is alive and retains the same tag and owners. No time, target, key or other player value is transferred between recordings.

| Observer interval relative to the order | Previous point | New point | Following update | Next order point |
| --- | --- | --- | --- | --- |
| 0 to 1 | Near | Far | Far | Far |
| 1 to 2 | Near | Far | Far | Far |
| 2 to 3 | Far | Near | Far | Far |

The two recordings produce this same table. The timing of the next update differs. It occurs at +2 in TEN and +1 in the reference. The table compares bearings only. Using the actor's position at the start of each displacement, take the sine of the angle to each point. For a forward vector, near means an absolute sine of at most 1/128. Far means at least 1/16 or a nonpositive dot product. Other forward comparisons remain intermediate. These are diagnostic tolerances chosen for this test. The survey uses squared cross products and the focused check independently uses the dot product identity. Both use integers.

[Three-frame check](../observations/direction-switch-98858.json) independently reconstructs conditional order 438, its update and close as 44 bytes. The issue uses the descriptor mapping of TEN's preceding ordinary order 17,382, the point from 17,512 and the key on 17,513. The distinct 44-byte control uses its real physical frames. Both streams are re-encoded with local loop deltas.

## Wider measurement

Use the first named spawn matching one same-loop birth and the human setup. Require a singleton selection of that living actor. For each observer and loop, discard contradictory XY samples. Use only a different user, one living generation, two consecutive ticks and positive displacement. Across several qualified observers take the first in ascending user order. Thus an interval contributes at most one comparison at each offset. The same displacement can matter to different nearby commands.

For 41810 and 42178 require the last physical issuer's ordinary descriptor. A pair must have a fresh next key used only twice, a preceding separated close, and global adjacency of the target and state-two frames. For 98858 compare a physical ordinary point order after a prior ordinary point or point update with a keyed close. The key must be fresh and unique among orders. In all cases require a distinct earlier visible point. Count evidence for one point only if the other is far.

| Sample | Eligible pairs or orders | Offset 0 previous / new | Offset 2 previous / new | Same observer changes from previous to new / reverse |
| --- | ---: | ---: | ---: | ---: |
| TEN | 6,376 | 20 / 0 | 3 / 12 | 5 / 0 |
| Other 41810, 23 files | 144,943 | 380 / 10 | 122 / 459 | 70 / 1 |
| 42178, 6 files | 45,179 | 151 / 1 | 45 / 168 | 32 / 0 |
| First 98858, 12 files | 146,475 | 16 / 1 | 1 / 8 | 0 / 0 |
| Other 98858, 60 files | 771,465 | 67 / 2 | 6 / 55 | 2 / 0 |

[Historical counts](../observations/command-bearings-98858.json), [first current group](../observations/modern-command-bearings-98858.json) and [remaining current group](../observations/other-command-bearings-98858.json) include both-near and undecided measurements. The two current groups are disjoint. They have only 3,039 eligible moving observations across all actors before matching to orders. Only ten current windows have the same observer at both offsets. The controls therefore offer limited power. The historical data informed the choice of offsets.

The five TEN switches start at 5,979, 17,512, 32,487, 51,586 and 68,243. Only 17,512 distinguishes the new direction from the following update under the same test. In 036e05a1, ordinal 94,072 gives the opposite switch among rapidly changing targets. This prevents a universal timing rule. Movement direction cannot determine distance along the ray or prove an exact command, delivery, synchronized outcome or playback. No additional event enters the base projection.

## Reproduction

Use the historical files from [the descriptor study](COMMAND_DESCRIPTOR_HISTORY_98858.md). The twelve current files are in the December inventory. The other sixty are the remaining entries of [the talent audit](TALENT_INVERSE_98858.md). CONTROL is ba45a78b from that group.

```text
python command_bearings_98858.py TEN CONTROLS PUBLIC HISTORICAL_REPORT
python modern_command_bearings_98858.py observations/december-unit-controls-98858.json TWELVE... --output FIRST_REPORT
python modern_command_bearings_98858.py observations/december-unit-controls-98858.json SIXTY... --remaining observations/talent-inverse-stock-98858.json --output OTHER_REPORT
python verify_direction_switch_98858.py TEN CONTROL
python -m unittest test_command_bearings_98858
```
