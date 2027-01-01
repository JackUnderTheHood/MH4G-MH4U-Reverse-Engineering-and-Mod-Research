# Regional hook inventories

The builder checks **59 shared sites per game**. The full Meadow, Feedback and v1.2.8 lists cover more hooks. They overlap with these 59, so adding the two counts would count some sites twice.

Use the [target table](../../catalog/targets.json) to identify the unmodified program by title ID, update, languages, load address and SHA-256.

| Region | Header | Groups |
| --- | --- | --- |
| MH4G JPN v1.2 | [JPN](jpn/hook_inventory.hpp) | 17 resident, 3 observer, 39 Q9 |
| MH4U USA v1.1 | [USA](usa/hook_inventory.hpp) | 17 resident, 3 observer, 39 Q9 |
| MH4U EUR v1.1 | [EUR](eur/hook_inventory.hpp) | 17 resident, 3 observer, 39 Q9 |

For each site, the builder checks the four bytes that should be at that virtual address. It also restores the original CRLF line endings of the generated header.

The [full R2 lists](../../catalog/hooks.json) cover 235 sites per title for Meadow. Feedback test.7 has 237 in Japan and 235 each in USA and EUR. Version 1.2.8 has 276 Japanese and 273 sites for each Western build. This includes eight early damage sites per title. See the [281 callback names across all titles](../../knowledge-base/regional/release-hooks.tsv) and the [two startup checks](../../knowledge-base/research/launch/admission.md). The [GP IPS patches](../../weapons/charge-blade/shared/ips/references.json) have separate address lists.

The [regional research index](../../knowledge-base/regional/README.md) links the 59-site and full R2 evidence to separate entry, hook and field tables. The later Guild Quest and outfit checks have their own build identities. Use [the six v1.2.8 package rows](../../knowledge-base/regional/packages-128.tsv) to match the platform and region first.

Check addresses individually. A single offset between Japanese and Western code will not work for every field. For example, the gameplay actor and HUD owner can both be valid and still refer to different objects. See the [regional correction](../../qol/features/regional-fixes.md) and [research notes](../../knowledge-base/topics/native-infrastructure.md).
