# Which part of the terminal command changed?

`J12-21274` compares two inputs. First it tests the primary pointer. With that pointer unchanged it compares the 20 bytes addressed by the secondary input. A replacement pointer with matching contents can pass. Changing any one of the first 20 bytes prevents this early return. Changing byte 20 alone leaves it intact.

The disabled path uses four words. The enabled path with no first table reserves 18 and leaves the last word untouched. With one, four or eight tables and no nested subtable, the probe observes 12 words followed by 14 reserved words per table. Each table leaves its last word unwritten. For the three controlled color channels the first packed output uses the product shifted right by eight, capped at 255.

| Low mode in `J12-21254` | Cold words | Only the header needs refresh | Same primary pointer |
| --- | ---: | ---: | ---: |
| 5 | 136 | 4 | 0 |
| 7 | 166 | 14 | 0 |
| Other tested modes | 2 | 2 | 0 |

The nested comparison uses the address of the object payload at `+0x1C`. The longer route also uses a 60-byte aligned move. Keep the alignment condition. A separate unaligned two-byte experiment ran outside its synthetic copy window and was discarded as a general contract.

The test watches the independently allocated output for reads as well as writes. None of these calls read the resulting payload from that area. An earlier [investigation](../methods/README.md) left the first downstream reader open. These controls narrow the search to later code. They do not identify that reader or establish visible output.
