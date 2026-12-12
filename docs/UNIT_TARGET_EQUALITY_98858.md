# When an ordinary unit target compares equal

The [instruction verifier](../unit_target_equality_98858.py) extends the [writer checks](COMMAND_TARGET_WRITER_98858.md). It checks all three PE images and the static 98348 text by full length and SHA-256. The [result](../observations/unit-target-equality-98858.json) covers the **98348** instructions. For 98785 and 98858 it establishes metadata correspondence only.

At RVA 63DC60 the two words at target +20 must agree on point and unit bits. With point absent and unit present, 63DD45 tests bit 6 of each and reads the dword at offset zero when set. Two unsigned tests of value minus one against FFFFFFFD admit 1 through FFFFFFFE inclusive. On that path 63DD7D compares just the two dwords and returns equality. Writer 63CD00 puts flags, timer and the same dword into the unit target as its tag. At 6D1C21 the caller skips the update on equality if this producer path is active. The model returns unknown outside the identified branch. A zero or all-ones handle cannot justify suppressing an update.

The [physical issue study](../paired_unit_links_98858.py) tests the complete 98858 command envelope with flags 0x80108, an implicit unit target, target flags 111, timer zero, an in-range tag, both owner fields present and no vector, other unit or group. It walks individual frame bits and compares the first example per type per match to both codecs. [Counts by type](../observations/paired-unit-links-98858.json) cover 29,391 orders across 57 games. Of 20 candidate types, 19 have this form in at least two recordings. Sonya has 214 examples in a single recording. That type stays out of the repetition experiment.

The [separate study of repeats](REPEATED_UNIT_CONTROLS_98858.md) found no consecutive identical snapshots among 3,627 updates. This is compatible with the 98348 comparison. It cannot establish the historical intent behind an old repetition. Preserve the ordinal and time of every repetition, and require equality of the entire old and translated snapshots before even a conditional contraction. The static comparison alone would also accept different coordinates or owners on the same valid tag.

```text
python unit_target_equality_98858.py PE98348 PE98785 PE98858 TEXT98348 RECEIPT
python paired_unit_links_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE PREFIX_REPORT FIELDS2195 OUT
```

Use the [prefix inventory](SINGLE_PREFIX_98858.md) and [fractional fields](FRACTIONAL_TARGET_FIELDS_98858.md). Controls contribute shape and frequency evidence only. No target tag, player or position is imported from them.
