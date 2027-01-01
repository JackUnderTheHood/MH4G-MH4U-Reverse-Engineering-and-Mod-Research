# Three different name and descriptor operations

## Name keys

`J12-21290` allocates eight bytes per name. The lower 20 bits of the uncomplemented CRC state provide a short key. The second word stays zero on these cases. A pair with the same key reaches a diagnostic service. A short key alone cannot establish object identity.

## Group checksums

For a kind-ten description, bits 12 through 21 of the word at `+0x14` supply a row count. The constructor sees rows starting at `+0x1C`. Each spans eight bytes. In the neutral controls the single allocation is eight times the count plus four bytes. The suffix pointer passes over the copied rows.

`J12-12432` reads a fixed number of bytes, including zeros. Match it with `zlib.crc32(data) ^ 0xffffffff` after the following preparation.

- For a length divisible by four, reverse each four-byte word independently.
- For other lengths, keep the entire input in order, including any complete leading words.

The probe checks lengths zero through 40 at each of four alignments. A five-byte input and its four-byte prefix take different paths. A name string and the bytes of a pointer to it are also different inputs.

## Name comparisons

`J12-04101` maps bytes before comparing them. The 49 ASCII controls match a lowercase comparison up to the first zero byte. A prefix sorts before a longer name with that prefix. Data after the terminator does not matter for this comparison. No text-encoding rule outside those samples is assumed.
