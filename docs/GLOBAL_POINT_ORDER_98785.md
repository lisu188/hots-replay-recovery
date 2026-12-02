# Common point and unit orders in TEN

The original records 129 point issues and 124 unit issues with link 31, command index zero and flags `0x100`, all from Greymane or Kael'thas. Build 98785 link 26 matches both target shapes and the observed exclusion of friendly units. Its catalog identity and exact target flags remain unresolved for TEN. The candidate stream gains zero rows.

| Recordings | Point issues | Unit issues | Opposing unit snapshots | Other unit snapshots | Qualifying primary-hero kill joins |
|---|---:|---:|---:|---:|---:|
| TEN, build 41810 | 129 | 124 | 118 | 6 | 7 |
| Three discovery controls, build 98785 | 2,407 | 3,570 | 3,033 | 537 | 99 |
| Eleven held-out controls, build 98785 | 17,976 | 20,421 | 16,534 | 3,887 | 550 |

Every issue has command index zero. The eleven held-out recordings cover 45 issuing heroes. Every unit snapshot is opposing or outside the team-owner table. A qualifying join uses the precise target index and recycle counter, the issuer's initial unit generation with the exact lobby hero type, and that generation's credited kill within 16 loops. An intervening command, selection, control-group change or target update discards the join. The tracker confirms that the issuing hero killed the target. It does not record which order caused the attack.

The pinned stock AI script names `attack` command zero, `move` command zero, `move` command three (AcquireMove), and `move` command four (Turn). Core XML gives Move and Patrol separate command buttons. Nine shared unit definitions put `attack,Execute` and `move,AcquireMove` in the same Attack UI slot. The stock attack target filter excludes player and ally, and the stock move filter excludes player, ally and dead. The selected Blast map carries no direct override for either global ability in its Ability catalog. The two index-zero commands still fit the wire and the observed kills. An exploratory search of links below 100 found seven commands at index three or four, all on link 22 and all targetless. These supply no point or direction to establish a separate numeric Move link.

In the held-out controls, link 26 uses seven distinct point flag words. Fourteen players issue two words for the same ability, target shape and index in a single recording. All 14 pairs differ by `0x8000`. After grouping by the recorded hero and every user-option field except the two build numbers, 91 groups have one word and 14 have two. No current issuer matches either TEN issuer's hero and complete options. The measurements do not identify which 98785 flag word encodes either original player's inputs.

Reproduce with the public repository's Python modules and corresponding protocol decoder, the pinned TEN and 14 reference recordings, the Blast map, and the four local CASC members listed in `order-paths-98785.json`. Pass the extracted directory ending in `members.private` as `directory`, and its `mods/heroesdata.stormmod/base.stormdata/triggerlibs/ailib.galaxy` as `ai`.

```text
python global_point_order_98785.py SOURCE DIRECTORY AI BLAST_MAP --controls REPLAY_1 ... REPLAY_14
```

The helper re-encodes each measured command and qualifying tracker kill against the source member at its original byte position. A separate native writer also checks every modern measured link-26 command. Raw hotkey profile names enter local comparisons and are absent from the receipt.
