# Terminal time spent dead on build 98858

On TEN's recorded schedule of primary hero deaths and team levels, the current Dragon Shire rules produce ten complete `EndOfGameTimeSpentDead` frames at the projected terminal digest loop 19,634. All ten values differ from their build 41810 counterparts. Their concatenated detached payload is 823 bytes with SHA-256 `e21ca357e599c38436fcfcd733be43a303d32820dc74d58816f77dc21dbe6275`. Each frame has a zero loop delta from that player's immediately preceding XP digest. The ten death frames occupy separate positions in the terminal player batches. [Measurements and per-frame hashes](../observations/time-spent-dead-98858.json)

| Player | Character | Primary deaths | Current seconds |
|---:|---|---:|---:|
| 1 | Brightwing | 3 | 98 |
| 2 | Anub'arak | 5 | 198 |
| 3 | Greymane | 5 | 162 |
| 4 | Kael'thas | 4 | 157 |
| 5 | Nova | 2 | 49 |
| 6 | Greymane | 7 | 264 |
| 7 | Kael'thas | 9 | 341 |
| 8 | Tyrande | 4 | 184 |
| 9 | Abathur | 1 | 59 |
| 10 | Sonya | 7 | 261 |

The standard death handler tests the dying unit against the player's primary hero. It excludes hallucinations and heroes with special death behaviors, including Abathur's Ultimate Evolution copy. It looks up the current unit level in the ordinary 30-level time table. Starting the respawn timer immediately adds its full duration to the player's accumulator. The terminal statistic serializes that accumulator as a fixed-point value with 4,096 units per second. The same producer updates the named score value. The individual scoreboard timestamp is a separate dependency. [Producer and replay verifier](../time_spent_dead_98858.py) [Terminal score timing](MATCH_END_SCORE_98858.md)

All 47 original deaths join an opening primary unit's index and generation to the matching player's death notice one loop later. No relevant player's level transition falls within one loop of their unit death. This pairing excludes Nova decoys and Abathur copies from the ledger. The calculation uses the level at unit death. The verifier reads historical terminal values only to check that each independently generated result differs. Replaying a changed simulation may produce a different death or level history.

The 24 current recordings include 19 with at least one of TEN's heroes. All 29 represented players have byte-identical reconstructed terminal death frames and matching score-column values. They cover Brightwing (10), Anub'arak (9), Greymane (5), Kael'thas (3), Tyrande (1) and Sonya (1), with 76 deaths in total. The Nova and Abathur projections rely on the standard primary-unit rule and the original physical death/tag pairing. As a broader falsification check, applying only the ordinary table to all 240 players' death notices reproduces 238 terminal values. Both exceptions are Diablo, who has a separate soulstone timer. [Control measurements](../observations/time-spent-dead-98858.json)

### Respawn timing changes the recorded life history

Among those 76 control deaths, 65 have a tracked revival before the recording ends. For an uninterrupted standard timer with nominal expiry `E = death loop + 16 × timer seconds`, 62 revivals occur at E and 3 at E+1. The second offset is an empirical observation. The game-over and special-respawn checks can prevent a revival. The accumulator already includes the full initial timer in each case.

Of 45 matched TEN death/revival pairs, 12 fall on the nominal current expiry, 11 historical revivals precede it, and 22 follow it. The original also has two unpaired deaths. Tyrande dies at loop 18,489 with a current 59-second timer. Its nominal expiry is 19,433, 88 loops before core destruction at 19,521. Sonya dies at 18,919 with a nominal expiry of 19,863, 342 loops after the core. The first case exposes a new window for hero activity. The second contributes a full 59 seconds even though the game-over guard would suppress the timer's normal revival. A faithful conversion consequently requires independent checks of commands and simulation state across the changed windows.

### Reproduction

The replay-path manifest maps the original and the 24 current SHA-256 keys to locally supplied archives. The cohort is pinned by the existing command-chain receipt. The optional interval ledger contains all 47 death levels, tags, recorded resurrection loops and conditional current bounds. Its SHA-256 is `2e1c71cdce32133d20f7cb754ef7dfdd5ab977acb5d535fc127883560c20ed73`. The output paths must be fresh.

```text
python time_spent_dead_98858.py GALAXY_MEMBERS_ROOT CURRENT_CATALOG_TSV WELLS_MAP COMMAND_CHAIN_FINAL_JSON REPLAY_PATHS_JSON DETACHED_BIN --intervals PRIVATE_LIFE_INTERVALS_JSON --report MEASUREMENTS_JSON
```
