# Windows client identity for 2.57.1.98858

The EU and US release entries on 2026-12-11 pointed to build configuration `6771afb0d195e1fc304d352fb00613c9`. The installed build configuration had the same key and content root. Both release configurations list Windows code for EU and US in their install manifests.

| Build | Windows x64 file length | Full SHA-256 | Executable content key |
|---|---:|---|---|
| 98785 | 53,571,792 | `e85cd9bd26746c0404956ccd187595dc5abfcb2c1a12c3c27ea06396ce360255` | `b1c19cef97509ae4648979df666fa0df` |
| 98858 | 53,588,176 | `979c24d87e60a40c36d540bbe39a926bfa55497ffc3dd6ef1bf5991b70fbf3e1` | `dc3e3f102d53b29b6954fa509e358bf6` |

The current executable came from the local installation. The previous installation directory was empty. To retrieve just the old executable and its supporting metadata from Blizzard, use an empty private output directory.

```sh
python tact_restore.py --server https://eu.cdn.blizzard.com --server http://level3.blizzard.com --cdn-path tpr/Hero-Live-a --build-config 4e1fa2fae363e4c561fa8b038970389b --cdn-config c34b1c630a1834ea835e6401212eebed --name Versions/Base98785/HeroesOfTheStorm_x64.exe --expect-size 53571792 --expect-sha256 e85cd9bd26746c0404956ccd187595dc5abfcb2c1a12c3c27ea06396ce360255 --max-download-bytes 167772160 --output-dir PRIVATE_RESTORE
python client_provenance_98858.py PRIVATE_METADATA PRIOR_PE CURRENT_PE --fetch-manifests
```

The successful previous-build restore transferred 136,811,606 bytes including metadata. The second command verifies both PE version resources and whole files against their install entries. Repeating it without the fetch flag works offline. The install entries share the same build-replay-hash, while their content roots and build-fixed-hash values differ. Conversion and synchronization require separate evidence.
