# TEN header, loading information and resumable records

The converter writes three separately checked payloads. It does not insert them into an old replay or claim the rest of the archive meets the client requirements.

| Payload | Original bytes | 98858 bytes | Decision |
| --- | ---: | ---: | --- |
| MPQ user-data header content | 119 | 119 | Rebuild all eight fields with the original 19,732 loops |
| `replay.load.info` | 52 | 52 | Preserve the complete original bytes |
| `replay.resumable.events` | 1,195 | 935 | Convert all 65 physical records, retaining order and the full user data |

## Reference evidence

The [83-file profile](../observations/reference-cohort-98858.json) pins sizes and SHA-256 values. Its primary group matches the [80 earlier recordings](../observations/fire-record-evidence-98858.json) and three additional games form a separate check. All 83 game streams have distinct hashes. The controls are tournament matches. They establish the physical encoding here, without settling TEN's Quick Match choices.

All eight header fields agree across these recordings after normalizing just the elapsed loops. The named protocol writer and the independent numeric header codec reproduce the same bytes. TEN retains its signature, replay type, elapsed loops and time scaling. Tags 1, 5 and 6 encode 2.57.1.98858, root `38e51a5494abb1b49d61d36343cf9ec3` and the data build. Tag 7 carries the observed 16-byte zero compatibility field. The 41810 fixed-file hash occupies the same tag in the old schema and is preserved with the original header in the private undo record. The result hashes to `6723eb41b1a7307627c4ccabf0dda24c1812d665062309f6b00f7e79835ffb09`. The loader's separate module checksum remains unknown.

The load information is identical to TEN in all 83 controls. Each current resumable record has a four-byte loop, one byte each for kind and user, a two-byte UTF-8 byte length and the name. Kind zero occurs 34 times across 24 recordings, with all names matching the initial data at that user index. It does not occur in TEN. Kinds 3 and 5 have user 16 and no name. Kind 5 coincides with the tracker gate event. A score result occurs on the loop after kind 3 in each control and in TEN. This observation alone does not determine the contents of any score result.

In 25 controls and in TEN the physical records are not chronological. Preserve their order. Removing one four-byte color word per original record recreates the earlier 935-byte projection independently of any R8 package. The private undo data restores the legacy colors and the exact source stream. No names or color values are published.

## Reproduction

Use the blob-exact protocol export and a new private destination. The first command accepts one or more local folders of reference files. Only the index records local paths.

```text
python reference_cohort_98858.py observations PRIVATE_INDEX RECORDING_FOLDERS
python startup_members_98858.py TEN PRIVATE_INDEX observations PRIVATE_MEMBERS
python audit_startup_members_98858.py TEN PRIVATE_INDEX observations PRIVATE_MEMBERS
python -m unittest test_startup_members_98858
```

[Generation receipt](../observations/startup-members-98858.json) · [Independent check](../observations/audit-startup-members-98858.json)

Two builds with independently resolved locations agree on all five files, including the undo record and receipt. The audit verifies the normalized header and all load members again, recovers every legacy frame by its byte offsets and refuses 12 single changes. No target synchronization value, client acceptance or playback is established.
