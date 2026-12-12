# First tower terrain and footprint registry

The 154 unresolved opening placements cover 37 types. All 154 inherit the authored mover `Ground` in the 98858 Core, HeroesData and adapted map catalogs. Adding the broader unit cohort, excluding the existing Try Me overlay exclusion, gives the same mover result. This resolves the choice of authored layer in the ordinary reference path. It leaves the active footprint bit and the first sync marker open. [Per-type measurements](../observations/opening-movers-98858.json)

## Terrain at recomputation

A separate scan read all 5,518 installed GameData XML members, 79,275,585 bytes, under root `38e51a5494abb1b49d61d36343cf9ec3`. It checked each content key and length. The 18 selected declarations include the CUnit mover default, the CMover height-map default, the named Ground mover, the first tower and its parent. The adapted map contributes no competing declaration for that chain. The defaults are both Ground. The named mover is CMoverAvoid. [Physical catalog scan](../observations/tower-catalogs-98858.json)

Both PEs give Ground the EHeightMap value 2 and CMoverAvoid the class ID 1. In the 98348 reference, the CUnit mover link is at `+0x88`. The bound mover's height field at `+0x98` follows from payload offset `0x90` and reflected offset 8. The ordinary controller factory tests the class bit in a registration mask. The three identified registration writes select classes 3, 4 and 5, so class 1 fails this test under that registration state. Other registration states would require their own evidence. [Layer and factory proof](../observations/tower-layer-98858.json)

With the authored layer bound and stable terrain samples, `h = g` in the [relative-height calculation](FOOTPRINT_ACTIVATION_98858.md). In the absence of signed overflow, `max(b + h, min(b, 0) + g) - h = b`. A controller also recovers `b` directly. This removes the alternate-height case for the ordinary Ground configuration, conditional on stable type, binding and coordinates.

## Where a live handle comes from

In each PE, three independent 86-entry table prefixes agree on Footprint ID 33 and Unit ID 83. The CFootprint class descriptor also carries 33. All instruction addresses below refer to the pinned 98348 text. Five-entry unwind neighborhoods identify candidates in 98858. At all 15 checked sites the current 16-byte raw windows differ from the historical reference. [Static registry evidence](../observations/footprint-registry-98858.json)

1. The load path at `0x97d915` passes the global root at `0x3388b18` to `0x320a60`. At `0x320dd1` the latter selects the registry pointer at root offset `0x5f0` and passes it and the current data owner to `0x98a730`.
2. The enumerator uses root offset `0x110`, matching the footprint catalog slot. Its loop checks the entry, its owner pointer at `+0x18` and a typed reference. At `0x1607af0` it resolves the row via its word at `+2` and the table reached through `+0x68` then `+0xa0`. The name is read through the resulting row's `+0x30` then `+0x18`, with an empty-name fallback. The owner check can skip a physical declaration.
3. At `0x98a841` the enumerator calls `0x98a3f0`. It queries the old entry, allocates a new one and either copies the existing name and key or constructs them using the seeded hash. The fresh path stores the hash at entry offset `0x18`, uses a node at `+0x20`, and stores the owner at `+0x28`. The bucket selector is `hash & (capacity - 1)`. The writer stores the linked node before it returns to the separate shape constructor. An owner-specific removal path calls `0x98a8b0` at `0x320fe5`.
4. The unit pass at `0x9a38a0` uses root offset `0x2a0`, matching the Unit catalog slot. It clears the derived view, then passes shared type `+0x898` to `0x9a0080`. That routine reads the live link at `+0x5f8` and calls the same registry lookup at `0x98c5a0` using the same hash seed. For a byte-identical name, matching length and hash, the success path at `0x98c717` returns the entry. A miss returns zero. The result store at `0x9a01cf` is at shared type `+0x8a0`, exactly the view `+0x888` plus the live field `+0x18` read at `0x99ac51`.

The current HeroesData tower has exactly one matching `Footprint2x2ContourBlockLOS` declaration in its footprint catalog. The reference hash of the authored ASCII bytes is `0x09fe587b`. The complete modeled catalog cohort contains 158 distinct named footprints with no collisions under that hash. Thirty distinct live names serve the 154 placements. Both XML identity and the registry writer are necessary to connect a catalog reference to the derived pointer.

The remaining registry condition is whether the resolved owner and name enter the active registry and survive until the type pass. On the first tower the ordinary live path also needs the correct selected type, life flag and empty instance override. The exclusions at unit offsets `0x4c`, `0x3c`, `0x41`, `0x3f` and `0xa3`, followed by persistence through insertion, still need verification. No target bit or sync marker is assigned here.

## Reproduce

Use the same pinned catalogs, source archives, changed XML tree, Galaxy libraries and placement ledger as the [opening spatial verifier](SPATIAL_REGISTER_98858.md). The first command uses the local CASC reader in `research/casc-98785` and a temporary directory outside the installation. Each verifier emits aggregate JSON to standard output.

```text
python scan_tower_catalogs_98858.py READER_PS1 INDEX_98858 CASCLIB_DLL INSTALL_DIR SCRATCH_DIR
python tower_layer_98858.py PE_98348 STATIC_TEXT_98348 PE_98858 TOWER_CATALOGS_JSON WELLS_MAP
python opening_movers_98858.py PE_98858 INDEX_98348 INDEX_98858 PROJECTION_98348 UNIT_ZIP MODIFIER_ZIP FOOTPRINT_ZIP CHANGED_XML GALAXY_DIR WELLS_MAP DELTA_98785 DELTA_98858 INCLUDES_DIR PLACEMENT_LEDGER
python footprint_registry_98858.py PE_98348 STATIC_TEXT_98348 PE_98858 INDEX_98858 UNIT_ZIP FOOTPRINT_ZIP CHANGED_XML
```
