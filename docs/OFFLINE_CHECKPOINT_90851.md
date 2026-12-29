# Offline TEN checkpoint at 90,851 represented inputs

This is a private ZIP containing partial 98858 streams and their evidence. Do not rename it to a replay. Two fresh builds gave 5,343,614 bytes with SHA-256 `e2b6c0ab309ba17d45ea1e61ece203ab4743196c343b0e001f288ba2f2dd45f2`. [Inventory](../observations/offline-checkpoint-90851.json) · [Independent inspection](../observations/audit-offline-checkpoint-90851.json)

| Member | Interpretation |
| --- | --- |
| `inputs-90851.zip` | 77,262 encoded input frames. The source mapping assigns 90,851 records to them, including 13,589 paired updates. The nested [28,414-input baseline](CHECKPOINT_28414_98858.md) preserves the entire 41810 file, both synchronization members, adapted-map setup work, messages, the earlier field ledger, and 349 conditional tracker events through loop 690. |
| `startup/` | The measured 119-byte header, unchanged 52-byte loading information and all 65 resumable records in their original order. The reversal file contains the old header and removed color words. |
| `alternatives/lobby/` | A [separate policy](CONDITIONAL_LOBBY_98858.md) for the 140 missing role and readiness defaults. Only 441 assignments are qualified. The alternative still leaves the Brightwing voice word unresolved. |
| `command-provenance.private.json` | One entry per command. All indices are zero-based source ordinals. The command issue, original full descriptor, accepted translated descriptor, paired target, last selection, sequence and followers are independently recoverable. The omitted-ordinal list is disjoint from the represented records and from the 258 releases without a target object. |

The trace groups 81,863 command-family records into 20,993 issues. An accepted descriptor witness is the first accepted parent issue with the same issuer and descriptor. It supplies the translated descriptor only. The last full source order records the actual command context. Sequence, time, issuer and target belong to the recorded issue or its own paired update.

## What still blocks an assignment

Each omitted record is counted once. When a command issue is missing, its updates inherit the issue's first blocking reason. A later update without its own unit operand has a separate category if the initiating command is present. Counts reflect dependency chains. Resolving the first cause can expose another requirement.

| First cause | Affected source records |
| --- | ---: |
| Missing target generation or snapshot for a fire record | 4,312 |
| Incomplete selection | 3,171 |
| No explicit target update for a targeted order | 2,179 |
| Full historical order still unresolved | 939 |
| Missing follower target | 252 |
| No accepted descriptor translation | 184 |
| Missing sequence | 6 |
| Other event classes, including 998 sound reports and 143 selections | 2,105 |
| **Unresolved** | **13,148** |

The prefix ends before ordinal 33, event 46 at loop 68. Dynamic tags in several branches assume that virtual units keep the recorded slot and generation. The original contains 28 accepted full orders with recorded position discrepancies. Eighteen conflicting detached fields are excluded from fire expansion. Six earlier orders and 17 added orders fall in changed revival windows. No target execution has validated those assumptions. All 308 source sync records are intact. No target value has been established. The mod checksum, current server lobby, full tracker and simulation remain open. Native playback is unverified.

## Reproduction

Prepare the input package, startup members and conditional lobby using their individual producers and control audits. Use a fresh private destination. The final audit checks the pinned subpackages and reconstructs issue groups from recorded ordinals with an independent temporal index. It does not need an extracted copy of the archive.

```text
python offline_checkpoint_98858.py TEN INPUTS_90851_ZIP STARTUP_DIR CONDITIONAL_LOBBY_DIR observations/fire-record-evidence-98858.json PRIVATE_ZIP
python audit_offline_checkpoint_98858.py TEN PRIVATE_ZIP
python -m unittest test_offline_checkpoint_98858
```
