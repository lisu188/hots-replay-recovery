# Ordinary point orders recorded after primary hero death

The 24 native build 98858 recordings contain **80** ordinary point-order events with flag `0x80108` recorded one to five loops after the selected hero's physical death. One involves **Greymane**, the same hero and flag as TEN ordinal 49,942. His native death and order are one loop apart. The reconstructed TEN order is 429 loops after death. All five TEN orders occur at least 341 loops after death. [Measurements and example frame hashes](../observations/orders-while-dead-98858.json)

| TEN ordinal | Hero | Target flags | Loops since death | Loops before nominal expiry |
|---:|---|---|---:|---:|
| 29,819 | Nova | `0x88108` | 341 | 11 |
| 35,594 | Sonya | `0x88108` | 393 | 7 |
| 44,908 | Nova | `0x88108` | 402 | 30 |
| 49,942 | Greymane | `0x80108` | 429 | 35 |
| 56,840 | Kael'thas | `0x88108` | 537 | 7 |

The physical native Greymane witness is ordinal 95,281 in `ba284ffc26…`. Player 9's opening primary tag is index 281, generation 1. Its tracked death is at 11,902, the point command at 11,903 and its tracked revival at 12,478. The active selection contained this singleton tag from before death. One native Kael'thas also issues a point command at death plus five loops with `0x80108`. All 80 records carry forward an earlier singleton selection. No matched record contains an explicit fresh selection of the dead unit after death. These are recorded attempts. Their acceptance or execution by the simulation remains unverified.

The verifier derives the candidate command shape from the five reconstructed frames. It requires a target point with three coordinates, a numeric sequence and absent ability, vector, other unit and unit group. In the native sample, 492,433 orders have this shape with `0x80108` and 2,664 with `0x88108`. The latter flag occurs zero times inside the qualifying death windows. There are ten closed and one terminal Greymane death, seven closed and two terminal Kael'thas deaths, one closed Sonya death and no Nova slot.

Death windows require an opening primary unit matching the lobby hero, a physical death for its full tag, the player death notice one loop later, and stable owner and type. The verifier excludes endpoints. It finds 479 intervals closed by an actual revival, plus 73 still dead at core destruction or the first terminal digest. The positive witnesses select the exact dead primary tag, excluding vehicles and copies. Every matching command is re-encoded and checked against its bytes. Of the 80 orders, 50 occur at death plus one loop, 14 at plus two, eight at plus three, four at plus four and four at plus five. A five-loop sample maximum provides no engine cutoff. [Verifier](../dead_point_orders_98858.py)

```text
python dead_point_orders_98858.py COMMAND_CHAIN_FINAL_JSON REPLAY_PATHS_JSON PROJECTED_22368_DIR AFFECTED_JSONL REPORT_JSON
```
