# Clicks after a tower changes type

The [original placement model](UNIT_CLICK_INPUTS.md) stopped at the first type change. In TEN, four opening towers remain allocated under their original tags after changing to `TownCannonTowerDead`. The tracker records the actual death later. All 24 clicks in this extension fall strictly between those two records. No click on a retired unit qualifies.

The [generator](../tower_dead_clicks_98858.py) checks 172 historical-map placements and 170 stock-map placements per control. Each qualifying tower must have exactly the tracker sequence 1, 4, 2 for its original index and generation. Its first type must be a level-two or level-three cannon tower. There can be no intervening death, revival, reuse or transfer. Control and upkeep ownership must agree throughout. The only event-39 payload field is the unit tag. Preserve its components in the wider 22-bit generation layout.

| Initial type | Owner | TEN clicks | 98858 Dragon Shire recording | Control clicks |
|---|---:|---:|---|---:|
| TownCannonTowerL2 | 11 | 16 | `4dc5914f` | 3 |
| TownCannonTowerL2 | 12 | 7 | `e4ea3861` | 5 |
| TownCannonTowerL3 | 12 | 1 | `a5a1ea96` | 1 |

The current recordings corroborate the event form and the same type transition under the same team ownership. All 24 target tags derive from TEN's original map allocation. The four type-change-to-death intervals last 32, 33, 65 and 74 loops in the source. These are observed times. The converter does not predict those times on the target build. The separate `TownCannonTowerL2Standalone` variant remains excluded.

The [independent audit](../audit_tower_dead_clicks_98858.py) starts at authored object ranks and reconstructs the live intervals. It checks all 168 original click frame bytes and [rejects four mutations](../observations/audit-tower-dead-clicks-98858.json). Both runs produced identical [reports](../observations/tower-dead-clicks-98858.json), 386-byte ordinal ledgers and 172-byte streams. The wire SHA-256 is `9ff25bf748336de839ba4c45d7b15fdd314d28804a032933b1d0b3f97983607e`.

Use the historical map inputs and the stock Dragon Shire package referenced by the [click controls](TARGET_CLICKS_98858.md). This branch and the [primary Nova clicks](CLICK_EXTENSION_98858.md) share the 26,365-input parent and touch different original ordinals.

```text
python tower_dead_clicks_98858.py TEN GATE WELLS CURVE CATALOGS INPUTS26365 STOCK FRESH 4DC5914F E4EA3861 A5A1EA96
python audit_tower_dead_clicks_98858.py TEN WELLS INPUTS26365 FRESH
python -m unittest test_tower_dead_clicks_98858
```

Together the two branches cover 1,677 of 2,756 original clicks. The effects of the clicks, target simulation, synchronization and playback remain unverified.
