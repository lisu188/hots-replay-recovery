# Seventy additional TEN clicks on Tyrande

A 933,681-byte Volskaya Foundry recording from Heroes Lounge has SHA-256 `d7f881b8a8970faa9db1564af454470bf960e08a0f5739c32b4e6c19722b743c`, target build/base-build/data-build 98858 and root `38e51a5494abb1b49d61d36343cf9ec3`. Its complete ordinary Tyrande life history matched the independent reconstruction. Nine of its 249 physical clicks occurred while the target Tyrande was alive, strictly after her latest recorded life transition. The survey considered 35 public EU season 31 match sheets covering 69 games. Three listings included Tyrande, and none listed Nova. [Match 27905](https://heroeslounge.gg/match/view/27905) · [Recording](https://heroeslounge.gg/storage/app/uploads/public/6b1/871/227/6b18712270bbc823173654.stormreplay)

The supplemental stream contains 70 TEN clicks on Tyrande and occupies 506 bytes with SHA-256 `6894cbd7b8ca580f54173251dd98544d74bd015d79df9422cd36a96af300f81a`. Its source ordinals are disjoint from the preceding 1,494 clicks. Together they cover 1,564 of 1,702 earlier source-bound candidates, drawn from 2,756 original clicks. The remaining 138 include 50 clicks on Nova and 88 on five structure types. The custom-map opening allocation and Tyrande's TEN death/respawn history remain conditional. [Receipt](../observations/extra-target-clicks-98858.json)

Use the authenticated catalog directory, source map inputs and private baseline from the initial 98858 target-click projection. Supply the original TEN replay and the separate public control. The supplemental ledger uses triples of source ordinal, loop and event type.

```text
python extra_target_clicks_98858.py TEN_ORIGINAL GATE_MAP WELLS_MAP HISTORICAL_TIMERS CATALOGS INITIAL_CLICK_OUTPUT VOLSKAYA_REPLAY FRESH_PRIVATE_OUTPUT --report extra-target-clicks-98858.json
```
