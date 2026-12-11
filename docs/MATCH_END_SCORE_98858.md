# End-of-match score dispatch on build 98858

If the losing Dragon Shire core dies at TEN's original loop 19,521, the current terminal score dispatch is expected at **19,634**. In the original build 41810 the ten player digests occurred at 19,634 and the scoreboard arrived at 19,650. Copying that dispatch loop would place the current event sixteen loops late.

The current core-death trigger starts the winning-team action. This waits two game seconds for the camera pan, then five for the core animation, before it calls game over and sends the player digests. The measured interval from the physical core death to the digest batch is 113 loops in TEN and all seven native Dragon Shire recordings. Across all 24 native controls a score frame immediately follows the ten players' terminal digests at that same loop. In 23 the dying unit was recorded as `KingsCore`. The remaining control was played on Alterac Pass. [Original and current measurements](../observations/match-end-score-98858.json)

Earlier score frames occurred nine times. One recording has a second score five loops after the terminal batch. The last tracker event can also be a position update. Neither the first score, the last tracker event, nor the original score delay uniquely identifies the current terminal dispatch.

The independent decoder check covered 45,310 individual cells in 34 native scoreboard frames. Every cell in a given frame shared its timestamp. In one Towers of Doom recording all 1,330 cells had time 1,007 at loop 16,217, where integer division by 16 gives 1,013. The per-cell target time remains unknown. No complete score frame is emitted. [Independent verifier](../audit_match_end_score_98858.py)

```text
python match_end_score_98858.py TEN_ORIGINAL GALAXY_EXTRACTION COMMAND_CHAIN_RECEIPT REPORT NATIVE_REPLAYS...
python audit_match_end_score_98858.py REPORT TEN_ORIGINAL NATIVE_REPLAYS...
```

The terminal dispatch can be included in the partial ZIP using `--match-end-score REPORT`.
