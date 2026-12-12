# First recorded return after a fresh state-two activation

The [historical study](../observations/activation-returns-98858-timing.json) found a later order on the same key for only 53 of 25,779 fresh activations with no target update. All 53 contain an intervening order on a different key. None of TEN's 594 eligible bare activations returns. The data cannot establish the omitted activation target.

## What can be observed?

Use the [previous activation definitions](ACTIVATION_COMPARISON_98858.md) and 33 pinned recordings through 65006. After a keyless close, a fresh activation arrives at least one loop later with the next high key K. A bare activation has no intervening target. A paired activation has a physical 104 or 105 immediately before 103 with the same key and tick. The last visible target includes updates since the ordinary order. Follow each K through unrelated orders to its first later type 27. Ignore later repetitions. No same-key manager or update intervenes before any of the 53 bare or 1,470 paired returns.

The very next filtered frame after 14,857 bare activations is a keyless close. In 10,738 it is a keyless target update. Of these 10,697 point-to-point transitions all exceed the 256-unit XY radius. The remaining 41 are 12 unit-to-point changes, 21 tag switches and eight comparisons with two zero tags. These updates carry no explicit association to K.

For bare activations compare the return with the last visible target. For paired activations compare with the actual paired target. As a positive control use each recorded ordinary issue at a new high key exactly one above the previous high, without the prior-close condition. This control has a known initial target. Require no intervening type 104 or 105 on any key. The narrower rows allow exactly one intervening filtered frame, an order on K+1. The filters never require target equality.

| Start and return window | Returns | Exact XYZ point | Point changed within radius | Point changed beyond radius | Exact unit | Other |
|---|---:|---:|---:|---:|---:|---:|
| Bare, no updates | 28 | 2 | 7 | 13 | 2 | 4 |
| Bare, only K+1 | 23 | 2 | 6 | 11 | 2 | 2 |
| Paired, no updates | 579 | 16 | 21 | 226 | 184 | 132 |
| Paired, only K+1 | 463 | 12 | 18 | 150 | 168 | 115 |
| Recorded, no updates | 1,022 | 36 | 50 | 371 | 293 | 272 |
| Recorded, only K+1 | 600 | 25 | 32 | 182 | 187 | 174 |

Other bare results all retain a nonzero unit tag with a different snapshot point. For controls, other also includes tag or target class changes. Threshold comparisons use XY only. Exact equality includes Z and every named unit field.

## Counterexamples

In recording 8beb4370 the preceding target at ordinal 9,210 and returning order 9,235 match exactly across bare activation 9,230. The same recording has another bare activation at 102,152 between a point at 102,117 and a return at 102,158 beyond the radius. Both returns are one loop after activation with only one intervening order on K+1.

In 322 of the 463 narrow paired windows the earlier target differs from the paired target. The returning order matches the activation in 49 cases, the earlier target in one and neither in 272. In 3bc2e2c4 the unit at 89,526 changes at 89,535 just before manager 89,536. After order 89,537 the return at 89,541 restores the earlier snapshot. Thus even a complete match to the prior target on return can conceal an intervening switch.

Restricting to the same loop still leaves six point changes beyond the radius among ten paired point examples and 14 among 19 recorded point controls. Each set has one exact point match. No eligible bare return occurs in the activation loop.

These are observations about [returning orders](RETURNING_ORDERS_98858.md). They neither prove nor exclude reuse of the last visible target at activation. No inferred order is added.

## Reproduction

The receipt's examples contain loop delay and ordinals of the earlier target, comparison target, activation or issue, and return. A repeated ordinal means that one frame has multiple roles. Delay buckets cap at four loops. The distinct tables include both the three outcome counts and the joint earlier/paired classifications for the same windows.

```text
python activation_returns_98858.py TEN CONTROLS_JSON PUBLIC_FIXTURE_DIRECTORY OUTPUT
python -m unittest test_activation_returns_98858
```
