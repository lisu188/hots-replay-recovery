# Primary Nova clicks

The [26,365-input baseline](CHECKPOINT_26365_98858.md) includes Nova's [primary selection](NOVA_SELECTION_98858.md). The [generator](../click_extension_98858.py) recovers the 50 outstanding type-39 clicks on that same generation. Sixteen occur during the first life and 34 after revival.

The earlier [gate and wall study](GATE_WALL_CLICKS_98858.md) lacked a current click witness for Nova. Build 98858 control `95e82736` supplies five complete type-39 frames on the human player's primary Nova. Two occur during the first life and three after revival. The control matches the recorded primary selection and independent lifetime calculation on its own map. Its unit indices and player values remain local to the control.

The TEN opening model, lobby owner and projected selection must identify the same primary generation. Each click requires a strictly earlier living tracker state, unchanged control and upkeep owners, agreement with the historical respawn calculation, and no competing normal revival interval. The only payload field is the mandatory 32-bit unit tag. Preserve its index and generation using the target format's 22 low bits. The event loop, sender and full source ordinal remain unchanged. No Nova clone or other post-opening allocation qualifies.

The [independent audit](../audit_click_extension_98858.py) recovers all 350 original click bytes at their incoming time deltas and checks the sparse output in both codecs. Its [receipt](../observations/audit-click-extension-98858.json) records six rejected mutations. Two runs produced the same [report](../observations/click-extension-98858.json), 816-byte ordinal ledger and 358-byte stream with SHA-256 `2f28be27507096d7d5a5119ed4f461a9f93560bf2e4b5b246da9c2141492199f`.

Use the same historical map, catalogs, timer curve, revival intervals and native map as the Nova selection study.

```text
python click_extension_98858.py TEN GATE WELLS CURVE CATALOGS INTERVALS INPUTS26365 95E82736 NOVA_MAP FRESH
python audit_click_extension_98858.py TEN CURVE INTERVALS INPUTS26365 FRESH
python -m unittest test_click_extension_98858
```

This raises coverage of the original 1,702 modeled candidates to 1,653. The remaining 49 target `TownCannonTowerL2Standalone`. Allocation and lifetime reproduction remain conditional. No simulated click outcome, synchronization or native playback has been verified.
