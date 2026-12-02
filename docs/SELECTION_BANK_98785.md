# Reconstructing selections on build 98785

Of the 158 selections in TEN, the producer encodes 13 primary-hero selections and the owner's first Dragon Knight selection. Four are already in the 21,052-event projection, leaving ten additions. The vehicle was present on the map at startup. In four physical Dragon Shire recordings the player selected that vehicle after its first ownership transfer, three after one loop and one after two. TEN selected it after one loop. [Selection evidence](../observations/selection-bank-98785.json)

For 64 other selections, the command adds the active player's Symbiote. Two current Abathur recordings identify selection link 438 with priorities 9 and 1 and count 1. The source link was 302. Flipping each unresolved bit and decoding the result independently identified exactly the 32 bits of the target instance tag. The other 88 bits of each enclosing frame are fixed, including its original inter-event delta. For 66 removals the recorded wire format admits two alternatives, depending on which selected tag sorts first. The producer saves the masks and alternatives in a private file beside the 14 complete events. [Independent bit verification](../observations/selection-bank-independent-98785.json)

An independent check uses tracker birth and death generations, the player who owns the Symbiote, selection times and the number of additions. It predicts each attachment tag and later removal mask before comparing the two physical frames. All 64 qualifying pairs in TEN and all 138 in two current recordings match byte for byte. Both relative tag orders occur in each replay. Six additions and six removals in one current replay share a loop with their tracker boundary, so their within-loop ordering remains open. The converted TEN match still needs its own 98785 Symbiote allocations. [Lifetime verification](../observations/selection-lifetime-pairs-98785.json)

### Reproduction

Run the producer with the immutable source, historical gate map, ordered map, Concentrated Blast map, map mechanics, hero timer curve, Abathur catalog, a fresh output directory and the pinned control cohort. The map-binding check authenticates the progression from the gate map to the Concentrated Blast map. The target unit births used here depend on the modeled opening tracker. Sonya's later independent control recording has its own receipt.

```text
python selection_bank_98785.py TEN GATE ORDERED BLAST MECHANICS CURVE ABATHUR OUTPUT --controls CONTROL ...
python verify_selection_bank_98785.py TEN TRACKER_PREFIX OUTPUT SELECTION_RECEIPT
python selection_lifetime_pairs_98785.py TEN SKY_TEMPLE INFERNAL_SHRINES
```
