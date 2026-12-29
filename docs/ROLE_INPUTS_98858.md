# Dragon Knight and Abathur inputs for TEN on 98858

The [90,851-input checkpoint](OFFLINE_CHECKPOINT_90851.md) is preserved inside a second private archive. This extension maps 93,393 of 104,257 source inputs to 79,236 physical rows. Of the 2,542 newly mapped records, 568 share a destination with a separate fire record. Removing the 1,974 new frames restores all earlier 77,262 rows and their 1,104,662 encoded bytes exactly. The new ZIP is 6,660,258 bytes with SHA-256 `f57080658958bf0ae7bb79c7495a8ff2c49ae9912fbd7994f614f51c21e7afca`.

**Conditional on allocation.** As in the lane and mobile unit projections, the input tag carries the historical slot and generation in the expanded layout. This preserves logical identity within the recording. The target allocator has not been shown to issue these tags. In particular, [Dragon Knight respawns](LATER_DRAGON_CYCLES_98858.md) cannot be allocated by a fixed rule from the preceding vehicle. The archive is a partial offline conversion.

| New direct source inputs | Count |
| --- | ---: |
| Pilot selections at the three later transfers | 3 |
| Symbiote selections and matching returns before the first mixed bank | 60 |
| Clicks on active vehicles, prior living Toxic Nests and normal Locusts | 66 + 43 + 15 |
| Ordinary orders aimed at an opposing active vehicle | 37 |

The [control observations](ROLE_CONTROLS_98858.md) bind pilot selection delays, the two owner fields and the translated subgroup links. A live pilot controls the vehicle. Upkeep changes from the pilot to the team's computer slot. For each of 488 additional detached pilot targets, the independent audit recovers the team from the last recorded possession preceding the pilot, then checks the translation back to the historical owner pair. A neutral or unpiloted target keeps both owners. Ordinary attacks also require a prior selected living opposing hero, a supported command form, matching terrain and no conflicting recorded position.

Target-unit fields in events 27 and 105 share the same type within each schema, 89 in the old protocol and 91 in the current one. The 606 extra candidate fields comprise 533 vehicle, 64 Toxic Nest and 9 Locust targets. Of these, 583 participate in a complete frame. Current Locust and Toxic Nest operands were witnessed in orders. The extension relies on their shared field layout for target updates. It keeps 50 conflicting vehicle positions, 13 failed terrain checks and two conflicting Locust positions out. The 23 earlier revival-window disagreements remain.

There are 569 new expanded fire orders, 568 paired updates and 1,181 followers, in addition to the 224 direct inputs. Of the fire orders, 244 follow a newly represented pilot selection, 34 rely on a living selected Symbiote and 57 follow its return. The other 234 acquire a previously missing unit field. All 30 pairs restore the primary hero in both bank layouts. Later mixed Monstrosity selections remain unresolved. No missing release is synthesized.

The complete trace separates 10,606 unresolved records and 258 releases without a target object from mapped records. The first gap remains at ordinal 33, loop 68. All 308 source synchronization values are preserved. No target synchronization value, full simulation or playback is verified. The startup, server lobby and tracker limitations of the previous checkpoint still apply.

[Producer receipt](../observations/role-inputs-98858.json) · [Reverse and mutation audit](../observations/audit-role-inputs-98858.json)

## Reproduction

Use the original TEN recording, the preceding offline ZIP, the adapted attackable-wells map, a fresh private destination and the two public evidence files. Preserve binary data and the indicated protocol sources from the earlier checkpoint. The audit decodes the target rows with both codecs, reads the source generations, reconstructs the indexed removals and reverses the compressed commands. Twelve deliberately changed cases are rejected.

```text
python role_inputs_98858.py TEN BASELINE WELLS observations/role-controls-98858.json observations/fire-record-evidence-98858.json PRIVATE_ZIP
python audit_role_inputs_98858.py TEN PRIVATE_ZIP WELLS observations/role-controls-98858.json observations/fire-record-evidence-98858.json
python -m unittest test_role_inputs_98858 test_fire_records_98858 test_offline_checkpoint_98858
```
