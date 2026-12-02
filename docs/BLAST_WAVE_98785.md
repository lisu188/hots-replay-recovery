# First wave on the Concentrated Blast map

The 98785 Blast map preserves all 42 projected regular minion birth templates and the existing 19,229-byte conditional tracker prefix. It holds 349 complete records through loop 690 and ten bytes of the first footman at loop 691. The unknown slot and generation still prevent completing that record. [Measurement](../observations/blast-wave-98785.json)

Both map archives have 73 named content members. Of these, 67 are byte-identical, including Objects, Regions, MapInfo, height data, MapScript, UnitData and both dependency documents. The verifier compares individual XML records in the five changed catalogs. They concern Greymane, the Cocktail damage records and the new talent, button and two validators. The sixth changed file contains the English labels. The original purchases produce tracker rewards at loops 11,490 and 11,909. The verifier regenerates all 42 templates from the prior schedule, checks them against physical TEN frames and compares the template file byte-for-byte by digest. This carries the existing tracker model to the Blast map with its existing startup assumptions.

## What allocated slot 182

The conditional prefix contains 182 generation-one births in consecutive slots 0–181. All 54 opening gate blockers have a corresponding death at loop 610. TEN recorded the same births plus the Kael’thas Arcane Barrier item in slot 182 at loop 355. If the modeled births were the only allocations and the ready list were empty, the first footman would take (182, 1). Basing the high-water count on TEN’s source births gives (183, 1) under the empty-list assumption. The old replay itself reused the blocker in (102, 2). The projection leaves both integers open.

## Retirement ordering in the physical build-98785 control

In the recorded Dragon Shire first wave, the first six generation-one births occupy 184–189 at loop 612. The following 36 minions reuse generation-one gate blockers at generation two through loop 620. Under the recovered build-98348 ordinary allocator, a clean allocation requires an empty ready list, so every observed blocker reuse in this wave would require a drain after the sixth clean allocation.

We tested a specific timing model. It assumes that generation-one blocker activation follows the ascending tracker order, that active-list order stays stable, that each retirement batch visits eligible slots in descending order, that the drain prepends the batch in retirement order, and that tracker birth order matches allocation order. If a batch is interrupted by a younger batch, the younger batch must finish before the older one can resume. Unobserved allocations can remove entries but preserve this nesting and each batch’s relative order.

| Recording | Blocker reuses | Minimum descending batches when all drains finish before the first observed reuse | Minimum with drains between individual births |
|---|---:|---:|---:|
| TEN, 41810 | 42 | 21 | 15 |
| Stock Dragon Shire, 98785 | 36 | 17 | 13 |

The last column comes from partitioning the observed slots into the fewest noncrossing decreasing subsequences. For each interval, its first slot can end a batch or share one with a later, smaller slot. In the latter case the intervening interval must empty before that batch resumes. The code evaluates both alternatives, retains a minimum witness and replays its allocations with the existing ordinary pool. An independent enumerator tries every release subset and pop order for pools of one through five slots. Its minima agree on all 153 resulting permutations.

The 98785 control offers only nine inclusive loop labels from the sixth clean allocation through the final first-wave reuse. Thirteen batches cannot fit a model allowing at most one such descending batch per replay loop. This rules out that combination of assumptions even for the stock current-build control. Other activation order, list mutations, retirement order, multiple sweeps, or different tracker timing could account for the difference. Determining TEN’s target slot requires the actual applicable order and ready-list state at that allocation. [Recovered pool](UNIT_SLOT_POOL.md) · [Retirement conditions](UNIT_RETIREMENT.md) · [Earlier wave templates](TRACKER_691_98785.md)

Run the following with the project helpers and matching protocol modules on the Python path. The validator reads the ordered map, the Blast map, the two recordings and the earlier projection.

```text
python blast_wave_98785.py ORDERED_ROSTER_MAP BLAST_MAP TEN_REPLAY GENUINE_98785_DRAGON_REPLAY FIRST_WAVE_JSON ORDERED_TRACKER_PIECES_DIRECTORY
python test_blast_wave_98785.py
```
