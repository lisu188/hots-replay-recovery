# First Sonya selection on the 21,236-event parent

The final Sonya producer writes a missing control-replay transition as JSON null. The composition manifest and audit bind that complete receipt. Rebuilding the producer and rechecking the original event, detached stream and protected parent reproduces all three wire hashes below.

The sparse TEN stream now contains **21,237 of 104,257 recorded game events (20.37%)**, leaving 83,020 unprojected. The added event selects Sonya at original ordinal 421, loop 84. The genuine current control supplies the unit-type link 542. The projected TEN roster supplies the instance in slot 180, generation one. Its target packed tag is 754974721. The separate producer receipt records the physical selection and matching unit snapshots.

The source audit reports 17,679 included events with the same decoded payload and 3,558 with changed payloads. Removing the one addition restores the complete 21,236-event parent byte for byte. Extracting only the new ordinal recovers the 16-byte detached branch. The first 33 events remain continuous through loop 65, with the first omission at ordinal 33, loop 68. All 308 target sync records remain unresolved.

| Private result | Bytes | SHA-256 |
|---|---:|---|
| Game stream | 190,249 | `7b09ddbf2c38b949a24d4499e9b38eb6bd1948b10ee77d730f2aa4dccf4ae756` |
| Source-ordinal ledger | 349,123 | `26a4a05f20258e071ed58ac25ba4378011584744dd702d041bea18aa65ed9f2c` |
| Complete changed-payload and omitted-range ledger | 724,467 | `946b2ff2f8527ea81859f96673f6b5bf39e2dcac96400a03874b3b1e58c83ac4` |

### Reproduction

Supply the immutable TEN original, the Concentrated Blast map and two private input folders. Run `compose_game_inputs_98785.py MANIFEST ORIGINAL BLAST_MAP OUTPUT --input parent=PARENT --input sonya=SONYA` with a fresh output directory and save standard output as the receipt. Run `verify_selection_child_98785.py MANIFEST RECEIPT ORIGINAL OUTPUT` with both input bindings and `--evidence parent=PARENT_RECEIPT --evidence sonya=SONYA_RECEIPT`. This checks the full, normalized producer receipts, both wire readers, original frame identities and exact physical removal. Run the existing `audit_game_projection_98785.py` with both final hashes above and `--private-delta` to recreate the complete private changes and gaps.
