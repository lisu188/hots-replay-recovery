# Talent selector order for the eight TEN heroes

The Locust Swarm parent contained 176 talent choices across eight heroes. Six trees were already ordered by tier and column. Anub’arak and Nova had earlier-tier choices behind later-tier choices in their arrays. The candidate reorders four Anub’arak selectors and 17 Nova selectors. All 176 choices retain their tier, column, talent ID and prerequisites. [Changed selectors](../observations/ordered-roster-map-98785.json)

| Choice | Parent selector | Ordered selector |
|---|---:|---:|
| Anub’arak, Underking | 5 | 3 |
| Anub’arak, Bed of Barbs | 3 | 7 |
| Nova, Covert Mission | 22 | 7 |
| Nova, Triple Tap | 10 | 11 |
| Nova, Explosive Shot | 14 | 15 |
| Nova, Ionic Force Field | 23 | 16 |
| Nova, Fast Reload | 18 | 20 |

Build 98785 stock data gives the comparison. The existing verifier was rerun on 103 physical catalogs. Each of the 91 trees with direct talent declarations ordered its choices by tier and column, across 1,941 cells. A genuine 98785 Lost Vikings replay linked an actual selector to its named next-loop award at the stock fourth column of tier two. A second 98785 replay records Anub’arak’s stock Bed of Barbs at level four, selector 3. The custom tree restores the historical level seven and uses selector 7 for that cell. These stock controls establish the target ordering convention. The converted match’s actual selection and simulation remain unverified. [Stock trees and physical Lost Vikings control](../observations/fourth-column-98785.json) and [original and stock Bed of Barbs purchases](../observations/anub-barbs-replays-98785.json)

Two builds produced identical 2,220,850-byte maps, SHA-256 `377ea28789362dc80c1a03023927321cc72934909170a1992a1d7c02111674d1`. The hero catalog changed and the remaining 72 content members matched the parent byte for byte. The released Heroes.XmlData library loaded both physical files over the pinned hero catalogs. For every hero the reader compared the entire resolved XML outside the talent tree. Inside the tree it matched complete row payloads by tier and column, omitting only the outer array index from the comparison. All 176 payloads matched, including nested prerequisites and every other attribute. All eight final trees are strictly ordered. [Independent reader](../observations/ordered-roster-reader-98785.json)

## Reproduce

The parent is the Locust Swarm map. The builder uses the existing 98785 talent-path parser and its pinned GameLib checks. Run the existing `read_talent_paths_98785.ps1` on the parent or supply the [parent reader receipt](../observations/ordered-roster-parent-98785.json). The final reader’s resolved tree digest can also be used by the talent-path projector.

```text
python build_ordered_roster_98785.py PARENT.s2ma CATALOG-MANIFEST.json CATALOG-DIRECTORY GAMELIB.galaxy PARENT-READER.json NEW.s2ma --stormlib STORMLIB
pwsh -File read_ordered_roster_98785.ps1 -ParentMap PARENT.s2ma -CandidateMap NEW.s2ma -Manifest CATALOG-MANIFEST.json -CatalogDirectory CATALOG-DIRECTORY -LibraryDirectory XMLDATA_DLLS -MpqToolDll MPQTOOL_DLL -CascLibDll CASCLIB_DLL
```
