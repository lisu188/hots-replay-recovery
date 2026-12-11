# Four hero descriptors for the first spatial checksum

The four heroes born before loop 64 have complete 12-byte descriptors on the ordinary creation path. This projection combines the four birth positions, owners, tags and radii with the selected live catalog type and the creation semantics recovered from build 98348. The actual build-98858 instance flags at insertion and the spatial accumulator at loop 64 remain unobserved. [Birth inputs](SPATIAL_BIRTHS_98858.md) · [Verification data](../observations/hero-spatial-flags-98858.json)

| Loop | Hero | Descriptor bytes, little-endian | Immediate handle if cell empty | Raw CRC after folding from zero |
|---:|---|---|---:|---:|
| 50 | Brightwing | `ac40d8030f003400000b0000` | `0x683d` | `0x59fe3b96` |
| 50 | Greymane | `ad80c9036c003400000b0000` | `0x69b1` | `0x71d62197` |
| 58 | Kael’thas | `aec0c9046c003600000d0000` | `0x6db1` | `0x8fbaa59b` |
| 58 | Anub’arak | `af80d8050d00340000110000` | `0x6835` | `0xbe8eae8f` |

Each raw CRC in the table isolates one 16-byte creation operation. Applying an operation to this match still needs the accumulator immediately preceding that insertion and the actual handle. The verifier cross-checks each fold against a bitwise implementation at three seeds.

## What determines the four flag bits

| Bit | Build-98858 data and recovered condition |
|---:|---|
| 28 | Each hero inherits Ground, ForceField and Pushable from StormBasicHeroicUnit, yielding `Collide=0x1102`. Across 5,518 current GameData XML members and the wells map, the collision modifier scan yields 48 disables and zero enables. No combination of those disables introduces a flying bit. The ordinary effective collision path gives zero. |
| 29 | Each hero has empty live and dead footprint links in both the active package set and the wider installed catalog set. The current catalog contains 203 named footprint declarations and one class default. The Galaxy UnitCreate route passes a null per-instance override in the recovered implementation. If the empty lookup misses and no other writer supplies a footprint, both identified setter paths leave bit 29 clear. |
| 30 | Each hero inherits a clear Missile flag. Builds 98348 and 98858 contain the same 71 unit-flag and 32 collision enumerators in the same order. Missile has index 19. The recovered descriptor uses this bit of the selected shared type. An actual missile and a flying-only unit exercise positive catalog cases in 98858. |
| 31 | The wells map's script and its 22 current included libraries have three recognized helper references for Hidden. None calls a hide-capable helper from the hero creation path. SpawnHero passes IgnorePlacement to CreateUnitsAtPoint2, which forwards its flags to UnitCreate. The recovered native request leaves the creation-hide bit clear. This yields zero for a fresh unit if an order, effect, registered native handler or other instance writer does not hide it before insertion. |

The verifier compared both entire official PE identities before matching the current enum tables and unwind neighborhoods. The descriptor's candidate 98858 function starts at RVA `0x9a7b70`. The current enum names and offsets are directly readable. The matching unwind metadata supplies a function location, and the historical code supplies the behavioral interpretation. [Footprint setter](OPENING_FOOTPRINT.md) · [Hide sources](OPENING_HIDDEN_BIT.md)

## Reproduce

Revalidate the 98348 XML cohorts using the original projection and the previously checked unit, footprint and collision archives. For 98858, read the 53 changed GameData XML members, the two changed include manifests and the current Galaxy libraries from the pinned local installation. Across the two intervening full MNDX deltas the 63 include manifests retain their original file set. The verifier checks each changed member's length and content key, the wells map, the prior birth receipt and the current PE. It writes the resulting public receipt to standard output.

```text
python hero_spatial_flags_98858.py PE_98348 STATIC_TEXT_98348 PE_98858 \
    CATALOG_98348_TSV CATALOG_98858_TSV PROJECTION_98348_JSON \
    UNIT_XML_ZIP MODIFIER_XML_ZIP FOOTPRINT_XML_ZIP CURRENT_CHANGED_XML_DIR \
    CURRENT_GALAXY_DIR WELLS_MAP SPATIAL_BIRTHS_98858_JSON \
    FULL_DELTA_98348_98785_TSV FULL_DELTA_98785_98858_TSV CURRENT_CHANGED_INCLUDES_DIR
```
