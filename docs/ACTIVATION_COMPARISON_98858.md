# Targets before historical state-two activations

The [33-recording comparison](../observations/activation-comparison-98858-bare.json) gives **no evidence of an unconditional target reset on a fresh key**. All 314,759 consecutive point targets across the selected starts exceed the [256-unit XY radius](COMMAND_TARGET_WRITER_98858.md), as do all 712,297 comparable updates within bounded runs. Both groups have zero exact XY repeats, zero positive subthreshold moves and zero on the boundary. Unit repetition differs sharply across builds.

## What changed for units?

| Build | Recordings | Fresh paired starts repeating a nonzero unit tag | Fresh state 2 after a nonzero unit with no target update | Of those, immediately followed by a keyless close |
|---|---:|---:|---:|---:|
| 41810 including TEN | 24 | 49,528 | 0 | 0 |
| 42178 | 6 | 15,002 | 0 | 0 |
| 47479 | 1 | 0 | 964 | 938 |
| 59799 | 1 | 0 | 1,055 | 1,030 |
| 65006 | 1 | 0 | 479 | 428 |

Across 41810 and 42178, 44,674 of the 64,530 repeated tags have exactly the previous snapshot, 19,853 change only XYZ and three change both owner fields. TEN includes 1,396 exact repeats, 542 position changes and one owner change at ordinals 89,713 and 89,834. The 61 starts with no update after a unit-shaped target on these early builds all follow **tag zero**. TEN contributes one such case and 593 starts without an update after a point.

Within runs, 152,652 nonzero tag repetitions are exact, 53,244 change only XYZ and one changes both owners. All occur on the two earlier builds. The later three recordings still contain 409 tag switches at fresh starts and 18 inside runs. The shift is consistent with suppression of repeated unit targets in later producers. The missing target is unobserved, and there is only one recording per later build.

Another distinction is the direction of target changes. Of 439,828 fresh paired starts, 33,381 change from a point to a unit and 20,194 from a unit to a point. Among 937,585 bounded keyless updates there are **zero** point-to-unit changes and 13,732 unit-to-point changes. In TEN alone the respective counts are 797 and 448 at starts, zero and 424 within runs. A point-to-unit change deserves separate treatment from an ordinary continuation. Equality of a unit snapshot alone cannot distinguish a new activation from a continuation.

## Definitions and limitations

Use the [descriptor study](COMMAND_DESCRIPTOR_HISTORY_98858.md) cohort through 65006. Verify the replay, protocol and game-member hashes and decode the entire member. Retain 25, 27, 28, 29 and 101 through 105 per user. Clear the ordinary descriptor and target on 25, 28, 29, 101 or 102. Require a preceding implicit point or unit order with no other unit, group or vector and flags 0x100108 through 42178 or 0x80108 thereafter. Compare with the last actual target, including updates. A keyless state-zero close retains the target. A manager other than that close or the matching half of a state-two pair invalidates it.

* **Fresh** requires the immediately preceding filtered event to be a keyless close at least one loop earlier. K must equal one plus the highest prior key on 27 or 103 through 105. An adjacent pair has a keyed 104 or 105 and a physically consecutive 103 with state 2 on the same tick and key. All 439,828 eligible pairs were physically adjacent. A bare start has state 2 directly after the close. It invalidates the target for the next comparison.
* **Inside** requires a recorded ordinary issue or an eligible paired activation followed only by keyless updates until a keyless close. Compare each update to the preceding target in this interval. This is a proxy for a shared key. The unkeyed rows cannot independently prove ownership.

Receipt groups overlap. Pair and close_pair are broader before imposing the gap and key increment. Next, jump and nonincreasing distinguish key changes of one, more than one, and at most zero after a separated close. Inside splits into the first update after an issue or activation and all later updates. UU_switch includes changes to or from zero. Examples contain the two target ordinals, or the prior target, close and activation for bare starts. No missing command, target, key or synchronization record is inferred.

```text
python activation_comparison_98858.py TEN CONTROLS_JSON PUBLIC_FIXTURE_DIRECTORY OUTPUT
python -m unittest test_activation_comparison_98858
```
