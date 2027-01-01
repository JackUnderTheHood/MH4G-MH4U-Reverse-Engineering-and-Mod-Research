# From the short decimal buffer to a text request

Start at WSF011 with a valid linked number layer. Observe the format before examining a texture or a font.

1. WSF012 returns the narrow string at destination plus four. The preceding word holds the byte length. The tested signed halfword needs at most six printed bytes and one terminator.
2. WSF014 takes a negative input limit here. An output capacity includes the two-byte zero unit. The byte count it returns includes that unit as well. A separate output reports the number of converted values. Passing no destination measures the required size.
3. WSF015 clears two 16-byte groups at `+0x10` and `+0x28`. Eight intervening bytes survive. The caller sends handle, pair owner, UTF-16 buffer, count and a stack pointer to the options.
4. The linked text update goes through handle `+0x14` before looking for an existing record at `+12`. It can mark that record directly. A missing link takes the queue route.

The tests use empty, signed, multibyte and supplementary characters. A supplementary character consumes two UTF-16 units but one reported value. With space for only one unit and the terminator, that character stays out. WSF013 also accepts selected invalid inputs, including an isolated continuation byte and historical five- and six-byte sequences. Keep validation outside this decoder when preparing new data.

The fixture runs the native formatter and converter through the request boundary. There is no renderer or screen in the test.
