# TEN Symbiote command streams on build 98785

The sparse game stream now contains **21,052 of 104,257 recorded events (20.19%)**. It adds 49 Symbiote release commands and 102 Stab point commands. The two sets have no shared ordinal. The independent historical audit finds 17,679 events with an unchanged decoded payload, 3,373 with changed payloads and 83,205 uncovered. The first 33 events remain continuous through loop 65, with the first omission at ordinal 33, loop 68. All 308 target sync records are still unresolved. Target execution and actual Stab hits remain unverified.

The historical user, game loop and event type are checked against the original recording for every included ordinal. Both ability branches add event-27 commands to the protected 20,901-event parent on the Concentrated Blast map. The original source SHA-256 is `e8f167cbb163f178c3f01c0eaf6eba393d9f010c2eec533e3ca82c35e7f4c824`. The 2,226,033-byte target map has SHA-256 `7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79`.

The named-schema and native-layout readers agree on each event. The separate physical verifier copies each input frame's payload and substitutes only the elapsed-loop prefix required by original ordinal order. Removing both ability branches recovers the 184,544-byte parent, SHA-256 `0a90401fd1fdc9a2612f55a851e12be697fa28d1ed10a9976963058cc00a3a60`. Removing one branch at a time recovers the complementary projection. For each of these comparisons, an independent named encoding and a direct physical byte splice must agree.

| Physical result | Bytes | SHA-256 |
|---|---:|---|
| 21,052-event game stream | 187,576 | `c6de2d85c7628295ca5ccabc33cdd073310443c176ff6c224baad428590a0d3c` |
| Complete source-ordinal ledger | 346,131 | `333b27c9c95572562d87ac36874ab7c72d81ddcc6c4640842a0a8d42fdd97ff6` |
| Complete changed-payload and omitted-range ledger | 679,882 | `bc1eb3f6742301d1c37e284465d4c03499e076d85b113b18f11effd8ae8dcc37` |
| Parent and release after removing Stab (20,950 events) | 185,230 | `f8fcb23ad1ef3083496e8e8bf4f5d3565c3ab862d4edf33d03580de0fc8c8e53` |
| Parent and Stab after removing release (21,003 events) | 186,890 | `fd1b458790be1d21311be87f3f4386568241d020e198e53377270e43a05a04b3` |

### Reproduction

The manifest identifies the protected parent and both detached branches by record count, byte length and SHA-256. Run the existing `compose_game_inputs_98785.py MANIFEST ORIGINAL BLAST_MAP OUTPUT` with `--input followup=PARENT --input release=RELEASE --input stab=STAB`. Select a fresh output directory and save standard output as the public composition receipt.

Run `verify_composed_inputs_98785.py MANIFEST RECEIPT ORIGINAL OUTPUT` with the same input bindings. Run `verify_symbiote_removals_98785.py MANIFEST RECEIPT OUTPUT` with those three input bindings and `--evidence NAME=FILE` for each corresponding standalone receipt. The latter compares the canonical JSON evidence with the identities recorded in the manifest. Public receipts with LF and CRLF line endings reproduce the same physical result. The existing `audit_game_projection_98785.py` accepts the final game and ledger hashes and `--private-delta` to recreate the complete private file of changed source payloads and omitted ordinal ranges. Two regression tests exercise the independent removal verifier.
