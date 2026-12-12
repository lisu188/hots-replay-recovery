# Abathur attachments to primary heroes

The [26,365-input baseline](CHECKPOINT_26365_98858.md) gains 25 physical orders. The commands retain the original issuer, sequence, loop, allied target, owner fields, XYZ, index zero and flags 256. The ability link changes from 166 to 199. The unit tag retains its slot and generation under the wider layout. The vector remains absent. [Measurements](../observations/abathur-attach-98858.json) · [Independent audit](../observations/audit-abathur-attach-98858.json)

| Target | 98858 unit link | Added | Checked 98858 attachments to that hero type |
|---|---:|---:|---:|
| Sonya | 542 | 8 | 0 |
| Greymane | 614 | 4 | 0 |
| Kael'thas | 632 | 6 | 0 |
| Tyrande | 850 | 7 | 1 |

## Selection and generation

The [earlier Abathur projection](ABATHUR_ORDERS_98858.md) identified Symbiote from a unique next-loop birth in the integer cell containing the target snapshot. This pass additionally requires the first subsequent bank-10 selection to add precisely that new generation. It applies the full selection history to the original owner. The 141 source selection events keep the original primary hero from ordinal 397 throughout. All 69 Symbiote additions and removals follow their respective birth and death by one or two loops. Monstrosity can also be present in the bank. Every admitted order starts with Abathur selected alone and no living Symbiote, including either life boundary.

For the [Alterac Pass reference](https://heroeslounge.gg/match/view/27882) the comparison ends before Hivemind at loop 16,394. Of 29 hero-directed orders, four have no qualifying fresh attachment. Each of the remaining 25 has one owned Symbiote born a loop later and a matching selection two or three loops after the order. The order is the user's sole issue that loop. The generator verifies the current command card and map, the unambiguous owner and friendly side, a single fresh key across event types 27, 103, 104 and 105, and the same index, flags, target flags 111 and timer zero. The [hero controls](HERO_SNAPSHOT_ORDERS_98858.md) supply the individual target links and live generation checks.

| Hero orders | Same cell | Neighboring cell | Total |
|---|---:|---:|---:|
| 98858 birth and selection witnesses | 13 | 12 | 25 |
| TEN birth and selection witnesses | 22 | 10 | 32 |
| TEN newly admitted | 16 | 9 | 25 |

For each axis subtract the integer part of the original fixed-point target coordinate from the corresponding birth coordinate. Each signed pair used by TEN occurs in the 98858 cohort. The birth and matching generation are the independent evidence for the attachment. The offset alone never identifies an order. All calculations retain the physical target XYZ even when the subsequent spawn crosses a cell boundary.

Of 32 source hero orders, three were already present and four exceed terrain height by 21, 111, 161 or 335 fixed-point units. The other 25 meet the unchanged position, terrain and lifecycle checks. The checker works backward from tracker births, determines the two ability links from the matching issued orders and independently obtains unit links from four further stock recordings. It restores all 25 original physical frames and rejects nine mutations. Two generator runs agree on the 850-byte stream, 410-byte ledger and receipt.

This projection adds only orders. The intermediate selection deltas and later Symbiote allocation remain open. No target execution, synchronization or native playback has been verified.

## Reproduce

Use the original 41810 TEN file and the 98858 Alterac Pass reference with hash prefix `ad75b0a3`. Use the same candidate maps, historical timer curve, catalogs and revival data as the hero controls. The additional 98858 recordings have prefixes `d7f881b8`, `d8e53192`, `61eb4dbe` and `efae33cc`. All full file identities are checked by the programs. Supply fresh output paths.

```text
python abathur_attach_98858.py TEN ALTERAC GATE WELLS CURVE CATALOGS observations INTERVALS INPUTS26365 FRESH
python audit_abathur_attach_98858.py TEN ALTERAC WELLS CURVE INTERVALS INPUTS26365 FRESH REPORT TYPE1 TYPE2 TYPE3 TYPE4
python -m unittest test_abathur_attach_98858
```
