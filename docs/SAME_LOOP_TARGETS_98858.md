# Distinct locations for one recorded unit and the limits of point recovery

The [83 current controls](../observations/reference-cohort-98858.json) contain 13,237,169 input frames, including 439,028 orders and updates with nonzero target tags. Group these target operands by match, loop and complete tag. Of the 3,105 groups with different XY values, 32 lack a strictly prior live generation. In each remaining group the fields outside the point are identical. The tag is current in the tracker, both owners match, flags are 111 and the timer is zero. Both encoders reproduce all 6,452 frames of these groups.

The event pattern in the [receipt](../observations/same-loop-targets-98858.json) has three numbers per entry. They identify event ID, local sender ordinal and local sender/sequence ordinal. Equal sequence numbers from two senders belong to different keys.

| Pattern | Groups | Distinct matches |
| --- | ---: | ---: |
| Two orders from different senders | 2,170 | 83 |
| Two orders from one sender on different keys | 538 | 79 |
| Order followed by unit update from another sender | 43 | 31 |
| Order and unit update from one sender on different keys | 1 | 1 |
| Order and unit update from one sender on the same key | 1 | 1 |

The last case targets a mercenary knight. The different-key example targets Leoric. There are no groups comprising just two updates from one sender. A real pair of coordinates can coexist even when every other field agrees. A different actor, command shape or lifetime still needs its own evidence. The [98348 writer](UNIT_SNAPSHOT_SOURCE_98858.md) can draw from a unit or its descriptor. No time, movement or single authoritative XYZ can be inferred from disagreement alone.

## Reusing an earlier point

Start with an ordinary implicit point order at flags 524552. Follow point updates on the same command key through release, then inspect a subsequent ordinary point order from that user. Reset on a selection or control change, departure, unit update, different order or key mismatch. The [distance comparison](COMMAND_TARGET_WRITER_98858.md) uses XY and includes radius 256.

In 1,186,900 comparisons the new point lies outside that radius. Inside it, 25,653 points match exactly and **30,736 differ**. Both outcomes occur in all 83 games. A threshold of 256 could lose the exact point in 54.5% of the in-radius controls. These are measurements of actual current orders under a hypothetical filter. They do not show where a player of build 41810 clicked. The target of those orders is known all the same, because [the old game kept the stored point](STORED_TARGETS_98858.md). No sync value comes from this study.

```text
python same_loop_targets_98858.py CURRENT_INDEX observations FRESH_JSON --workers 2
python -m unittest test_same_loop_targets_98858
```
