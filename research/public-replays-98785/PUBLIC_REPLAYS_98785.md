# Heroes Lounge replay controls for build 98785

The eight complete tournament archives below carry build, base build and data build 98785, and the same 16-byte NGDP root, `3df8639047d04a9cdb8b3afdae20a3d8`. [The replay receipt](verified-public-replays-98785.json) lists their full SHA-256 digests, public download URLs, lengths, member hashes and map handles.

| Archive SHA-256 prefix | Map | Game events | Tracker events | Sync records |
|---|---|---:|---:|---:|
| 15a6c828 | Garden of Terror | 110,783 | 5,660 | 206 |
| 1cd9a1f8 | Tomb of the Spider Queen | 119,791 | 9,772 | 235 |
| 373c6f94 | Garden of Terror | 119,519 | 7,046 | 236 |
| 5cb12413 | Dragon Shire | 206,433 | 9,822 | 341 |
| 6d807d51 | Infernal Shrines | 165,540 | 13,008 | 320 |
| 7e4a58a2 | Garden of Terror | 271,250 | 12,023 | 437 |
| 9d043256 | Infernal Shrines | 136,461 | 10,814 | 313 |
| fcc27fd1 | Volskaya Foundry | 280,309 | 13,407 | 420 |

Across all eight archives, the verifier reproduced the exact bytes of the header, details, init data, game events, tracker events, message events and sync events. The pinned 96477 named schema covers all 1,410,086 game frames. The independent 22-ID codec reproduced 1,356,567 of these frames across contiguous supported spans. The receipt records the remaining frames by event ID. The details encoder reproduced the eight original members when it emitted the root fields in ascending physical tag order. All eight differed when encoded in the named schema's declaration order.

## Evidence for TEN_GREYMANE

The Dragon Shire match supplies an authentic same-map comparison for the opening sound descriptors, with six EU map handles, map checksum 886294905 and mod checksum 2205785326. Its own 341 sync records belong to that match. Deriving corresponding checksums for TEN requires TEN's converted simulation state. [Dragon Shire scorecard](https://heroeslounge.gg/match/view/27750)

The opening selection records join each single selected unit tag to its living, player-owned tracker birth. Matching physical frames give unit links 468 for Anub'arak, 470 for Brightwing, 614 for Greymane and 632 for Kael'thas. Each had subgroup priority 15 and intra-subgroup priority 1. The source receipt lists the tick, unit tag and frame SHA-256 for each occurrence.

[The first-talent receipt](physical-talent-controls-98785.json) pairs all 80 players' first selection inputs with their own first tracker purchase awards. In the Infernal Shrines archive `9d043256`, Abathur selected index 1 at loop 1808. The next loop awarded `AbathurMasteryEnvenomedNestsToxicNest`. Greymane's Viciousness (2) and Perfect Aim (1) also have physical current-build examples. [Abathur scorecard](https://heroeslounge.gg/match/view/27774)

## Reproduce locally

Use Python 3.11 with the recovery repository modules on `PYTHONPATH` and the official `heroprotocol` package supplying the hash-pinned protocol96477 schema. Obtain the eight archives from the receipt, then pass their paths as separate arguments. The programs need read access to these files only. A fresh output filename preserves previous results.

```text
python verify_public_replays_98785.py --out verified.json <eight replay paths>
python physical_talent_controls_98785.py --out talents.json <eight replay paths>
```
