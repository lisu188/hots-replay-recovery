# Resource checksums on builds 98785 and 98858

The six stock Dragon Shire handles are byte-identical across the two builds, including all EU prefixes and their order. The map word is also identical. The mod word changes. The same comparison on Infernal Shrines gives a different change.

| Map | Recordings, 98785 / 98858 | Ordered handles | Map word | 98785 mod word | 98858 mod word | XOR change |
|---|---:|---:|---|---|---|---|
| Dragon Shire | 4 / 5 | 6 | `0x34D3C979` | `0x83799CEE` | `0x52159204` | `0xD16C0EEA` |
| Infernal Shrines | 2 / 1 | 8 | `0x7B895BEB` | `0xCAE350CE` | `0x32668E10` | `0xF885DEDE` |

The verifier pins the 12 complete recordings by length and SHA-256, checks their versions and roots, reconstructs the recorded setup with two serializers, and reads all resource handles from setup, details and the battlelobby. It groups by the actual binary handles and map word across localized clients. The receipt contains every ordered handle and recording digest. [Control measurements](../observations/mod-word-98858.json)

The custom map with attackable wells declares map word `0x2D44411F` in its own DocumentHeader. It depends directly on HeroesData. The TEN details projection lists four common EU handles followed immediately by the custom map. All six 98858 controls share the first four, then load one or three additional handles before their map. No control has the complete custom pre-map dependency list. Neither stock word nor a common build-to-build XOR supplies the mod word for these five handles.

The separately checked 98348 producer selects a pregame history entry through the index at RVA `0x34F0200`. Under that recovered representation, a count of 72 precedes 72 big-endian words, with four trailing zero bytes in the CRC input. All six modern sync-history members were empty. Across all 72 named replay members, 34,096 byte-aligned count-72 candidates were scanned and none reproduced its own recording’s mod word. A known positive control was detected. Other counts, encodings and live producer state remain open.

At that fixed count there are 2,304 unknown input bits, and the CRC has rank 32 even when variable bits are restricted to its last input word. Each possible output therefore admits `2^2272` distinct 72-word vectors over unrestricted inputs. Computing TEN’s mod word requires the selected state for its actual custom dependency chain, or independently validated code and data that produce the same state on 98858.

```sh
python mod_word_98858.py ORIGINAL_98348_PE STATIC_98348_TEXT WELLS_MAP WELLS_DETAILS SIX_PRIOR_AND_SIX_CURRENT_REPLAYS
```
