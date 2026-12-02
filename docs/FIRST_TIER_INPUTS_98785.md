# TEN's first ten talent purchases on build 98785

The original game stream contains each player's first selection between loops 86 and 1216. The 41810 hero trees identify the purchase from its recorded selector. For each of the ten players the independent original tracker first awards that purchase on the next loop. Both source frames were re-encoded at their physical deltas and matched the original bytes.

The target projection reads eight actual 98785 hero catalogs, shared talent definitions and the HeroData and TalentData overrides in the 2,206,738-byte custom Dragon Shire map with SHA-256 `0aecf5c80bce7b34581e0ba4665cd5cbfb76910d9f7bd3f546ef253efa1e4d35`. The current GameLib maps the selected column to the catalog link used by the award emitter.

| Player | Hero | Selection loop | Source selector | Target selector | Target purchase |
|---:|---|---:|---:|---:|---|
| 6 | Greymane | 86 | 3 | 2 | Viciousness |
| 2 | Anub'arak | 102 | 0 | 0 | Extended Spikes |
| 5 | Nova | 133 | 3 | 3 | Covert Ops |
| 1 | Brightwing | 148 | 0 | 0 | Unfurling Spray |
| 10 | Sonya | 200 | 0 | 1 | War Paint |
| 3 | Greymane | 241 | 1 | 1 | Perfect Aim |
| 7 | Kael'thas | 354 | 2 | 2 | Mana Addict |
| 8 | Tyrande | 364 | 2 | 2 | Seasoned Marksman |
| 9 | Abathur | 681 | 3 | 1 | Envenomed Nest |
| 4 | Kael'thas | 1216 | 2 | 2 | Mana Addict |

Across eight stock replays, seven initial picks from the relevant heroes passed a physical input and tracker check. An independent census of all 80 players in these eight replays agreed on all seven input ordinals, loops, selectors, identifiers and award ordinals. Four distinct stock picks cover five TEN players, including the two Kael'thas players. Anub'arak, Nova, Brightwing and Tyrande use map-overridden first-tier slots. Sonya's stock selector is present in the catalog and has no same-choice replay in this set. The historical Sonya identifier is `BarbarianMasteryWarPaint` and the target emits `BarbarianWarPaint`.

| Private result | Rows | Bytes | SHA-256 |
|---|---:|---:|---|
| Combined sparse game inputs | 17,640 | 141,275 | `2d49de99a16cf7db15dbff1e37a87c8a9110fde1865c870b33f4630a361bfb58` |
| Source ordinals, absolute loops and event IDs | 17,640 | 290,200 | `6892540c948a5ef5449143787f2ea7e99a3e74dbbdf26669286d106e6528415d` |
| First-tier tracker awards in isolation | 10 | 1,067 | `358190ed4bd72212265ecf94e8c266c4fd829942dfd2927497862063120f8c9c` |

The two game codecs agreed after reparse. Removing the ten new rows and recomputing deltas regenerated the 141,205-byte parent stream exactly. Two runs produced the same three files and receipt. The continuous opening still ends at loop 65, with 33 records and 701 bytes. There are 86,617 source input records outstanding. All 308 target sync records remain unverified. The ten projected awards depend on the modeled opening ownership, tier availability, callback ordering and the effects of the reconstructed map.

To reproduce, put the opening scripts and the recovery repository on the Python import path and invoke `first_tier_inputs_98785.py --help` for the eleven positional paths. The original, catalogs, custom package, opening model and sparse parent are pinned by digest. The output must be a fresh directory.
