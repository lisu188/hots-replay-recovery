# TEN's tracker from the opening gate to the first minion wave

The 98785 conversion produces an 11-frame tracker segment covering original ordinals 317–327. Abathur receives Envenomed Nest at loop 682. At loop 690 each of the ten players receives the minion-spawning upgrade in player order. The 466-byte segment is encoded relative to the preceding tracker frame at loop 610. Its SHA-256 is `d17a9e8cd0d540ed03d91b2d50f6aeb8a7efaf04f7ca7a6aead465c1a642a9d6`. A standalone decode therefore reports relative loops 72 and 80. [Measurement](../observations/wave-tracker-98785.json)

The award comes from the independently reconstructed first-tier purchases. The script reads the published 98785 GameLib and the timer registration inside the custom map. In the native 98785 Dragon Shire control the roster receives its upgrade one loop after the gate. The custom callback adds 79 loops before dispatch and sets the wave period to 481 loops. The predicted ten upgrade frames match the original replay fields and physical bytes at their recorded deltas. [Talent selections](FIRST_TIER_INPUTS_98785.md) · [Catalog and map reconstruction](TEN_CATALOGS_98785.md)

The same schedule verifier predicts clocks, unit type, count and both ownership fields for every regular minion birth through core death. The stock 98785 Dragon Shire control has 44 waves and 1,848 births with a period of 480 loops. TEN has 40 waves and 1,680 births. Its first footman appears at tracker ordinal 328, loop 691. Unit instance tags and target synchronization remain open.

```text
python wave_tracker_98785.py TEN_REPLAY DRAGON_98785 NEST_MAP STOCK_GAMELIB FIRST_TIER_AWARDS --output NEW_PRIVATE_SEGMENT
```
