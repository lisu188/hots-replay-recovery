# Dragon Shire fort orders on 98858

Ten implicit orders in TEN target four level-two forts. The standalone projection adds 306 bytes and ten event-27 source ordinals. The original source frames and all ten projected events also agree with the earlier 98785 reconstruction. The current-build check derives the events again from the physical 41810 source. [Receipt](../observations/fort-issues-98858.json)

The five genuine Dragon Shire controls contain 804 implicit orders that identify a live, placed `TownTownHallL2` and match its authored coordinates and terrain elevation. Four recordings also contain a separate target-update event identifying link 324. One Towers of Doom recording uses that number for both `TownTownHallL2` and `TownTownHallL3`. The converter applies the Dragon Shire assignment to a fort with matching authored object ID, unit type, player and scale. The six stock forts occupy different coordinates from the corresponding historical-layout forts. Each order retains the position and exact terrain elevation from the TEN map. The two maps have no direct override for this unit type. [Public replay sources](../observations/unit-issue-control-sources-98858.json)

Each of the four targeted forts has matching orders in three to five independent Dragon Shire recordings. Each witness agrees with its own map's initial placement, live slot/generation, control and upkeep owners, snapshot link, position, flags and timer. On the TEN side the converter checks each complete source frame against its original bytes, each target's historical placement, projected tag, original ownership and recorded lifetime. The projection assumes these fort lifetimes hold in the converted simulation. Both target readers and both encoders reproduce the private standalone stream. The ten ordinals are disjoint from the specified 20,545-event ledger and the 65 previous unit-target orders. [Earlier unit-target orders](UNIT_ISSUES_98858.md)

Use the five stock Dragon Shire recordings and the Towers of Doom recording whose SHA-256 begins with `23094c5`. The first seven positional inputs match the unit-target converter. Pass its newly produced 65-order ordinal ledger as the eighth positional argument.

```text
python fort_issues_98858.py TEN_ORIGINAL GATE_MAP WELLS_MAP HISTORICAL_TIMERS CLICK_CATALOGS STOCK_DRAGON KNOWN_LEDGER UNIT_ISSUES_LEDGER REF1 REF2 REF3 REF4 REF5 TOWERS_REF --output FRESH_PRIVATE_DIR --report fort-issues-98858.json
```
