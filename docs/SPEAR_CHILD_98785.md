# Sonya's Ancient Spear inputs in the TEN replay

The build 98785 game stream contains **21,295 of 104,257 recorded events (20.43%)**. It includes 58 additional Ancient Spear commands issued by Sonya. Another 82,962 game events remain unprojected. The first 33 events are consecutive through loop 65, with the first omission at ordinal 33 in loop 68. All 308 target sync words and native playback remain unverified.

The new commands keep the original user, loop, numeric sequence and all three point coordinates. Their ability link changes from 148 to 258 and the command flags from `0x200100` to `0x100100`. The current protocol adds an absent optional vector. The original chosen hero, tracked selected unit and tier-gated command card distinguish these inputs from Sonya's Leap and Seismic Slam. The producer checked 44 physical recordings, including Abathur using Sonya's form. The separate producer report gives the precise selection and catalog evidence. Each projected event represents a recorded input. Cast resolution, impact, damage and subsequent state still require simulation evidence.

Two independent builds reproduced the following files. The full source audit matches each admitted frame to its original ordinal and reports 17,679 unchanged decoded payloads and 3,616 changed payloads. Removing all 58 additions from the physically decoded child returns every byte of the 21,237-event parent. Selecting just those 58 ordinals returns the exact 1,380-byte detached stream.

| Private result | Bytes | SHA-256 |
|---|---:|---|
| Sparse game stream | 191,583 | `b570f2c8ae512d3eab28904b2cab86f950291a86fbbb2e2923bcb48d9b376e58` |
| Original event ordinals | 350,079 | `a47ebe316966f4e46212284ccad91b18d8d68b88aec17d5b4c0419cf4da8396f` |
| Complete changed fields and omitted ranges | 738,500 | `8ef91d9c190ce9e6d82ddc6f96edd2a74b2ec3cc1386dd7369d5560878fa9d0c` |

### Offline reproduction

Pass the frozen original replay, Concentrated Blast map and two private input folders to `compose_game_inputs_98785.py MANIFEST ORIGINAL MAP OUTPUT --input parent=PARENT --input spear=SPEAR`, where `MANIFEST` is `spear-child-manifest-98785.json`. Save standard output as `RECEIPT`. Run `verify_spear_child_98785.py MANIFEST RECEIPT ORIGINAL OUTPUT --input parent=PARENT --input spear=SPEAR --evidence parent=PARENT_RECEIPT --evidence spear=SPEAR_RECEIPT` to check both complete producer receipts and each physical source/target frame. Use `audit_game_projection_98785.py` with the game and ordinal hashes above and `--private-delta` to export the private field changes and omitted ranges.
