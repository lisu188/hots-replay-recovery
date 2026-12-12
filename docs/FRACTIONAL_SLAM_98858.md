# Seismic Slam on sloping ground in 98858

Twenty further historical Sonya commands have exact terrain-height support. The
23,790-row projection already included 32 of 182 Slams. These 20 additional
orders target Anub'arak (12), Greymane (4) and Kael'thas (4). A merged
projection would contain 23,810 rows and leave 130 Slams unresolved.

## Evidence

On the pinned Dragon Shire terrain, interpolate along X on both rows, truncating
the fixed-point result each time, then interpolate those heights along Y and
truncate again. Restrict the calculation to unsigned supported samples. Three
independent build-98858 replay controls give the following counts among
fractional terrain samples from hero targets.

| Replay SHA-256 prefix | Samples | X then Y | One truncation | Y then X | Alternative only |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4420b31e | 889 | 872 | 636 | 798 | 0 |
| 4dc5914f | 856 | 669 | 463 | 580 | 0 |
| d8e53192 | 892 | 803 | 574 | 676 | 2 |

Signed samples (50) are excluded. Two alternative-only matches and the other
height mismatches preclude a universal claim. This check only admits historical
coordinates that already match X then Y exactly. A single truncation disagrees
on four of the new orders. The generator retains the historical X, Y and Z,
requires source selection, live target, owner and timer evidence, rejects
conflicting same-tick peers, and checks current type and life evidence. The
target link, tag layout, command flags and absent vector use the established
Slam conversion. No donor coordinates, identities or synchronization are used.

## Reproduction

Use the repository Python environment and local, pinned input files. Create
the control report directory beforehand. Use a fresh destination for the
20-row branch. The parent is the 23,790-row closed-point projection.

```text
python slam_height_controls_98858.py STOCK_DRAGON REF4420 REF4DC5 REFD8E5 --out CONTROL_DIR
python fractional_slam_98858.py SOURCE PARENT GATE WELLS CURVE CATALOGS SNAPSHOTS CLICKS BRANCH REPORT
python audit_fractional_slam_98858.py SOURCE WELLS BRANCH
```

SNAPSHOTS and CLICKS are the pinned slam-snapshots-98858.json and
click-controls-98858.json receipts. Compare REPORT to fractional-slam-98858.json.
The independent audit reproduces 668 bytes with SHA-256
`9dd7af8cf0bd40dfb3bab26ffdcae3d1bac56b55dc7594321ec44e8f8a46358f`.
These are offline input checks. Current simulated positions, synchronization
and native playback remain unverified.
