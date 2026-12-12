# A footprint lookup can change the spatial radius before insertion

The opening ledger uses the authored CUnit radius 4,096 for all 24 level-two and level-three town towers. The 98348 reference contains a second lookup that raises this radius to **4,608** if the ordinary construction path resolves the current eight-vertex footprint. In slot zero this changes the descriptor from `000003045800380000100000` to `000003055800380000120000` with bit 29 still unknown. The change affects both the radius field and the four-bit radius category. [Conditional descriptors](../observations/tower-owner-radius-98858.json)

## Two reads with different lifetimes

In the pinned reference, the loader saves the data owner in RBX at `0x97d893`. It passes that owner in R8 to `0x320a60` at `0x97d927`. This is the [registry construction path](TOWER_LAYER_98858.md). The same loader passes RBX in RCX to `0x9a3b80` at `0x97d976`. This second pass iterates the Unit rows from root offset `0x2a0`, checks each candidate's owner at `+0x18` against the saved pointer, and calls `0x9a2c30` on a match.

The second pass reads the live `+0x5f8` link, uses the same hash seed and calls the same registry lookup at `0x9a2d95`. A miss bypasses the raise. On a hit it reads the footprint's `+0x409c`, rounds up to a multiple of 256, compares against the selected unit row's `+0xf0`, and stores the larger value at `0x9a2e04`. The bound field is explicitly named Radius in the registration ending at `0x59465e`. The row selector follows the tagged type's low five bits through `+0x70`. A later computation also rounds the row's radius to a multiple of 256.

The separate unit-view pass at `0x97b5dc` has an earlier skip at `0x97b0e0` when the tagged reference at the enclosing object's `+0xb0` is null after masking. A radius change therefore needs its own evidence even if the derived view's live pointer at `+0x8a0` remains unknown. Evidence for one read alone cannot establish the second.

## Conditional numeric result

The shape constructor at `0x98afc0` copies the shape beginning at `+0x160` and its paired coordinates. From `0x98b78c` it takes the largest sum of squared coordinates, calls the integer square-root routine at `0x30b960`, then increments until the square covers the maximum. The resulting integer replaces the candidate shape radius at `+0x409c`.

Both current tower unit records specify Radius 1 and the live link `Footprint2x2ContourBlockLOS`. The current shape has eight vertices. In 4,096-unit fixed point each has absolute coordinates 2,048 and 4,096 in either order. The maximum squared distance is 20,971,520. Its floor square root is 4,579. The covering radius is 4,580, which rounds up to 4,608. The verifier compares a bounded bitwise root reconstruction with the independent integer square root and checks a square-distance boundary. This calculation assumes the observed offsets reach the active shape unchanged.

The complete 98348 executable, recovered static text, current executable, current catalog inventory and original descriptor ledger are pinned. The seven mapped 98858 raw instruction windows differ from the reference. The active owner, successful lookup, selected row, persistence of the raised radius and descriptor at insertion remain unresolved. The earlier baseline is conditional on the authored radius surviving postprocessing. These 24 conditional values supply an alternative for future simulation and leave every sync marker open.

```text
python tower_owner_radius_98858.py PE_98348 STATIC_TEXT_98348 PE_98858 INDEX_98858 UNIT_ZIP FOOTPRINT_ZIP CHANGED_XML PLACEMENT_LEDGER
```
