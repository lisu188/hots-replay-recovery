# Replay resources for the attackable-wells map

The separate historical-layout map has SHA-256 `3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e`. In `replay.details`, changing the last of the five EU resource handles is the entire physical difference from the Concentrated Blast map. The two maps declare the same map-file checksum, `0x2d44411f`. The updated details member is 1,165 bytes. [Map and resource evidence](../observations/well-resources-98785.json)

The verifier rebuilt the 4,222-byte setup template from the protected R8 source using both serializers. It also compared the resulting fields against the parent Blast template at 35 mod-checksum settings. For any *identical* mod word in the two templates, the map handle changes the setup-cache CRC by XOR `0xc1a0b736`. CRC-32 is affine for fixed-length inputs and the test covers zero and all 32 basis vectors. All 32 unknown mod-word bits still affect the cache CRC, and its 16-bit fold has rank 16. The two private files contain the details member and the known setup fragments. The actual mod checksum, the complete simulation and playback remain open.

The map also preserves the historical geometry used by all 17,593 original camera updates. The camera exporter checks the map extent, authored starts, camera coordinates, physical user, absolute loop and optional fields. It rebuilds 140,419 bytes in a standalone stream, SHA-256 `fcf418fed5f099e1f763193422bfb7d1ae47563903f59ce5165879219351f68c`. Removing the other events from the checked 21,299-input Blast stream independently reproduces those bytes and every camera ordinal. The 79 follow-only inputs preserve the follow flag. The identity of the followed unit depends on the running simulation. These events already contribute to the 21,299 count. [Camera readback](../observations/well-camera-98785.json)

```text
python well_resources_98785.py R8 COCKTAIL_MAP COCKTAIL_SETUP_PARTS COCKTAIL_DETAILS BLAST_RESOURCE_DIR WELLS_MAP WELLS_MAP_RECEIPT NEW_OUTPUT_DIR
python well_camera_98785.py ORIGINAL_TEN GATE_MAP BLAST_MAP WELLS_MAP SLAM_COMPOSITE NEW_CAMERA_DIR
```
