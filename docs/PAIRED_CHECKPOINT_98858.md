# TEN build 41810 to 98858 with conditional point starts

December 12, 2026. Preserve the [25,038-event baseline](CHECKPOINT_25038_98858.md) as the reference. The separate experiment tests a many-to-one transformation. It puts a full point order at the first of two consecutive source ordinals, records both source ordinals against that destination and assigns keys to selected later events. Its extra coverage depends on the unverified historical interpretation in [paired point starts](PAIRED_POINT_STARTS_98858.md) and [followers](PAIRED_FOLLOWERS_98858.md).

| Role | Source ordinals with destinations | Target rows |
| --- | ---: | ---: |
| Baseline | 25,038 | 25,038 |
| Explicit 104 plus state-two 103 | 16,574 | 8,287 |
| Keyless 104 updates | 4,945 | 4,945 |
| Keyless state-zero 103 closes | 2,715 | 2,715 |
| Conditional total | 49,272 | 40,985 |

This accounts for 47.26% of source ordinals under the hypothesis. It leaves 54,985 without destinations. The baseline still covers 24.02% with 79,219 gaps. Neither percentage measures elapsed playback or simulation equivalence. The new rows are provisional. No baseline row was changed or removed.

## Private format

The outer ZIP includes an exact copy of the 53-entry private baseline archive, both link tables, a source-to-output array, the combined sparse game member and a conditional manifest. Each array position is one of 104,257 zero-based input ordinals. Values are zero-based output positions or null. Only the two consecutive ordinals of each pair share an index. The first and last pair bindings and the entire stream come from the original match, with no control game values copied into it.

The [independent rebuild](../observations/audit-paired-checkpoint-98858.json) reads the original, the parent's 11,699 field changes and the two operations tables. It reconstructs all output events without reading either detached branch. Both decoders and both writers agree on 517,647 bytes with SHA-256 `c6171bd11f876e8cc2ad995e110b15e69e6ac3d9d31e7c6c51d7a2b7e82c6664`. Expanding the conditional additions recovered 24,234 physical source frames covering 258,086 bytes. Removing them and restoring the original deltas recovered the 253,782-byte parent byte for byte. Two runs produced identical archives. Changing each outer member separately triggered rejection against the original manifest.

The original replay and its 308 synchronization records remain intact. None of their target equivalents has been verified. The branch does not resolve the sound gap at ordinal 33, the tracker gap at loop 691, lobby attributes, checksum generation, actual execution order or native playback. In particular a reversible representation does not establish how the original manager created or activated an object. Test the hypothesis against independent evidence before promotion.

## Reproduction

Use the branch generation and audit commands linked above. BASE_ZIP is the unchanged 3,844,183-byte 25,038-event baseline including its sound evidence. The experiment is a partial archive for analysis, with no playback claim.

```text
python paired_checkpoint_98858.py BASE_ZIP PAIRS FOLLOWERS CANDIDATE_ZIP
python verify_paired_checkpoint_98858.py TEN CANDIDATE_ZIP
```
