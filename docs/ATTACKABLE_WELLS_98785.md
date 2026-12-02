# Healing well lifetimes in TEN and build 98785

The original match records eight independent healing-well deaths. Seven wells died while their associated fort or keep was still alive. The eighth survived its own keep by 273 simulation loops. A separate 98785 Dragon Shire map candidate restores explicit well targetability and removes the dedicated hall-death subscription. The existing Concentrated Blast map and projected input stream retain their original identities. [Original and current replay measurements](../observations/well-lifetimes-98785.json) [Candidate archive checks](../observations/attackable-wells-map-98785.json)

| Source or control | Well deaths | Deaths on the same loop as a hall on the same team |
|---|---:|---:|
| TEN, 41810 | 8 | 0 |
| Four genuine 98785 Dragon Shire replays | 22 | 22 |

The original map registers twelve rectangular town regions. Joining the placement coordinates and team to the corresponding region gives exactly one well and one hall for every town. The independent reader checked all six original hall-death loops and town IDs against their recorded tracker statistics. All six level-two wells died before their respective fort. The level-three well in town 1 died while its associated keep was alive. The level-three well in town 11 died 273 loops after the destruction of its keep. [Town placement and tracker audit](../observations/attackable-wells-independent-98785.json)

Sonya issued three Seismic Slam commands targeting the level-two well in town 4, region 13. Their original ordinals are 58021, 58044 and 58209, at loops 10084, 10090 and 10113. All three target source slot 124, generation 1, corresponding to map object 1610 at (97.5, 49.5). The original tracker credits a `MercLanerRangedMage` with that well's death at loop 10145. The associated fort in slot 48, generation 1, died at loop 13050. The 2,905-loop separation establishes that the well could die independently. The three input records establish Sonya's attempts. Their damage and success remain unknown.

The TEN archive dates the match to April 12, 2016 UTC. On May 17, 2016 Blizzard converted a quarter of healing-well health into a shield. In December 2021 Blizzard made wells invulnerable and linked their destruction to nearby forts and keeps. The current stock library registers a dedicated hall-death callback, resolves the dying hall's town, enumerates its registered structures, and kills its surviving linked well. [May 2016 live patch](https://news.blizzard.com/en-us/article/20120032/heroes-of-the-storm-patch-notes-may-17-2016) [December 2021 live patch](https://news.blizzard.com/en-us/article/23754896/heroes-of-the-storm-live-patch-notes-december-7-2021)

## Candidate map

The builder adds two records to the map's UnitData for `TownMoonwellL2` and `TownMoonwellL3`. Both clear the Invulnerable unit flag and remove inherited behavior slots 3 and 4, `StructureInvulnerability` and `PermaInvulnerable`. Blizzard's Deadman's Stand catalog supplies this exact three-field edit for these same unit types. Its full contents match the build-98785 catalog index by length and content key. The candidate also removes one registration line from the map's custom GameLib initializer. Town initialization and the general hall-death handler still run through their original registrations. [Physical member and effective-field results](../observations/attackable-wells-map-98785.json)

The 98785 shared catalog assigns the two well types 550 and 700 starting and maximum life. Neither well, their shared parent nor the two inspected unit defaults declare starting shields, shield capacity or regeneration. The April life totals and exact damage timing are unresolved. The candidate preserves the native life fields, targeting restrictions on minion aggro, area damage and skillshots, and all other well fields. Some original wells were killed by minions. Their damage and target-selection paths require additional evidence. The alternate mode's life and shield values were excluded.

The separate candidate is 2,240,899 bytes, SHA-256 `3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e`. Two builds produced identical archives. The two changed members are UnitData.xml and MapScript.galaxy. All 71 other content members are byte-identical to the 2,226,033-byte parent, SHA-256 `7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79`. Input projection on this candidate requires explicit rebinding. Historical combat, replay synchronization and client playback remain unverified.

## Reproduce

Run the lifetime comparison with TEN, the Concentrated Blast map and the four current Dragon Shire references. The stored SHA-256 values bind each physical input. The public builder consumes the 98785 core, shared and Dragon Shire unit catalogs, the Deadman's Stand unit catalog, the MNDX catalog index, shared behavior catalog and GameLib. Each listed catalog has a checked size and hash. Supply a fresh output file and the pinned StormLib used by the earlier map builders.

```text
python well_lifetimes_98785.py TEN BLAST DRAGON_1 DRAGON_2 DRAGON_3 DRAGON_4 > well-lifetimes-98785.json
python build_attackable_wells_98785.py BLAST CORE_UNITS SHARED_UNITS DRAGON_UNITS DEADMAN_UNITS CATALOG_INDEX SHARED_BEHAVIORS GAMELIB well-lifetimes-98785.json FRESH_MAP --stormlib STORMLIB
python verify_attackable_wells_98785.py BLAST FRESH_MAP TEN well-lifetimes-98785.json
```
