# The custom map resource list compared with 17 recordings

The 17 build-98858 recordings cover seven distinct ordered resource stacks. All start with the same four handles as the custom map with attackable wells. Every stock map inserts at least one further resource before its map. None provides a measured setup checksum for the custom five-handle list.

Five stock stacks occurred unchanged across 98785 and 98858. Their mod checksum changes have five distinct XOR differences. The original seven current controls predicted the checksum of two further recordings that used an identical full stack and map word. The other eight recordings in the second group did not reproduce a stack from those seven. [Measurements](../observations/resource-cohort-98858.json)

Run `python resource_cohort_98858.py MOD_WORD_98785_RECEIPT PROJECTED_DETAILS NEW_RECEIPT CURRENT_CONTROLS...` with the 17 pinned current recordings. Each recording supplies its ordered handles in initData, details and the lobby prefix. The archive digest verifies its identity.
