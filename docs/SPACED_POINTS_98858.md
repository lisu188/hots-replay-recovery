# Complete point runs after a three-loop separation

[Generator](../spaced_points_98858.py) · [Branch receipt](../observations/spaced-points-98858.json) · [Controls](SPACED_POINT_CONTROLS_98858.md) · [Independent audit](../observations/audit-spaced-points-98858.json)

Seven ordinary point orders in the [25,819-input baseline](CHECKPOINT_25819_98858.md) now have all 75 associated point updates and seven closes. The 82 new type-104 and type-103 records gain only the sequence field. All aim coordinates, ticks and users are preserved.

## Assignment

Apply the [ordinary close](ORDINARY_CLOSURES_98858.md) key and state-two rules. Additionally require the immediately preceding event in the filtered per-user history to be a state-zero close at least three loops before the issuer. Require at least one keyless 104 and no unit update or other tracked event between the issuer and its close. A key can have no other projected references. Every pre-existing support record must agree in full. No close is emitted for a partial run. The later state-two record and its optional target remain outside this branch.

The [control audit](../observations/spaced-point-controls-98858.json) observed zero wrong keys among 466,956 updates in 151,663 modern intervals. A two-loop separation produced three wrong assignments. These controls support the stricter rule. They cannot directly reveal keys absent from the source.

## Geometry and actor lifetime

The selected hero belongs to the issuing player and remains in one uninterrupted living state through the close. None of the seven intervals crosses a conflicting normal-revival window. Three runs belong to Sonya, two to Greymane and two to Kael'thas.

The map bounds and synchronous height map agree byte for byte between the two map packages. Every aim coordinate is in bounds. Terrain samples at all recorded points agree across packages. The smallest consecutive squared XY displacement is 74,656, above the [65,536 boundary](POINT_THRESHOLD_CONTROLS_98858.md). Z is excluded from that distance check.

Aim height can differ from sampled ground height. In 73 updates the signed difference from X-first terrain interpolation ranges from −1 to +15. Two updates at source ordinals 94,506 and 94,507 are higher by 7,757 and 7,840 respectively. Their existing issuer at ordinal 94,491 is higher by 7,819. These points are near the starting platform. The reason for the elevation and its effect on simulation are unresolved. The converter preserves the exact recorded XYZ throughout.

```text
python spaced_points_98858.py TEN GATE WELLS LIFE_INTERVALS INPUTS25819 FRESH
python -m unittest test_spaced_points_98858
```

Use the same gate and attackable-well packages as the earlier point branches and the normal revival evidence supplied to `input_revive_windows_98858.py`. Two runs produced the same 1,256-byte sparse wire, 1,441-byte ledger and seven sets of source ordinals. All supporting frames reproduce the source bytes. Named and native-format codecs agree on the new records.
