# Explicit command references on unit updates

The original TEN recording has 4,579 explicit sequence numbers on unit target updates. Each forms a distinct (user, sequence) pair. In all 4,579 cases the next event with that pair is a state-one or state-two manager at the same loop. No earlier order from that user carries that number anywhere in the match. In 26 cases a later order eventually uses it. Four other 41810 recordings show the same ordering for all 13,805 explicit unit updates. [Full-match counts](../observations/unit-update-ownership-98858.json)

In fourteen build-98785 controls all 2,212 unit target updates point to an earlier same-user order. On 98858 this also holds for all 1,052 updates in the initial seven controls and all 1,172 in the ten held-out controls. All newer unit updates have explicit reference numbers. Each contributing order, update and manager frame was checked against its original bytes. These observations leave the target command object for TEN's 4,579 explicit updates unresolved. The 26 independently projected updates use historical records that omitted their reference. [Reconstructed unit updates](UNIT_UPDATES_98858.md)

```text
python unit_update_ownership_98858.py INTERVAL_RECEIPT TEN_ORIGINAL REF1 ... REF31 --history OLD1 OLD2 OLD3 OLD4 --out unit-update-ownership-98858.json
```
