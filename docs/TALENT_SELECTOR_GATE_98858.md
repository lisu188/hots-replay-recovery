# Index, tier and column in the talent writer

The [static verifier](../talent_selector_gate_98858.py) checks whole image sizes and hashes for 98348, 98785 and 98858 and the separate 98348 instruction reference. It checks ten IDA ranges, 52 relative targets and 65 selected operations. All RVAs in the explanation refer to 98348. The [receipt](../observations/talent-selector-gate-98858.json) records the PE metadata observed in all three images.

## What the writer uses

The selected callback at B612D0 loads the event's unsigned index from +30 and passes it to B10720. This is the [conditional callback path](NATIVE_TALENT_STATE_WRITE_2026-10-27.md). Its upstream unit, owner, bitmap, event dispatch and record resolution checks remain prerequisites.

In B0E870, B10220 and B10720 the index must fit the resolved count at +500. Each routine multiplies it by 64 and adds the pointer at +510. The same operations appear in the B0F160 query and B0FAA0 prior-choice scan. The shared copy helper 50B800 copies the talent reference at +0, tier at +8 and column at +C. These offsets agree with the [field registration](NATIVE_TALENT_FIELD_BRIDGE_2026-10-27.md). The same registration sequence associates two further arrays with this record.

| Field | Entry offset | Registrar call |
| --- | ---: | ---: |
| Talent | 0 | 50D698 |
| Tier | 8 | 50D6D2 |
| Column | C | 50D708 |
| PrerequisiteTalentArray | 10 | 50D73E |
| RestrictedTalentArray | 28 | 50D771 |

B10220 reads the tier from the local entry at stack +38. Each required reference must match a prior selection. An empty restriction group contributes no veto. A nonempty group whose members are all present rejects the purchase. At B0FAA0, the search is limited to the lower of the entry's tier and 32. It reads earlier slots and compares 16-bit identifiers at B0FC07. Translating that comparison to names requires resolved references with unambiguous identifiers. The model accepts only explicit named requirements and exclusions and assumes this correspondence.

The tier check at B0E6E0 excludes a disabled or out-of-range tier. An enabled lower tier with a matching rule must already have a choice. The current tier must have a rule, an empty cell and a sufficient unsigned level. In B10720 the tier at B108EF selects the destination cell. At B10934 the incoming flat index is the stored value. The later reassessment of existing choices is outside this first-store model. For consecutive purchases with no higher-tier entries, there are no later populated choices to reconsider.

The column does not enter the modeled comparisons or destination address. It still controls the corresponding Galaxy display and award name. The model makes no claim that the full engine ignores columns. Array order, enabled tiers and player state matter. The earlier resolver and bitmap paths remain explicit assumptions.

## Cross-version evidence

Twenty selected sites have unique seven-entry unwind neighborhoods in direct and two-step mappings. The event reader itself has no unique unwind match. Its pointer and the writer's pointer were read from the recorded method table offsets in each original PE. Literal checks locate the unique SHeroTalentTree name in the catalog region of each image, validate both type descriptors and match the five field names at their relative offsets. The table and the type names use different shifts between releases.

The [inverse test](TALENT_INVERSE_98858.md) checks current awards independently. No 98858 instructions were executed or inferred solely from later metadata. These checks do not prove availability of any specific option in the custom match or native playback.

```text
python talent_selector_gate_98858.py PE98348 PE98785 PE98858 TEXT98348 FRESH_REPORT
python -m unittest test_talent_selector_gate_98858
```
