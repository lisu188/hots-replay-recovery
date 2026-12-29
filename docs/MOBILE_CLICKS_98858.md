# Dragon Shire clicks on soldiers and mercenaries

TEN has 2,756 click records. The terrain checkpoint covered 1,677. This extension translates another 819, bringing click coverage to 2,496 of 2,756 (90.57%). Each click carries only a 32-bit unit tag. Keep the sender, loop, chronological position, slot and tag generation. Repack the generation in 22 bits instead of 18.

## Which clicks qualify

The source [camp schedule](../observations/legacy-camp-wave-lifetimes.json) recovers 46 neutral spawns. The [soldier formation](../observations/soldier-schedule-98858.json) and [captured mercenary model](../observations/laner-births-98858.json) supply the remaining eligible births. Each click must identify the most recent generation of its slot. Both owner roles must match its recorded unit and side. The source must have a prior live interval.

The lifetime check re-reads all 6,822 clicks in five different current Dragon Shire recordings and all 2,756 original clicks. It compares all current frames with an independent codec. A current witness must agree on type, both owner roles and whether the click was live, on the death loop or the next loop. TEN contributes no positive witnesses for itself.

| Type | Previously alive and still live | Death loop | One loop later |
| --- | ---: | ---: | ---: |
| Footman | 216 | 2 | 1 |
| Ranged minion | 308 | 3 | 2 |
| Wizard | 159 | 3 | 2 |
| Captured mercenary | 66 | 0 | 0 |
| Neutral siege giant | 56 | 0 | 1 |
| Total | 805 | 8 | 6 |

The final six have the same age and owner combination in at least one current recording. They describe the recorded click only. No action on a dead unit, extra life or later removal is inferred. Reused slots are rejected.

We withhold 34 first-wave clicks. There are also two wizard clicks one loop after death with no witness on their side, plus four clicks two or three loops after death. Another 220 clicks concern other classes. The 819 tags still assume that replaying the simulation assigns those slots and generations. This remains unverified.

## Reproduction

The controls file maps recording hashes to private paths. Use the same map and data inputs as for lane orders. Run the measurement to a new file, then compare it with the [committed lifetime receipt](../observations/click-lifetimes-98858.json).

```text
python click_lifetimes_98858.py TEN CONTROLS observations/click-controls-98858.json MEASUREMENT
python mobile_clicks_98858.py TEN LEGACY STOCK WELLS MECHANICS CONTROLS observations INPUTS27595 CLICKS
python audit_mobile_clicks_98858.py TEN observations INPUTS27595 CLICKS
python -m unittest test_mobile_clicks_98858
```

The [producer](../observations/mobile-clicks-98858.json) and [audit](../observations/audit-mobile-clicks-98858.json) agree. The audit reconstructs lifetimes from raw birth and death events, checks the original frames, regenerates the branch through two codecs and rejects nine changes. The two builds gave the same 5,791-byte stream and 13,457-byte index. No synchronization value is derived and native playback remains unverified.
