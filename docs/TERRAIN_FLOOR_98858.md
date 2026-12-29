# Lower terrain bound for unit snapshots on Dragon Shire

[Evidence](../observations/terrain-floor-98858.json) · [Measurement](../terrain_floor_98858.py) · [Independent integer implementation](../audit_floor_targets_98858.py)

The historical Dragon Shire grid and its adapted copy are byte-identical. The current stock map has a different grid. Each replay uses its own grid. The source of a target is always its recorded XYZ. No coordinate is replaced.

## Inferring the bound

Use the three other 41810 recordings from the [wave cohort](../observations/soldier-schedule-98858.json). For live, labelled regular minions with an ordinary snapshot, a bilinear interpolation cannot exceed the maximum of the four vertices. In 628 such observations the recorded Z exceeds all four values. In each recording the only observed Z in this subset is **31,744**, or 7.75 terrain units. Those three samples contain 110, 46 and 38 distinct XY pairs, respectively. TEN contributes no points to this estimate.

Read the four little-endian pairs from the simulation height grid. Require high halfword 1 and low halfword below 32,768 at all four vertices. Multiply the low halfword by 16, then bound each result from below by 31,744. Interpolate the two X lines with a floor division by 4,096 on each line. Interpolate those results along Y with the same floor division. Add the independently established [Brightwing offset](../observations/brightwing-altitude-98858.json) of 4,096 only for that hero.

## Discriminating observations

The table counts observations where the bounded and unbounded computations disagree. Only regular minions, catapults and the six previously identified primary hero types contribute. The three historical controls include the observations from which the bound was derived. Counts are physical records, so repeated coordinates are possible.

| Source | Cases | Bound before interpolation | Bound afterward | Y first | Round only at the end |
| --- | ---: | ---: | ---: | ---: | ---: |
| Three other 41810 games | 2,120 | 2,120 | 745 | 1,777 | 1,643 |
| Fifteen 98348 games | 1 | 1 | 0 | 1 | 1 |
| One 98785 game | 0 | 0 | 0 | 0 | 0 |
| Five 98858 games | 4 | 4 | 0 | 0 | 0 |
| TEN | 1,167 | 1,157 | 433 | 955 | 982 |

Changing the bound by one fixed unit in either direction reduces 2,120 matches to 729 or 605. All four 98858 observations come from a catapult at **one coordinate in one game**. They support the order of operations there. They cannot establish this model for other maps, plane flags or motion states. In particular 31,743 fits all four as well.

In TEN all 706 discriminating regular-minion observations agree. Of 461 primary hero observations, 451 agree. Greymane, Sonya and Kael'thas account for the ten positive residuals. The separate ranged-minion discrepancy on an unaffected cell also stays unresolved. The bound is an empirical model. The program does not infer a cause for any residual or claim to simulate movement or the allocation of units.

## Reproduction

```text
python terrain_floor_98858.py PATHS observations/soldier-schedule-98858.json LEGACY STOCK WELLS FRESH_JSON
python -m unittest test_terrain_floor_98858
```

Use the same private path list and three map files as the wave cohort. The measurement reads the verified game and tracker members for all 25 games. The output contains aggregate counts and hashes only.
