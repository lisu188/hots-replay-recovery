# Hero role filters in TEN_GREYMANE

The original records ten named hero choices in attribute 4002 and omits the six role-fill attributes 4047–4052. The verified build 98348 consumer selects the catalog role for a named hero and skips the six filter reads. An unrestricted Auto Select mask is relevant on its `Rand` branch. TEN never enters that branch with its recorded hero choices.

## Physical role declarations

Both original PEs contain the following six contiguous 24-byte rows. The first real row is at RVA `0x26ae628` in 98348 and `0x26b1628` in 98858. Each row supplies a FourCC, attribute ID, localization key pointer and string length. The 98348 ordinal accessor links the data to the reader and writer. The bit column follows the 98348 code.

| Ordinal | FourCC | Attribute | Mask bit |
|---:|---|---:|---:|
| 1 | Tank | 4047 | 0x02 |
| 2 | Brus | 4050 | 0x04 |
| 3 | RAsn | 4049 | 0x08 |
| 4 | MAsn | 4052 | 0x10 |
| 5 | Heal | 4048 | 0x20 |
| 6 | Supp | 4051 | 0x40 |

## Recovered 98348 behavior

At `0x1dad7e9` the routine requests attribute 4002. On the available-data path, `0x1dad83a` tests the selected hero against `Rand`. A named hero goes through the hero-role getter and jumps past the filter loop at `0x1dad85e`. A random hero enters the loop. Ordinals 1–6 go through `0xa50100` and the attribute getter. The Boolean parser at `0xa50430` recognizes `yes` and `no`. The caller sets or clears the bit for that ordinal. Six affirmative inputs yield mask `0x7e`. For a given named hero, changing any combination of these six inputs leaves the result of this reader alone unchanged.

The writer also distinguishes random and named heroes at `0x1db4941`. Its candidate mask comes from a list for a random hero and a single catalog role for a named hero. At `0x1db49a6` and `0x1db49b2`, a separate owner mask at offset `0x2c8` gates all writes and each individual write. For enabled ordinals it formats that role bit as `yes` or `no` at `0xa4fa80`, resolves its attribute ID and calls the updater at `0x1db4a10`. The recovered writer therefore cannot determine the serialized tuple from the final hero choice alone. Its invocation and owner mask in the hypothetical TEN lobby are unresolved.

## Build 98858 and scope

The two pinned original files establish identical role declarations in both builds. Five-entry unwind neighborhoods map the old reader and writer sites uniquely to 98858 candidate RVAs. They establish function layout and do not verify the current instructions. Direct current reader and writer semantics remain unverified. In native 98858 controls the six declared defaults and all 1,140 actual choices are affirmative. The companion lobby study counts another 180 affirmative choices in three older Quick Matches. None of these observations selects a value for the 60 missing TEN fields. The output admits zero wire assignments. The observed default is available for a separately identified migration policy if preserving named-hero behavior for this reader is the intended criterion.

## Reproduction

With the recovery repository and its replay dependencies on `PYTHONPATH`, run `python native_role_filters_98858.py PE_98348 PE_98858 STATIC_TEXT_98348 TEN_41810`. Compare JSON output with the tracked receipt. The checker pins all four inputs, validates six instruction windows and five direct calls, verifies both PE tables, maps the selected unwind neighborhoods and reads the ten physical original hero FourCCs. See [the checker](../native_role_filters_98858.py) and [the receipt](../observations/native-role-filters-98858.json). Physical controls and the Auto Select panel are covered in [the companion lobby study](LOBBY_ROLE_CONTROLS_98858.md).
