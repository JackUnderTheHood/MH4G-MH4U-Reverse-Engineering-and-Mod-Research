# Model selection and animation phase

On the direct route a packed range supplies a model key. Search the resource table at `+0x74` using the count at `+0x78`. Rows are 48 bytes long. The native comparison masks the row word at four to twelve bits but leaves the argument unchanged. **Zero** can mean that the first row matched or that no row matched. Check the key as well as the index. On duplicate keys the first match wins.

The particle keeps the chosen number as a single at `+0x108` and the narrowed row index at `+0x100`. A different part of that word holds a [color weight](colors.md).

## Phase record

The phase starts at particle `+0xB0`. Its first four halfwords are the options, the selected row, the length and one less than the length. A bound resource has a table through `+0x6C` with a 32-byte stride. Read the low halfword at row offset four. The fixture supplies positive lengths. It does not establish a safe native behavior for a zero divisor.

The phase stores the first floating input and the remainder of the second. Integer division truncates toward zero. For a length of seven an input of −9.5 leaves **−2.5**. The outer binder duplicates the start at `+0xC0` and `+0xC4`. Its missing-resource return is one. In that case it clears the particle option, uses a length of one and resets the following values. A populated binding returns zero. A model selector can still make another decision after that return.
