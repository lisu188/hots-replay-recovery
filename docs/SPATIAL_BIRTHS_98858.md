# Four hero insertions before TEN’s first sync

The original TEN tracker and its 14,612-byte projected tracker agree on the time, tag, type, owner and integer birth position for all 176 units recorded before loop 64. Four heroes appear after loop zero, in the cells below. The actual map with attackable wells and the stock Dragon Shire archive contain identical half-unit coordinates for these four authored player starts. The 98858 GameLib chooses each start by its position in team assignment order and passes that point to hero creation with placement checks ignored. The corresponding four current hero catalog declarations supply the live radii below.

| Loop | Hero | Slot / generation | Authored position | Live radius | Conditional ordinary grid handle |
|---:|---|---|---|---:|---|
| 50 | Brightwing | 172 / 1 | (31.5, 105.5) | 0.6875 | `0x683d` |
| 50 | Greymane | 173 / 1 | (216.5, 105.5) | 0.6875 | `0x69b1` |
| 58 | Kael’thas | 174 / 1 | (216.5, 109.5) | 0.8125 | `0x6db1` |
| 58 | Anub’arak | 175 / 1 | (27.5, 105.5) | 1.0625 | `0x6835` |

Each hero is the only tracked unit born in its two-by-two cell through loop 64. The handle follows from the recovered 98348 insertion routine if the live radius is unmodified, the grid is enabled, insertion is immediate, and the cell is empty at that instant. Under these conditions, permuting all 176 recorded births leaves those four handles unchanged. Earlier movement into a cell, unreported residents, or deferred insertion could change a handle. The receipt gives the 92 determined bits of each 96-bit live descriptor, leaving the four instance/type flags at bits 28–31 open. These four partial descriptors extend the earlier loop-zero projection. [Earlier loop-zero model](OPENING_SPATIAL_DESCRIPTORS.md) · [Four descriptor rows and five controls](../observations/spatial-births-98858.json)

In five independent 98858 Dragon Shire recordings, all 20 opening hero births occur in those four cells in the same order. Six heroes use a start slot with a number different from the controlling player. In one recording Hanzo belongs to player 2 and is born at the coordinates of start slot 1. A fixed equation between player number and start slot would misplace that hero. The Rexxar recording also adds Misha at loop 59 in a fifth cell.

Each of the five modern trackers reports five LootBannerSconce owner changes, from 0 to 15 at loop 8. TEN reports none through loop 64. All six physical trackers first publish a UnitPositions batch at loop 960. The directly observed births and owner changes constrain the candidate creation inputs; they do not expose the native grid's create, movement, update or release sequence. The actual spatial register and all 308 converted synchronization markers remain open.

```sh
python spatial_births_98858.py ORIGINAL_98348_PE STATIC_98348_TEXT ORIGINAL_TEN PROJECTED_TRACKER WELLS_MAP STOCK_DRAGON_MAP CATALOG_98858_TSV GAMELIB_MEMBERS_DIR ROSTER_MEMBERS_DIR FIVE_98858_DRAGON_REPLAYS
```
