# Known wire fields in TEN's dialog reports

The original contains 156 type-6 and 156 type-7 dialog reports with empty payloads. One type-0 report records mouse button 1. Its historical grammar contains a single 32-bit button field. The measured 98858 grammar instead has two 16-bit fields, button and modifier flags. In 17 build-98858 recordings, 106 type-0 reports used button 1. The modifier word was 0 in 87 cases, 2 in one and 4 in 18. TEN contains no modifier word for this click. [Per-recording measurements](../observations/dialog-fields-98858.json)

The private ledger gives a structural projection of all 313 reports under their original input order, reporting users, event types, and loop deltas. It preserves 17,544 of the 27,576 wire bits, including the frame envelope and padding. It leaves all 313 signed 32-bit control IDs and the click's 16 modifier bits unresolved. Repeated reports for the same control need not be independent unknowns. Each delta refers to the previous input in the full original stream.

The generator compared the named and independent native encoder against 115,296 physical target dialog frames. Of these, 108,972 match one of the source shapes and were checked against its field mask. Types 8 and 9 account for the remainder. For the original, a second verifier regenerated every mask by changing each unresolved bit individually. Its 10,345 native encodings included 10,032 one-bit checks. These measurements establish the representation conditional on carrying an interaction over. The identity and behavior of the target controls need separate evidence. All 313 original dialog reports are still marked unresolved in the accounting.

The [21,746-input package](CHECKPOINT_21746_98858.md) can include these two additional members with `--dialog-projection OUTPUT`. The expanded 28-member ZIP has 3,664,879 bytes, SHA-256 `a4c5e104beb2e2c7a78bbfd3835beb73c55f768a2d6fed3a736dfd8e22b924e4`.

```text
python dialog_fields_98858.py ORIGINAL OUTPUT CONTROL_1 ... CONTROL_17
python audit_dialog_fields_98858.py ORIGINAL OUTPUT
```
