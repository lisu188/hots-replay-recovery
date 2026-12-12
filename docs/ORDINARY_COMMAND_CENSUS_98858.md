# Which ordinary order owns the single recorded close?

Across 57 recordings of 98858 and 14 of 98785, **1,556,765** intervals between successive ordinary issues contain exactly one state-zero record. Every such record names the first issue's key. This is a measurement of observable commands, with a separate [static model](REPLAY_COMMAND_MANAGER_98858.md) for admission, state changes and retirement. It cannot determine whether a particular historical command was admitted.

An ordinary order is an implicit type 27 with flags 80108 hex, a unit or point target and absent ability, other unit, vector and group. Separate players, retain physical order and break histories at 25, 101 or 102. For the broad count, open a key at each ordinary issue until a matching close, reissue or boundary. Count all state-zero records between successive ordinary issues, including those after other kinds of orders. Read keys from the physical frames for scoring. The narrower comparison below masks every child key before selecting the interval.

| Build | Ordinary issues | Explicitly closed | Maximum outstanding per user | Single closes | Wrong key |
| --- | ---: | ---: | ---: | ---: | ---: |
| 67679 | 27,536 | 27,536 | 2 | 26,594 | 0 |
| 68509 | 34,455 | 34,455 | 1 | 33,519 | 0 |
| 75589 | 1,033 | 1,033 | 1 | 993 | 0 |
| 98785 | 334,098 | 334,098 | 1 | 323,510 | 0 |
| 98858 | 1,271,892 | 1,271,887 | 1 | 1,233,255 | 0 |

Five 98858 orders meet an external boundary while open. No open ordinary order remains at match end in these controls. However, **67679 disproves a universal limit of one**. Ordinary orders 18,150 and 18,151 use keys 115 and 116 on loop 2878. The next two closes refer to 115 then 116. An unconditional latest-key rule fails. This case is outside the single-close comparison.

## Masked immediate intervals

Retain 25, 27, 28, 29 and 101 through 105. Require two ordinary issues with distinct single-use issue keys, optional 104 or 105 records after the first issue, exactly one close and nothing else between the issues. The second issue must be at least one tick later than the close and above all earlier issue keys. The table restricts the second key to K+1. Differences in child keys enter scoring only. The latest two builds use pinned per-user frame indices and independent bit reads. The other three use full game-member decodes with pinned schemas.

| Build | Intervals | Wrong close | Updates | Updates on other keys | No updates | All updates on K, nonempty |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 67679 | 19,287 | 0 | 21,005 | 1 | 9,922 | 9,364 |
| 68509 | 24,583 | 0 | 22,953 | 0 | 9,942 | 14,641 |
| 75589 | 829 | 0 | 1,292 | 0 | 509 | 320 |
| 98785 | 252,787 | 0 | 311,428 | 65 | 99,258 | 153,475 |
| 98858 | 945,583 | 0 | 1,194,199 | 48 | 393,250 | 552,287 |

Update ownership requires separate evidence. A successful prediction of the close alone cannot assign the preceding targets. The current histories are calibration data used in earlier work. The three intermediate recordings offer separate format comparisons. Only the historical interval study can test the additional assumption that a fresh state-two marker in 41810 bounds the prior ordinary command. No unrecorded issuer is reconstructed here.

## Missing data in the projections

The same broad census on [25,293 sparse inputs](CHECKPOINT_25293_98858.md) finds 1,261 ordinary issues, 426 closes, nine reissues before an observed close and a peak of 149 outstanding keys. Of 433 intervals containing one visible close, 42 have a different key. The separate [41,732-input experiment](UNIT_OVERLAY_98858.md) peaks at 1,924, with 45 different keys among 3,366 single-close intervals. Omitted inputs can turn multi-close windows into apparently unique windows. **Always select on the complete source history.** These figures describe coverage gaps and cannot establish the number of runtime objects or errors in a particular existing assignment.

[Recorded lifetimes](../observations/ordinary-command-census-98858.json) · [Masked comparisons](../observations/ordinary-interval-controls-98858.json) · [Intermediate builds](../observations/ordinary-transition-98858.json)

```text
python ordinary_command_census_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE observations/single-prefix-controls-98858.json BASE25293_ZIP CONDITIONAL41732_ZIP OUTPUT
python ordinary_interval_controls_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE observations/single-prefix-controls-98858.json OUTPUT
python ordinary_transition_98858.py PUBLIC_FIXTURE_DIRECTORY HANAMURA_DIRECTORY OUTPUT
python -m unittest test_ordinary_command_census_98858
```
