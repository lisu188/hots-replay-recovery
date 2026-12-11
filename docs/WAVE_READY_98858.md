# First-wave blocker slot reuse

The five build-98858 Dragon Shire recordings show the same ordering constraint across five different rosters. Give the 54 initial gate blockers ranks 0–53 in their recorded death order. For each of the two blocker types separately, follow the first wave soldiers that take a blocker's slot at generation two. Their death ranks decrease to a minimum and then increase. Either part may be empty. This also holds in all 16 independent stock Dragon Shire recordings from builds 98348 and 98785. [Per-recording measurements](../observations/wave-ready-98858.json)

| Build | Matches | Groups satisfying the constraint | Observed generation-two soldiers |
|---|---:|---:|---:|
| 98858 | 5 | 10/10 | 180 |
| 98785 | 1 | 2/2 | 36 |
| 98348 | 15 | 30/30 | 540 |
| 41810 | 4 | 0/8 | 167 |

The attackable-wells map sorts each blocker type by Y and then X before calling UnitRemove. Its predicted order reproduces all 54 death ranks in TEN. For ordinary blockers, the historical soldiers at loops 691, 692 and 693 reuse ranks 9, 29 and 0. For diagonal blockers, the soldiers at 691, 693 and 694 reuse ranks 34, 47 and 41. Each triple rises to a peak and falls. The witnesses use distinct loops.

**If the modern ordering constraint transfers to the candidate map, at least 22 of TEN's 42 first-wave slot/generation assignments must change** when the original soldier birth order is preserved. At most 9 of 22 ordinary-blocker and 11 of 20 diagonal-blocker assignments can survive. Allowing every permutation of births within the same loop still requires at least 19 changes. The proof uses the fact that every subsequence of a decreasing-then-increasing sequence retains that shape. One computation enumerates admissible endings and directions. A separate computation fixes the minimum retained rank and maximizes both monotone sides. Both agree for all 50 measured groups. This is a lower bound conditional on transfer to the delayed custom map.

The stock recordings show a change of state between gate removal and successive soldier cohorts. All 54 blockers die at loop 610. The first six soldiers appear at 612. Across all five matches, two generation-two blocker slots have been visibly reused by 613 and 36 by 620. TEN's wave begins at 691, 81 loops after the gate deaths. The ready list and intervening allocations for this delayed first birth remain unknown. [Previous allocation alternatives](TRACKER_THROUGH_690_98858.md) · [Native retirement conditions](UNIT_RETIREMENT.md)

The five modern waves together reuse all 54 authored blocker IDs, with seven IDs appearing in every wave. Among objects of the same type, 288 pairs reverse their relative order of observed generation-two births at strictly different loops between recordings. For example, diagonal object 1940 dies before 1934 in two recordings. In one, the units reusing the slots formerly held by objects 1934 and 1940 appear at loops 614 and 618, respectively. In the other, the new unit associated with 1940 appears at 617 and the one associated with 1934 at 618. The tracker establishes the order of these births. Earlier internal slot reservations remain unobserved. The candidate map and stock map share all 54 blocker IDs and types. Fifty retain identical coordinates and all 54 have different startup slots.

The cohort contains five stock 98858 files, one stock 98785 file and the 19 recordings in the previous blocker-drain receipt. The verifier checks replay digests, build and map handle, joins each loop-zero blocker to its map-authored type and coordinates, and reads only the opening tracker. It emits the shareable JSON to standard output.

```text
python wave_ready_98858.py STOCK_DRAGON_MAP WELLS_MAP observations/blocker-drain-order.json \
    --case REPLAY_PATH SHA256 BUILD [--case REPLAY_PATH SHA256 BUILD ...]
```
