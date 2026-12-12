# Immediate command-manager closure after a point issue

The converter reconstructs **62 build-98858 state-zero manager frames**. Each closes an ordinary point command with target flag `0x88108`. Its complete issuing frame already exists in the protected 22,433-row projection. TEN supplies the user, loop and state. The earlier issuing frame supplies the missing sequence. This branch takes the partial game input stream to 22,495 rows and reduces its unresolved manager events from 33,423 to 33,361. [Branch measurements](../observations/direct-manager-closes-98858.json)

For each user, the manager must immediately follow the issue in the same game loop. The check tracks command issues, target updates, managers, reset, selection or control-group changes, player joins and departures. The issue has no explicit ability, vector, other unit or unit group. Its key occurs on exactly one issuing command for that user. The verifier admits the pair before examining the manager's physical key.

| Independent recording set | Complete qualified pairs | Recorded manager key |
|---|---:|---|
| 24 original 98858 references | 2,690 | Equal to issue in 2,690 |
| 3 additional 98858 recordings, after fixing the rule | 180 | Equal to issue in 180 |
| 14 build-98785 recordings | 1,385 | Equal to issue in 1,385 |
| 4 independent build-41810 recordings | 278 | Absent in 278 |
| Original TEN | 66 | Absent in 66 |

Every eligible flagged issue in these samples has this immediate manager. Removing the flag requirement breaks the predictor. With ordinary flag `0x80108`, 988 of 7,455 otherwise equivalent pairs in the first 24 current recordings close a different sequence. Another 96 of 429 differ in the three held-out current recordings. Both the enclosing physical issue and manager frames were re-encoded in each qualified pair. [Verifier](../direct_manager_closes_98858.py)

Four old issuers with this flag fall inside intervals when the projected primary hero would still be dead. The converter withholds their manager ordinals 29,820, 35,595, 44,909 and 56,841. The remaining 62 frames occupy 485 detached bytes, SHA-256 `a8acfce3f19ac5b99b0b61bdefe7eaa8fd086d64c5718277a7fb708f7298b3af`. A separate auditor reconstructs each native frame directly from the actual original pair and the already encoded target issue. It composes 22,495 rows, then recovers the 214,133 original parent bytes and its exact ordinal ledger. [Independent audit](../audit_direct_manager_closes_98858.py) · [Audit measurements](../observations/direct-manager-closes-audit-98858.json) · [Death-window evidence](ORDERS_WHILE_DEAD_98858.md)

The 27 current recordings contain 662,635 managers, all in state zero. The verified build-98348 listener performs two ordered command-object operations for state one and one for state two. None of TEN's 1,446 state-one or 14,989 state-two records is suppressed by this rule. Determining their current representation still requires the object's creation and state for the affected user. [Native listener](COMMAND_MANAGER_LOOKUP.md) · [Historical transition evidence](PUBLIC_COMMAND_TRANSITION.md)

```text
python direct_manager_closes_98858.py COMMAND_CHAIN_FINAL_JSON REPLAY_PATHS_JSON PARENT_22433 AFFECTED_JSONL NEW_BRANCH_DIR
python audit_direct_manager_closes_98858.py TEN_ORIGINAL PARENT_22433 BRANCH_DIR NEW_AUDIT_JSON [--composed COMPOSED_DIR]
```
