# Terminal player digests on build 98858

Conditional on TEN's recorded primary-hero deaths, team levels, core destruction and qualified talent selections, the sparse stream contains 11 tracker frames at loop 19,634. Ten report time spent dead and one reports Nova's complete terminal talent list. The 1,321 bytes have SHA-256 `34f5d63c5e412486c24970ccd828d94dd36c6e18bd4d48770f6e48ff26c7420d`. The first sparse delta is relative to loop zero. In a full tracker the interleaved XP digests and any optional statistics must be placed before calculating the actual frame deltas. [Tracker receipt](../observations/terminal-player-stats-98858.json)

The talent producer emits player ID, current primary-unit type, team level, win or loss, the candidate map's script identifier and the known tier choices in order. The generation-specific unit history identifies the primary hero even when the player owns a decoy. The losing core and the lobby supply faction and outcome. Seven independent current Dragon Shire recordings supplied 70 terminal talent digests containing 489 choices. The reconstructed fields matched every observed frame byte, including one player with only six choices. [Talent controls](../observations/terminal-talents-98858.json)

TEN has 28 confirmed target choices across the ten players. Nova has all seven. For the other nine, the output retains only confirmed leading tiers and explicitly enumerates the 42 unresolved tiers. The independent audit compared all 70 original selector/award pairs by player and ordinal, joined the original working-set scoreboard and match results, and rejected four altered projections. [Verifier](../audit_terminal_talents_98858.py)

The ten target `TimeSpentDead` score cells use the working-set slot and the reconstructed accumulator. Combined with the earlier three score columns, there are now 40 conditional scalar values. The cell timestamp and all ten terminal XP digests remain unresolved. The ten death-statistic byte slices have a separate comparison against physical target recordings. [Time spent dead](TIME_SPENT_DEAD_98858.md) [Other score columns](MATCH_STATISTICS_98858.md)

```text
python terminal_talents_98858.py ORIGINAL WELLS_MAP GALAXY TALENT_REPORT AWARDS_DIR DISPATCH_REPORT TALENT_OUTPUT NATIVE_DRAGON_REPLAYS...
python audit_terminal_talents_98858.py ORIGINAL TALENT_REPORT TALENT_OUTPUT
python terminal_player_stats_98858.py ORIGINAL DEATH_REPORT DEATH_STREAM TALENT_OUTPUT TERMINAL_OUTPUT
```
