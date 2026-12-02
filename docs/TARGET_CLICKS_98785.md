# TEN unit clicks on build 98785

The private game stream adds 1,702 of the original 2,756 unit clicks. It now contains 20,609 of 104,257 recorded game inputs (19.77%). The continuous opening covers 33 inputs through loop 65. Full-match synchronization has 0 of 308 verified checks.

| Target | Admitted clicks | Evidence |
|---|---:|---|
| Ordinary primary hero | 1,356 | Original ten-player lobby, opening allocator and life history checked against deaths, levels and the map's historical respawn curve |
| Unit placed during map initialization | 333 | Map placements and startup script reproduce the initial tag, type and position. The original unit is alive before its first type change or retirement |
| First Dragon Knight | 13 | Placed statue, original activation and owner, and death confirmed by the second statue appearing 1,920 loops later |

Both rebuilt map packages preserve the GateOrder objects, regions, unit overrides, four relevant script bodies and all 172 opening placement predictions. On genuine 98785 Dragon Shire the stock map model matches all 170 loop-zero birth records at their physical byte offsets. Three native ten-hero openings with ten births and zero retirements match every predicted hero's owner, tick, type and tag. Rosters with additional actors show differences. Among the eight controls there are seven ordinary hero histories from TEN's roster types that match the death/level timer model through core destruction.

All 9,223 physical unit clicks across eight genuine 98785 recordings round-trip at their original game-stream offsets. Every tag resolves to a tracker generation using the 22-bit split, which is the unique split across each control. The current XML declares all 29 unit types in the TEN projection. Direct live-click examples exist for 22 of those 29 types. The remaining seven are Sonya, Nova, Tyrande, the level-two standalone cannon tower and three wall variants. Each historical click retains its player, loop and original game ordinal.

The 1,054 omitted clicks comprise 1,019 later allocations, 24 clicks after an initial placement changed type and 11 on a transition or inactive lifetime. The current shared unit catalog marks the morphed cannon tower as unselectable and untargetable. The emitted subset assumes the original match's deaths, activations and placement lifetimes on the historical-layout map. Playback remains unverified.

## Reproduction

Extract the two paths in `click-catalog-paths-98785.json` with `research/casc-98785/read_casc_98785.ps1`. Reuse the current hero and trigger extracts, catalog manifest, root-verified physical archives and 18,907-input parent from the earlier stages. The generator and verifier accept positional paths listed by `--help` and use the repository's existing protocol modules.

```text
python target_clicks_98785.py SOURCE GATE NEST COCKTAIL STOCK TRIGGER_DIR TIMER_JSON SHARED_ROOT HERO_ROOT HERO_MANIFEST PARENT CONTROL_DIR EXTRA_CONTROL_DIR NEW_PRIVATE_DIR --jobs 3
python verify_target_clicks_98785.py SOURCE RETAINED_R8 PARENT NEW_PRIVATE_DIR target-clicks-98785.json
```

Independent verification re-encodes all 20,609 candidate frames at their physical deltas and reproduces the parent stream after removing the 1,702 additions. It checks every original click against its 41810 physical bytes. The older partial R8 archive supplies an additional historical tag comparison. Two builds produced the identical 178,382-byte game stream with SHA-256 `1ee4171cca754fb2b3c56926815036da2485a2b60506195fb76b17f19791ded3`.
