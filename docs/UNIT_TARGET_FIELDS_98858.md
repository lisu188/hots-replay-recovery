# Unit targets on the TEN match timeline

Of the 10,851 source unit updates, 1,979 have a reconstructible complete `m_target` structure under the historical layout and lifetimes. The build-98858 projection with 22,433 inputs already contains 26 of them. The other 1,953 now have detached binary target fields tied to their original physical frames. None supplies the enclosing event's missing sequence or demonstrates that the current client would issue that event. [Measurements](../observations/unit-target-fields-98858.json)

The admitted set covers 1,715 building targets and 264 hero targets. A building needs a live identified placement, a validated stock-map update and a target type link. For a primary hero, another user's report of that generation at the same game loop must independently agree on the exact coordinates. Both routes require historical ownership, a matching physical source snapshot and a current type-specific update witness. Tag components are repacked from 18 to 22 low bits. The type link comes from labelled controls. These fields describe recorded targets on the historical match timeline. Target-side allocation and movement remain simulation dependencies.

Three additional original 98858 recordings yielded 135, 51 and 46 unit updates. The independent native reader consumed the physical frame through its real optional sequence and target. On all 232 it recovered the same target value and bit length as the named grammar, and re-encoding reproduced the physical frame. All 1,979 TEN fields occupy 154 bits each and are stored separately with zero padding to 20 bytes, for 39,580 bytes total. The per-ordinal index contains the source frame hash and field boundary. [Generator](../unit_target_fields_98858.py)

The cold audit decodes the isolated fields, resolves each original generation against the source tracker, and compares every field to the original after just the verified type-link and tag changes. It also checks the previous complete inputs, field boundaries and padding. Two clean builds produced identical files. Flipping a bit in a coordinate caused the cold audit to fail. [Audit](../audit_unit_target_fields_98858.py)

```text
python unit_target_fields_98858.py SOURCE OLD_GATE_MAP CURRENT_WELL_MAP HERO_CURVE CURRENT_CATALOGS PARENT_22433 UNIT_ISSUES_REPORT FORT_REPORT UNIT_UPDATES_REPORT --controls NEW_REF_1 NEW_REF_2 NEW_REF_3 --output NEW_DIRECTORY
python audit_unit_target_fields_98858.py SOURCE PARENT_22433 UNIT_ISSUES_REPORT FORT_REPORT NEW_DIRECTORY
```

The private checkpoint packager accepts `--unit-target-fields NEW_DIRECTORY`. It validates the detached files and decodes each overlapping full input to check its target. The manifest reports exactly how many detached fields also belong to a complete projected input.
