# Four Dragon Shire recordings from build 98785

Three additional recordings have the same ordered sound descriptors as TEN through loop 64, including players and timing. All three have different first sound handles. Two even report the first sound at TEN's loop 68, but one uses `0x004a51d3` and the other `0x001d52d1`. The inputs constrain the announcer setup without selecting an instance number for the converted match. Across all four controls the physical check reproduced 4,342 sound frames through loop 1,024. [Four-replay comparison](../observations/dragon-control-cohort-98785.json)

| Match | First sound loop | First footman slot, generation | Last visible slot before the wave | Minimum interleaved retirement batches |
|---|---:|---|---:|---:|
| [27750](https://heroeslounge.gg/match/view/27750) | 68 | 184, 1 | 183 | 13 |
| [27769](https://heroeslounge.gg/match/view/27769) | 67 | 180, 1 | 179 | 15 |
| [27799](https://heroeslounge.gg/match/view/27799) | 68 | 181, 1 | 180 | 12 |
| [27808](https://heroeslounge.gg/match/view/27808) | 68 | 180, 1 | 179 | 14 |

In all four recordings the first six regular minions use consecutive fresh slots immediately above the visible high-water mark. The remaining 36 reuse gate blocker slots at generation two. At every one of the 42 wave positions the complete tag differs in at least one match, although the loop offset, type, owners and coordinates agree across all four stock matches. At 28 positions the full group of these fields also agrees with TEN. The projected TEN map restores the historical geometry and a later wave clock. The stock observations therefore add constraints on allocator models and leave the first target footman's tag open. [Restored map and tracker](BLAST_WAVE_98785.md)

Run `python dragon_control_cohort_98785.py ORIGINAL CONTROL1 CONTROL2 CONTROL3 CONTROL4` from the repository. The checker verifies the exact builds, root keys, map, input identities, physical wave frames and the independently decoded current sound frames. The retirement bounds assume the previously reconstructed allocation and list ordering. [Checker](../dragon_control_cohort_98785.py)
