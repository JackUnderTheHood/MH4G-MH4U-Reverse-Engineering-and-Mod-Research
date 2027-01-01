# Two numbering systems and one wrong digest

Which native entry did each of the ten early investigation packets describe? The files used one set of numbers for the review order and another for an earlier queue of unnamed functions. Only the first number lined up. Reading a packet number as a queue suffix would misidentify nine of the ten entries.

## How the two records were matched

Use the [ten-row crosswalk](../../functions/queue.tsv) to look up a packet, its queue name and its current JPN v1.2 ID. The crosswalk preserves the historical function extent, even when it contains a single word or a mix of code and data. It also identifies the earlier evidence packet. The original investigation is described in [the inventory study](inventory.md).

For each packet, the review used the following checks.

1. Verify the source database, the exact JPN update image, both mapping files and each complete packet against their recorded SHA-256 identities.
2. Match the native ID, original alias, inclusive endpoints, structural metrics and tags. Compare each packet row in ascending address order with the database at the same address.
3. Read the same four bytes from the private update image at each recorded address. Include data words inside the historical extent. Omitting them changes the check.
4. Hash the ordered contents of the window separately from the file that describes it. Compare the result to the JSON mapping and, where available, to the independent four-row TSV. The packet file hash includes documentation and formatting. The window hash covers only the selected rows.

## What failed

The 372 rows in the ten packets matched both the database and the update image. All ten complete packet files also matched their file digests. The JSON window digest agreed for nine packets. For packet 010 the saved digest differs at hexadecimal character positions 44 and 45, counting from one. Its row count, endpoints and separate TSV window digest all agree with the independent readback.

| Item | Packet 010 |
| --- | --- |
| Queue suffix | 007 |
| Entry | `J12-11470`, `FUN_005a3a38` |
| Address range | `0x005A3A38` through `0x005A3B50` |
| Ordered rows | 71, including three data words near the end |
| Original evidence | `EV-PHASE4-CAND-010` |
| Outcome | Keep the function identity. Reject the saved JSON window digest for this packet. |

The JSON is still useful for the queue names. The separate TSV's `canonical_stable_id` column instead follows the packet numbers. For that file, use `queue_candidate_id_by_address` and the native range. Neither discrepancy establishes why the records diverged. The original documents remain unchanged.

The [offline verifier](../../tools/verify_queue.py) reports this one known mismatch separately. An additional mismatch fails verification. A public check can verify IDs, endpoints and counts. Repeating the byte comparison requires the private inputs. See XF074 and XF075, supported by XS006, XS007 and XS031 and the ten packet records. This comparison does not identify what the game uses these ten entries for.
