# Moving item identity and equipment growth

## Historical matching rules

The prototype stored one session binding for each of the six worn appearance positions. Changing the underlying record could invalidate the binding. MTG1 replaced that arrangement with one donor for each of 1,500 box records per save slot, preserving the full 28-byte item witness. That gave each of two independently owned copies its own appearance. A same-position exact match was the simplest planned restore. Movement, dye, removable decorations and upgrades exposed cases where a byte comparison alone is insufficient. [AS004, AS009, AS014]

The following feedback stages accumulated additional evidence.

| Stage | Matching method |
| --- | --- |
| test.1 | One-to-one movement, stable destination and corroborated rename |
| test.2 | Directed weapon upgrade paths including multiple steps and simultaneous moving or upgrading |
| test.6 | A common plan for title, box names, icons and model reads |
| test.7 | Honing, armor progression, bowgun parts, relic growth, ordinary and evolving Kinsects |
| official 1.2.7 | Rebuild binding on the next admitted local model read after direct equip |

The final matcher favors exact records and stable positions, observed equipment, then compatible moves or permitted progression. It must assign each appearance at most once. Two indistinguishable equipment copies exchanged while all observable bytes and positions agree have no unique serial number in this recovered representation. Deterministic ordering gives repeatable results for that case. It cannot reconstruct a lost appearance or identify which copy the player intended. [AS014–AS017]

Marker information resides in unused donor-zero rows in the original bank. A character marker `ff` plus `MT2` contains a checksum of the 19 native personal appearance bytes, and an item hint `fe` protects the first four bytes of a still-unbound item. Where both occupy a row, the hint starts at `+8`. On a renamed hunter the slot and sex must match and the new name is nonempty. With a character marker, one exactly matched tracked record with ID over 10 is required; without it, two matches are required. A conflicting marker or unrelated records causes refusal. A failed passive restore leaves the private file intact. These markers are application metadata, with no change to native item data. [AS014]

## Growth rules as structural identity evidence

Native progression must be distinguished from an arbitrary replacement that resembles an upgrade. The test.7 code validates direction, kind, relevant tables, bounds and unrelated record bytes separately. The smithy audit exercised native record writers and linked structural predicates with synthesized records.

| Change | Recovered evidence used by the matcher |
| --- | --- |
| Ordinary weapon forge | Directed, potentially multi-stage child chain in the class definition table |
| Armor levels | Per-definition eight-byte schedule, including runtime schedules |
| Honing | Upper two bits of the halfword at record `+0x12` (`+0x13` high two bits); protect the other bits |
| Bowgun attachments | Bits 3–7 of byte `+1`; guard lower three bits |
| Eligible relic polish | Clear bit 0 of byte `+0x10` under native type checks |
| Relic level | Low byte at `+0x0e`, increasing through level 3 |
| Ordinary removable jewel | Each changed u16 at `+6`, `+8`, `+0xa` must be within native exclusive limit `0x122` and unlocked |
| Armor custom color | `+4` RGB565 and limited `+0x13` modes, with unrelated values protected |

The armor pigment modes permitted by the identity matcher are `00`, `20`, `40` and `80`. The native armor writer remains authoritative. Storage of a separately chosen appearance pigment in v1.2.8 is a distinct change described in [outfits.md](outfits.md). [AS009, AS014, AS017]

## Insect Glaive

The native copy segment at JPN `0x00c0a794` copies a full ordinary weapon record. When both the origin and destination are Insect Glaives, the copy is specialized to weapon ID and socket fields, preserving the existing growth data. The caller at `0x009cf858` writes species separately. Thus the weapon forge graph and the insect species graph are two independent relationships. The species predicate admits the appropriate one of the two ordinary start families, uses the directed children at correct levels, and retains fixed species for fixed native entries. [AS017]

Feed-only changes can alter the four lane halfwords within `+0x14`–`+0x1b` while leaving the stored level unchanged. The observed byte ceilings 90 and 108 constrain the compatibility check. Downward levels, unrelated species, unexpected field changes and unsupported branches fail. This is an identity predicate and the original game still decides costs and eligibility. Every observed native evolution gate was crossed in synthetic tests with and without a simultaneous weapon change. [AS014, AS017]

## Cross-region audit

An independent table and replay pass checked 2,600 weapon definitions and 4,830 armor entries in each of the six region/platform builds. The JPN direct weapon edges were 1,926 versus 1,911 in USA/EUR, including 100 Insect Glaive edges in each. The native data account for the 15-link difference, including Charge Blade 35 to 36. These counts concern structural paths. For example, 100 glaive edges gave 1,100 native level-gate checks and 748 immediate reachable combinations, of which 560 involved both weapon and species. [AS017]

The armor checks covered 3,160 ordinary items, 1,250 relics and 420 runtime-schedule entries. The first pass placed the synthetic dynamic schedule at the JPN offset `0x3240` for all games, creating 420 false zero limits in each Western run. The corrected pass recovered `0x3304` separately from Western addressing. The final zero-growth armor counts were 37 JPN and 86 for USA/EUR. The extra 49 Western zero schedules are present in the original code data. Maximum observed ordinary cap was 44. Synthetic schedules of 20 and values 1 through 63 tested the dynamic path, with no live player's schedule available. The final comparison found no missing forge branch in the cases evaluated and did not alter the patch. [AS017]

The official 1.2.7 replay then exercised 396 consecutive immediate box model reads per linked regional or preview target, alternating two bound copies and one unbound copy for every weapon class and armor slot. It also checked foreign records and moved equipment. A player later reported reequipping a previously transmogged armor set and seeing it immediately. Details of region and platform were incomplete. The older archived correction and newer report have separate scopes. [AS016]
