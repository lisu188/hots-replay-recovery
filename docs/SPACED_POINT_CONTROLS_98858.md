# Separated point intervals with masked child keys

The [75-recording test](../observations/spaced-point-controls-98858.json) checks a narrower version of the [ordinary interval census](ORDINARY_COMMAND_CENSUS_98858.md). The selector sees only the user-local event order, loop, type and type-27 issue keys and shapes. It predicts K for every point and the closing manager in a selected interval. None of the point or manager sequence values is used to qualify that interval.

Retain types 25, 27, 28, 29 and 101 through 105. The issue is an implicit point order with flags 0x80108, no ability, vector, group or other unit, and a unique key K above all preceding issue keys. Its immediately preceding filtered event must be a state-zero manager at least three loops earlier. Require one or more type 104 events, a state-zero close, then an ordinary point or unit issue on K+1 at least one loop later. Both keys must occur on exactly one type 27 for that user. The second is also a new high because no order intervenes.

| Build | Games | Intervals | Point keys checked | Close keys checked | Longest point run |
|---|---:|---:|---:|---:|---:|
| 66488 | 1 | 1,756 | 5,737 | 0 | 399 |
| 67679 | 1 | 2,008 | 6,175 | 2,008 | 153 |
| 68509 | 1 | 2,537 | 5,002 | 2,537 | 105 |
| 75589 | 1 | 94 | 633 | 94 | 74 |
| 98785 | 14 | 33,804 | 91,491 | 33,804 | 353 |
| 98858 | 57 | 117,859 | 375,465 | 117,859 | 661 |

All 484,503 point keys and 156,302 recorded close keys match K. All 1,756 qualifying closes in 66488 omit the key. Of 158,058 intervals, 3,798 have at least twenty points and 11,641 end before a unit issue. The twelve additional 98858 recordings from the earlier studies contribute 23,433 intervals and 64,193 point keys. These samples have been used for earlier analyses.

Reducing the preceding gap to exactly two loops gives three errors among 246,542 points. In 49512a22 order 99,661 uses 2041 but point 99,673 uses 2037. In 7e4a58a2 order 95,667 uses 1805 but point 95,672 uses 1801. The receipt also separates zero- and one-loop gaps and empty runs. Example arrays record the preceding manager, order, wrong reference, close and next order ordinals, followed by predicted and observed keys.

## TEN

The [independent reverse audit](../observations/audit-spaced-points-98858.json) starts at physical state-two boundaries on TEN and verifies the 25,819-input parent, 75 previously unrepresented points and seven closes. The runs have lengths 2, 2, 2, 2, 2, 23 and 42. The smallest squared XY change is 74,656. The original XYZ values remain untouched. The audit checks the full source member, both codecs, the exact ordinal and issue ledgers and ten deliberately corrupted variants.

The right boundary on TEN is a keyed state-two event, sometimes with a preceding keyed target, whereas the controls use a recorded type 27. The modern comparison does not establish historical activation behavior or simulation equivalence. The audit preserves recorded aim heights without requiring them to equal terrain elevation. No state-two event is converted here.

## Reproduction

Use the [pinned inventory](../observations/single-prefix-controls-98858.json), the original and additional private frame directories, the public transition sample directory and the separate Hanamura directory. The intermediate samples are decoded in full. The modern replays, game members and frame indices are hash checked. Scored records are independently read from the packed members.

```text
python spaced_point_controls_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE observations/single-prefix-controls-98858.json PUBLIC HANAMURA OUTPUT --workers 3
python audit_spaced_points_98858.py TEN BASE BRANCH
python -m unittest test_spaced_point_controls_98858
```
