# Abathur’s Symbiote Stab point commands

The detached build-98785 stream carries 102 TEN point-command attempts during an explicitly selected Symbiote’s lifetime. It translates source ability link 172 and flags `0x100` to observed current link 202 and flags `0x2100100`. It keeps each original command index, target coordinates, sequence, issuer and loop, and supplies the absent target vector. Two target serializers agree on all 2,428 bytes, SHA-256 `ee9e562b5a373de862c27d545134b4625ced584ee40062688475948c315630cd`. An independent readback joins every output to its original ordinal and checks all fields. [Positive controls and output](../observations/symbiote-stab-98785.json)

| Recording | Explicitly selected Symbiotes | Typed point issues inside one live selection | Of those, with no live Monstrosity | Abathur typed point issues outside attachment |
|---|---:|---:|---:|---:|
| TEN, 41810 | 69 | 102 | 72 | 87 |
| Sky Temple, 98785 | 67 | 164 | 164 | 85 |
| Infernal Shrines, 98785 | 71 | 153 | 153 | 196 |

The verifier associates Abathur’s lobby slot with the tracker setup and hero. It applies the physical selection deltas in game-event order, unpacks each added unit tag at the corresponding build’s index/generation boundary, and joins it to the owned unit’s tracker history. All 419 admitted attempts occur strictly inside a uniquely identified Symbiote’s lifetime while that particular unit remains selected. In each match, the identified link appears exclusively on Abathur point issues during attachment. The other typed point links occur outside it.

The historical Symbiote Q card names Stab as its skillshot. Its W, E and cancel buttons serve different actions. On build 98785, Symbiote’s Ability1 button executes `AbathurSymbioteStab`. Its target effect starts `StabCreateSet`, then a persistent effect references the Stab missile launcher. The Hivemind handler also issues this named ability, index zero, against the event’s target point. The checked Blast map preserves those definitions. The recordings carry numeric ability links. Assigning their names uses the catalog and independent recordings.

Both current Abathurs chose Ultimate Evolution and had zero Monstrosity births throughout their matches. The ordinary Symbiote has a behavior that disables its attack. The shipped Monstrosity-host trigger checks the host type before removing that behavior and granting the Deep Tunnel carry behavior. Another trigger repeatedly places the Symbiote at the host’s position. Generic movement can still be issued, and TEN records eight implicit point orders while attached. Those have an absent ability. In twelve current matches without Abathur, 120 player seats issued 263,047 implicit and 39,388 typed point commands. None used link 202. Another typed link, 26, appeared for 45 different hero names. [Controls without Abathur](../observations/symbiote-stab-negative-98785.json)

The stock ability has two charges, a three-second charge time and a one-second cooldown. Sixty-seven current repeat attempts on the same living Symbiote are less than 16 loops apart, including repeat issues during a single loop. The reconstruction records attempted inputs. Cast acceptance, target-map selection state, missile creation and hits still require independent evidence.

```text
python symbiote_stab_98785.py TEN HISTORICAL_CATALOG STOCK_ABATHUR_XML STOCK_GAMEDATAHELPERLIB BLAST_MAP NEW_PRIVATE_DIRECTORY --controls CURRENT_ABATHUR_REPLAY_1 CURRENT_ABATHUR_REPLAY_2
python test_symbiote_stab_98785.py --readback TEN NEW_PRIVATE_DIRECTORY
python test_symbiote_stab_98785.py --negative TWELVE_CURRENT_NON_ABATHUR_REPLAY_PATHS
```
