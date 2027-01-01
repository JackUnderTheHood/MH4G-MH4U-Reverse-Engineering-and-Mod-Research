# From an owner to a world segment

J12-03689 takes the service in R0, the monster owner in R1 and the two endpoints in R2 and R3. The first two stack arguments are the area and extra mask. Work backwards from `SNF015` to check what the world service actually receives.

| Destination | Source |
|---|---|
| Query `+4` | Two on the tested owner route |
| Query `+8` | One shifted left by the area using register-shift rules |
| Query `+0x0C` | J12-15938 result OR extra mask |
| Query `+0xC8` | One |
| Query `+0xC9` | Whether J12-15825 returned bit two |
| Context `+0xD8` | Temporary query pointer |

The override at J12-01380 stores **R1, R3, R2**. In the area tests 31 gives the top bit and 32 and 255 give zero. J12-03690 copies two sets of three coordinates and zeroes each fourth word. J12-01116 forwards the service result. The probe intercepts the next service and reads the temporary context during the call.

## Independent flags

J12-15825 consults the area bits when owner flag bit zero is clear. Modes one, two, five and six can also set high bits. Only bit two of this result is used for the option above.

J12-15938 chooses four when bit 31 is set, or when bit zero is set and bit 28 is clear. Otherwise choose eight. Outside mode six, a resolved room list can add `0x1800` or `0x0800` respectively. Search until byte 255, returning two on a match and one otherwise. The test places a tempting key after the terminator. The optional `0x8000` requires a nonzero marker and an accepted action.

For the sensing caller, the segment response is an input to a decision. The effect of real terrain requires the map and specific geometry in addition to these flags. See [record filters](callbacks.md) for two separate downstream contracts. The tests do not connect every world query to a single callback.
