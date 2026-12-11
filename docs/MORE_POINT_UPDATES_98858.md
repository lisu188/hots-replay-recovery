# Additional TEN point-target updates

This stream adds 186 distinct point-target updates after 126 previously reconstructed ordinary point orders. Every update keeps the original XYZ and fills its omitted sequence from a verified same-user order and an independently recovered update. None overlaps the 21,746-input baseline. Two independent runs reproduced the 3,059 bytes (SHA-256 `a090d4c0643e0f43a0381475945215b728f6f0955debb6f4be73daee2ec3b228`) and original ordinals. A separate audit regenerated all 186 source frames and the complete sparse target stream. [Control measurements and rejected predictions](../observations/more-point-updates-98858.json)

In 182 cases the first update of an uninterrupted point-update run shares the issuing loop with the ordinary command, with exactly those two relevant events for that user. The first update's key is already resolved in the baseline. Predicting a later update from this anchor matched the physical key 10,225 times in fourteen 98785 recordings, 4,798 times in the first seven 98858 recordings and 9,268 times in ten held-out 98858 recordings. Four further updates follow an already resolved point update and occupy their own loop in the command/selection stream. That rule matched 245,343, 162,525 and 258,392 observations in the three respective groups. The analysis also checked four independent 41810 recordings. The map bounds and synchronous heightmap were compared between the historical layout and the attackable-wells map.

All 1,248 implicit point orders in TEN are already in the baseline. The original has zero implicit orders with an empty target. Within the reset- and selection-bounded windows of the 321 newly reconstructed Greymane orders, 35 omitted point updates carry explicit historical numbers. None of those 35 numbers occurs on any earlier same-user order in the original match. These rows remain unresolved. [Greymane order evidence](GREYMANE_ORDERS_98858.md)

```text
python more_point_updates_98858.py TEN_ORIGINAL PARENT_21746 GREYMANE_ORDINALS INTERVAL_RECEIPT GATE_MAP WELLS_MAP REF1 ... REF31 --history OLD1 OLD2 OLD3 OLD4 --output FRESH_DIR --report more-point-updates-98858.json
python audit_more_point_updates_98858.py TEN_ORIGINAL PARENT_21746 FRESH_DIR
python -m unittest test_more_point_updates_98858
```
