# Which tower row receives the radius update?

In the pinned 98348 reference, the [footprint radius pass](TOWER_OWNER_RADIUS_98858.md)
selects **slot 16** of the unit's table at offset `0x70`. On the packed-entry
expansion path, 17 slots initially point to the same payload. This explains
how one write can affect every slot. A direct entry or a later split requires
separate evidence. The two candidate radii remain 4,096 and 4,608 for the
24 towers. No synchronization marker or additional descriptor bit is asserted.

## Installed declarations

The [98858 catalog scan](../observations/tower-owners-98858.json) checked the
length and content key of all 5,518 installed GameData XML members. The one
named `Footprint2x2ContourBlockLOS` declaration is in HeroesData. Of nine
`TownCannonTowerL2` and twelve `TownCannonTowerL3` declarations, one per
type in HeroesData sets Radius, Footprint and PlacementFootprint. The other
19 declarations carry only the ID attribute and omit these three direct
fields. Thus no second physical declaration directly supplies different
geometry in this scan. Other fields, upgrades, scripts, external map data and
load order can still affect the active object. In particular a common module
path does not establish equality of the owner pointers at `+0x18`.

## Reference control flow

All RVAs here refer to 98348. The [row verifier](../observations/tower-row-selector-98858.json)
pins the original text and both executables.

1. The owner-filtered unit loop tests bit zero of the table entry at
   `0x9a3bce`. A set bit selects expansion through `0x1607b10` on entry
   minus one. The resolved pointer then passes a null check and the owner
   comparison at `0x9a3bee`.
2. The call at `0x9a2c67` passes tag 16 and a zero fourth argument.
   At `0x201a139` a null pointer or a set bit zero **in the resolved
   object's first byte** yields a tag-only result. That result fails the
   masked-pointer check. Otherwise `0x201a5a0` replaces the low five pointer
   bits with 16. The two bit tests use different operands.
3. If the expansion descriptor's unsigned dword at `+0xb8` is positive,
   the code at `0x1607ee7` installs the row table. Its first 17 pointers
   all receive the table address plus `0x98`. The two following 64-bit fields at
   offsets `0x88` and `0x90` are cleared. The radius write at `0x9a2e04`
   therefore reaches every still-aliased slot. Both candidate radii are
   multiples of 256, so the equality branch at `0x9a2e6a` skips the second
   radius write.
4. The raise sets the changed flag in R15B. On a changed return, the
   caller resolves a still-tagged table entry via `0x1608180`. That routine
   checks the old tag before replacing the primary pointer and writes the
   secondary pointer. The subsequent call at `0x9a3c25` enters a packing
   routine. For a positive descriptor field at `+0xb8` its gate checks
   `table[17] == 0` and `table[i] == table[0]` for indices 0 through 16.
   This corroborates the alias count independently of the unrolled stores.

The 98348 tag helper at `0x201a5a0` has seven possible 98858 unwind matches
using five entries, five using seven entries and one using nine entries
(`0x201d810`). All seven mapped functions differ in their first 16 raw bytes
from the reference text. The unwind matches locate candidates only. Successful
registry lookup, owner equality, entry representation, persistence at
insertion and equivalent current instructions remain unproved.

## Reproduce

Use the local reader and inputs from [the first tower scan](TOWER_LAYER_98858.md).
The scan writes only temporary files into the supplied scratch directory.

```text
python scan_tower_owners_98858.py READER_PS1 INDEX_98858 CASCLIB_DLL INSTALL_DIR SCRATCH_DIR
python tower_row_selector_98858.py PE_98348 STATIC_TEXT_98348 PE_98858
```
