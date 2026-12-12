# Point updates and the 256-unit XY threshold

The [physical measurement](../observations/point-threshold-evidence-98858.json) covers the 14 build 98785 and 57 build 98858 recordings in the [command history inventory](../observations/single-prefix-controls-98858.json). It excludes TEN and every other 41810 recording. Each archive, game member and per-user history index is checked against its reference. The reader decodes both unsigned 20-bit point coordinates directly from the packed frames. It subtracts them as signed integers and sums squares without truncation. It ignores Z.

Start at a unique ordinary implicit point order with flags 0x80108. The first update compares against the issue and each later update against the preceding update with the same user and key. Stop following a key at a manager event or unit update. Discard all outstanding keys at a reset or participation change. The adjacent subset additionally requires the two events to be neighbors in the filtered per-user history.

| Build | Comparison | First | Later | XY repeats | Positive squared distance at most 65,536 | Minimum squared distance |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 98785 | Same key | 194,952 | 368,258 | 0 | 0 | 65,537 |
| 98785 | Adjacent subset | 193,006 | 364,524 | 0 | 0 | 65,537 |
| 98858 | Same key | 724,324 | 1,643,070 | 0 | 0 | 65,537 |
| 98858 | Adjacent subset | 717,722 | 1,618,513 | 0 | 0 | 65,537 |

Build 98858 contains a first update at ordinal 46,805 in 49512a22 with delta (256, −1) and a later one at ordinal 101,376 in 15b898ce with delta (1, −256). Both are one squared unit above the boundary. All 411,800 linked updates in the twelve additional 98858 recordings are strictly above the boundary too. They are included in the 57 recordings.

Using the latest XY of the same user regardless of key for those same linked updates yields 414 exact repeats and 419 positive subthreshold pairs on 98858. On 98785 the corresponding counts are 104 and 96. For example, 98858 recording 111471de has an apparent repeat at 30,173 after 30,155, and a short displacement (218, 134) at 146,259 after 146,249. Across *all* updates with a preceding point, the closest positive lower squared distances are 65,480 on 98858 and 65,465 on 98785.

Preserving the same key is insufficient across a target-type change. All four short same-key pairs outside the linked comparison have an intervening unit update on that key. The 98858 cases end at 141,677 in 753867de, 82,539 in 98186e9a and 118,704 in a5a1ea96. The 98785 case ends at 182,521 in 43fcbbf8. The verifier independently decodes and re-encodes each of these three-frame histories and every retained boundary example.

Receipt examples give squared distance, recording hash, prior and current ordinals, signed X and Y differences and tick gap. The `linked`, `adjacent` and `previous` groups overlap. A passing distance alone does not identify a command. This test emits no projected event or synchronization value.

```text
python point_threshold_controls_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE observations/single-prefix-controls-98858.json OUTPUT
```
