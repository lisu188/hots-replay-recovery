# TEN selections, Symbiote instant commands and Phoenix

The target game stream now contains **21,236 of 104,257 recorded events (20.37%)**. The protected parent contributed 21,052. The combined projection retains 17,679 source events with unchanged decoded payloads and 3,557 with changed payloads. The first 33 events remain continuous through loop 65, with the first omission at ordinal 33, loop 68. There are 83,021 remaining gaps counted by event and 0 of 308 verified target sync records.

| Branch | Complete branch events | Already in parent | Added |
|---|---:|---:|---:|
| Symbiote instant commands | 166 | 0 | 166 |
| Phoenix | 8 | 0 | 8 |
| Selections | 14 | 4 | 10 |
| **Total** | **188** | **4** | **184** |

The instant branch contains 95 Spike Burst projections anchored by observed damage and 71 Carapace projections identified by elimination among the ordinary Symbiote instant abilities. The replay does not give a per-cast shield or damage result. The four selection overlaps at source ordinals 22–25 agree in full physical payload and named fields. The 64 incomplete addition templates and 66 conditional removal encodings from the selection study are outside the complete-event counts.

The verifier checks original user, loop and event type and recovers every branch's exact bytes. It constructs all eight combinations of the three additions against the protected parent. For each combination, directly splicing physical frames and recomputing elapsed loops matches a separate full named encoding. Removing all three recovers the 187,576-byte parent with SHA-256 `c6de2d85c7628295ca5ccabc33cdd073310443c176ff6c224baad428590a0d3c`. Both complete builds of the composition have the same output and public receipt.

| Private result | Bytes | SHA-256 |
|---|---:|---|
| Game stream | 190,234 | `93527bb90c5e8cb7fa4455589f78c4c4b6c20e601475d05c32f1bdfb654c9eea` |
| Source-ordinal ledger | 349,111 | `d7066247f85a7e2b7669c6bac8b0e9aaa6dbe91fd7aae1b04bc966bae1994873` |
| Full changed-payload and omitted-range ledger | 724,239 | `c63a721aa69607bf94bb32462688735356534792b8ec976e3940a8b5d228d0d4` |

### Reproduction

Run `compose_game_inputs_98785.py MANIFEST ORIGINAL BLAST_MAP OUTPUT` with four `--input NAME=DIRECTORY` arguments named `parent`, `instant`, `phoenix` and `selection`. Save standard output as the receipt. Run `verify_composed_inputs_98785.py MANIFEST RECEIPT ORIGINAL OUTPUT` with the same four input bindings for the independent source audit. Run `verify_selection_composition_98785.py MANIFEST RECEIPT OUTPUT` with both the four input bindings and four matching `--evidence NAME=FILE` arguments for the complete producer receipts. The latter verifies normalized JSON identities and all eight subsets. Run `audit_game_projection_98785.py` with the game and ordinal hashes above and `--private-delta` to recreate the full private change and gap ledger.
