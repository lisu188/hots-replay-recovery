# Four Seismic Slam orders on the 21,295-event parent

The historical-layout projection for build 98785 contains **21,299 of 104,257 recorded game events (20.43%)**. Another 82,958 remain unprojected. Sonya issued the four additional orders against Anub'arak twice and two separate level-two town halls. The table gives original source ordinals and target identities independently recovered from each physical frame.

| Original ordinal | Loop | Target | Instance slot and generation | Old → current type link |
|---:|---:|---|---|---|
| 59,199 | 10,274 | Town hall | 48, 1 | 569 → 324 |
| 97,678 | 18,168 | Anub'arak | 175, 1 | 739 → 468 |
| 97,706 | 18,171 | Anub'arak | 175, 1 | 739 → 468 |
| 99,520 | 18,372 | Town hall | 8, 1 | 569 → 324 |

Two builds reproduce the complete sparse stream, source ordinal ledger and field changes. Two independent parsers read all four target frames. The original points, owners, sequences and ability link 261 are preserved. Removing the four new ordinals recovers the 21,295-event parent byte for byte. Extracting those ordinals recovers the 135-byte detached stream. Three old fountain orders remain withheld on this map because Slam excludes invulnerable targets and the current fountain has permanent invulnerability. Ability execution and damage remain unverified.

| Private result | Bytes | SHA-256 |
|---|---:|---|
| Sparse game stream | 191,715 | `0ec77ab6e1453ea8841dba8c02beef071d8763b47c5337323e4f9d44a10b291a` |
| Source ordinals | 350,147 | `94538e73788190d0a1ec212d68fb40ba1745af1bea73a4e6cbabd3abefac6c07` |
| Changed fields and omitted ranges | 739,934 | `e0c0f90f7a193d875746b7c22876a76c6236d67176de307ed4f7d8dbf3b552ad` |

### Offline reproduction

Run `compose_game_inputs_98785.py MANIFEST ORIGINAL BLAST_MAP OUTPUT --input parent=PARENT --input slam=SLAM` using `slam-child-manifest-98785.json` and save its output as `RECEIPT`. Run `verify_slam_child_98785.py MANIFEST RECEIPT ORIGINAL OUTPUT --input parent=PARENT --input slam=SLAM --evidence parent=PARENT_RECEIPT --evidence slam=SLAM_RECEIPT` to verify every original frame, current target field and producer binding. Use `audit_game_projection_98785.py` with the two current hashes and `--private-delta` to generate the full private ledger. The original opening still has 33 consecutive inputs through loop 65, with the first omission in loop 68. All 308 target sync words remain unresolved.
