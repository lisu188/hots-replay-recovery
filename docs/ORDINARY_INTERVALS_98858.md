# Historical closes between ordinary starts

The [historical census](../observations/ordinary-intervals-98858-full.json) checks 33 original recordings through 65006, including TEN. In **41,550** intervals with unique consecutive keys and no foreign keyed updates, there is always one state-zero close. None of the historical state-zero records carries a key. Counting a close cannot recover its omitted key by itself. A more permissive count exposes eight physical counterexamples.

## What counts as a start?

For each user retain types 25, 27, 28, 29 and 101 through 105 in wire order. An ordinary issue is a recorded type 27 targeting a point or unit, with no ability, group, vector or other unit and flags 0x100108 through 42178 or 0x80108 on later builds. A keyed state-two manager is provisionally counted as another ordinary start if the latest order has this descriptor and there has been no 25, 101 or 102 reset. This is a classification hypothesis. The event itself does not store a descriptor.

Between consecutive ordinary starts count every physical type 103 in state zero. Keep resets, other orders, selection changes, intervening nonzero managers and repeated keys in the initial comparison. The following rows overlap.

| Intervals | Zero closes | One close | Multiple closes |
|---|---:|---:|---:|
| All | 9,370 | 592,714 | 20,629 |
| Cross reset | 6 | 12 | 7 |
| Interposed nonordinary order | 9,356 | 42,916 | 14,705 |
| Reuse the same key | 2,983 | 1,298 | 31 |
| Clear, new right key | 8 | 549,498 | 0 |
| Clear, ordinary issue to activation | 8 | 51,062 | 0 |
| Unique consecutive high keys, issue to activation | 2 | 41,551 | 0 |
| Also exclude foreign keyed updates | 0 | 41,550 | 0 |

Clear excludes 25, 28, 29, 101, 102, any intervening order and any intervening nonzero manager. New means no earlier ordinary start on that key. The 2,808 clear intervals beginning at an ordinary reissue all contain one close. For the last two rows require K to set a new high and K+1 to be the next activation. K occurs only on the issuer across types 27 and 103 through 105. K+1 occurs only on the activation or the immediately preceding matching update and activation. Such a prefix must share the tick and be physically adjacent. Foreign keyed updates are any remaining type 104 or 105 with a sequence. The filter does not require the presence, position or number of closes.

The main comparison counts 67,323 ordinary issues and 555,718 keyed activations. A separate count includes 8,853 state-two activations with no key under an ordinary descriptor. Of the 14,760 clear intervals touching at least one such activation, 14,757 have one close and three have none. In TEN, unkeyed state two at ordinal 23,255 splits one interval with two closes into two with one each. This case is excluded from key-based reconstruction. A keyed activation without a target prefix remains eligible.

All eight clear exceptions begin their intervening updates with type 104 on **K−1**. Five are in 03a5e786, one in 34ace72b and two in a6c7c623, all on 41810. The last two have consecutive high keys. In a6c7c623 the issue at ordinal 87,480 has key 2125. Update 87,485 uses 2124. Activation 87,495 uses 2126, with no intervening close. These observations prevent treating every noninterrupted pair of starts as a completed lifetime.

| Right activation | TEN | 32 other recordings | Total with one close |
|---|---:|---:|---:|
| Point prefix | 909 | 27,506 | 28,415 |
| Unit prefix | 298 | 9,492 | 9,790 |
| No prefix | 71 | 3,274 | 3,345 |

## TEN against the 25,293-input baseline

In TEN, 14,812 clear intervals have one close each. The broader set has 303 missing-close intervals, 16,046 singles and 379 multiple-close intervals. For the branch check require an ordinary recorded issue in the [baseline](CHECKPOINT_25293_98858.md), zero or more keyless updates, one keyless close and then the activation with its optional prefix. All 337 represented closes among the 1,089 such intervals agree with the issue key.

Of the other 752, 170 have unrepresented updates. The remaining 582 have either no updates or every update projected. Exclude 17 repeated issuer keys, two repeated activation keys, 30 jumps and seven same-loop boundaries. The [independent reverse audit](../observations/audit-ordinary-closures-98858.json) checks 526 closes and 1,005 supporting point updates by walking back from state two. It checks every source frame, both destination codecs and the exact ordinal and anchor ledgers. Eight modified examples were rejected. The 442 point, 32 unit and 52 bare boundaries themselves remain untranslated.

Receipt marker keys use R for reset, N for another order, S for 28 or 29 and A for an intervening nonzero manager. A dash means clear. Same and return distinguish immediate key reuse and a return to a different earlier ordinary key. The final component is the close count bucket. The projected counters are specific to TEN. This study does not validate simulation or playback.

```text
python ordinary_intervals_98858.py TEN CONTROLS_JSON PUBLIC_FIXTURE_DIRECTORY BASE OUTPUT
python audit_ordinary_closures_98858.py TEN BASE BRANCH
python -m unittest test_ordinary_intervals_98858
```
