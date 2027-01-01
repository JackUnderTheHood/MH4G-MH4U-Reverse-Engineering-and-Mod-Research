# Model and request gates

Reaching an entry does not tell the caller whether substitution is appropriate. The model path has general category rules. A menu or preview action needs the narrower record identity and return-site checks as well. The action request below admits several callers and can end in a tail transfer. A direct-call-only search will miss that transfer.

## HRF018 · Resolve a model halfword after equipment category checks

J12-04211 at 0x002EC1D4. Test record byte zero with 0x002ED36C. Even when the predicate fails, categories 0x0B, 0x0C and 0x10 can reach 0x002EF7A0. A successful path reads its result at offset zero. Other rejected categories return zero.

The model detour has narrower return-address and identity guards than this general native lookup. Do not substitute every record that reaches it.

## HRF019 · Gate an action request and pass it to the global service

J12-19558 at 0x00B1B3B4. A zero option requires 0x00CE7890 to return nonzero. The accepted route loads the manager through 0x01037C1C, moves the original owner and request into r1 and r2 and tail-branches to 0x00BE32E4.

This gate does not decode action identity or guarantee a hit. The final transfer does not set a new link register.
