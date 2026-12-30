# TEN terminal summaries from 51 assigned choices

[Choice summaries](../observations/terminal-talents-51-98858.json) · [Player records](../observations/terminal-player-stats-51-98858.json) · [Reversal](../observations/audit-ten-terminal-talents-98858.json)

The [locust variant](TEN_LOCUST_MAP_98858.md) supports six full seven-choice summaries at the conditional dispatch loop 19,634. Players 2, 9 and 10 join 3, 5 and 6. The four other players have nine assigned choices between them. Their 19 missing fields remain explicit in a separate private file. No incomplete summary goes on the wire.

The [builder](../ten_terminal_talents_98858.py) checks the map script and the Galaxy producer. It compares all 51 event 110 records with the [audited purchases](TEN_LOCUST_TALENTS_98858.md), the corresponding awards one tick later and the source ordinals. Seven pinned 98858 Dragon Shire recordings reproduce 70 summaries with 489 filled talent fields. The [scoreboard check](../audit_terminal_talents_98858.py) independently verifies the historical assignments through slot positions, the original score and the 70 historical awards. Its four altered cases fail.

* The six separate talent records take 3,200 bytes. Removing the ten new purchases restores the 1,629-byte [earlier stream](../observations/terminal-talents-41-98858.json) and partial data.
* The [combined stream](../terminal_player_stats_98858.py) contains ten time-spent-dead records and six summaries, totaling 4,023 bytes. The [inverse](../audit_ten_terminal_talents_98858.py) removes just the three new frames without rewriting any retained frame. The older 2,452-byte stream, its 1,323-byte offset table and all ten death score cells match byte for byte. Four changes to frame order, length, count and timing are rejected.

This is a sparse subset at the historical clock. The four remaining summaries, all ten XP digests, the final score sample time and the full target timeline are still unknown. No target synchronization value or native playback is verified.

## Reproduction

Use the [51-choice private folder](TEN_LOCUST_TALENTS_98858.md), the matching locust map, the extracted trigger library and the seven control files whose digests appear in the summaries above. DEATH is the detached stream described in [the time-spent-dead report](../observations/time-spent-dead-98858.json). Both target folders must be new.

```text
python ten_terminal_talents_98858.py TEN LOCUST_MAP LIBRARY observations GROUP51 SUMMARIES SEVEN_CONTROLS
python terminal_player_stats_98858.py TEN observations/time-spent-dead-98858.json DEATH SUMMARIES BATCH
python audit_ten_terminal_talents_98858.py TEN observations BATCH
python -m unittest test_ten_terminal_talents_98858
```
