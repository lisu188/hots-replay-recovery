# Independent check of TEN's starting loadout

The verifier reproduced the 39 projected selections, the complete sparse attribute stream (441 of 582 records), and the complete projected setup bytes at each of 35 independently supplied mod-checksum values. The previous projection accounted for 402 attributes. All 39 additions agree with the XML catalog and the original TEN hero/skin slots. The remaining setup values agree with the previous projection for every sentinel. The actual mod checksum is still unknown. [Audit results](../observations/loadout-audit-98858.json)

The 39 selections model the documented starting equipment for a pre-2.0 match. The launch notes identify a Nexus voice line, banner and spray as the initial selections and describe announcers as replacements for the battleground announcements. In the target catalog the default banner and spray identify themselves as `NexusBanner` and `NexusCrest`. For the nine determinate voice-line choices, the verifier independently follows concrete skin and hero parents to the first effective voice line, then resolves its attribute ID. [Blizzard's 2.0 launch notes](https://news.blizzard.com/en-us/article/20721900/heroes-of-the-storm-2-0-launch-notes-april-25-2017)

The 17 original target controls, two additional 98858 recordings and two older Quick Matches supplied 840 comparisons of a physical attribute with its selected BattleLobby index. The earlier Quick Matches identify the equipment representation across versions. Only the 19 recordings of build 98858 determine current table indices. Their participating users have empty banner and spray strings in `m_userInitialData`. The user records omit the voice-line and announcer-pack fields. The equipped catalog strings appear in `m_lobbyState.m_slots`. A separate reread compared the entire proposed setup, including both user/slot groups, with the old projection after changing exactly the expected 39 slot fields.

| Voice choice | Attribute | Current indices for that code | Current index witnessed with this exact slot link |
|---|---|---|---|
| Abathur base | AB01 | 2, 7 | Unresolved |
| Sonya base | BA01 | 57, 62 | 57 |
| Greymane base | GR01 | 147, 152 | 147 |

Brightwing's slot in the original contains `Random`. Its player-initial hero and skin fields are empty. The historical server collection includes entries for the Flying Monkey, Master and Monarch skins. All 32 availability bytes are zero for each of those three entries. This observation would exclude the Flying Monkey if the 41810 selector required a positive byte for that collection entry. The selection rule and the historical account/access exceptions remain unresolved. The 98858 base and Flying Monkey skin families supply distinct voice attributes, `BW01` and `BWM1`. The verifier leaves the voice choice open. [Earlier availability study](AVAILABILITY_VECTORS_21_CONTROLS_2026-10-18.md) · [Access-rule limits](ACCESS_SEMANTICS_AND_SOURCE_LIMITS_2026-10-18.md)

Two negative checks used private copies. Specifying index 2 for the unresolved Abathur choice failed the ledger comparison. Adding the default banner to the first user-initial record, then regenerating a valid serializable setup, failed the full setup comparison.

Reproduce the check from the repository with its protocol dependencies on the Python path. The current XML archive comes from the authenticated 5,518-member build-98858 extraction. Supply the original 17 controls, the two additional target recordings named in the verifier and the pinned Quick Matches of builds 75589 and 95301. The verifier checks the identities of the replay cohort, previous setup and previous attributes. It reads private inputs and emits aggregate findings.

```sh
python audit_loadout_98858.py ORIGINAL_TEN CURRENT_XML_ZIP PRIOR_SETUP_PARTS PRIOR_402_ATTRIBUTES NEW_PRIVATE_OUTPUT RECORDINGS...
```
