# Shared record headers and different service gates

`J12-13450` and `J12-13470` write identical prefixes. At their respective tail branches they reach different gates. Follow the target of the branch before assigning a role to the writer. This distinction survives in all three programs.

The first stack word supplies the start of the outer header. The next supplies the body length. The wrapper writes zero, then the low bytes of R1, R2 and R3. Add four to the length passed to the gate. A 148-byte body occupies 152 bytes at the intercepted service. The compact form occupies 112. The local writes happen even if the subsequent check refuses the call.

Both gates require an active global and a non-null service at the provider's offset `+0x64`. With both present, session mode two sets bit seven of header byte one. Modes one, three and five check bit 30 of the regional quest word. When set, that bit prevents forwarding. Japan reads `+0xAD60`. The overseas programs use `+0xAD64`. The remaining tested modes are rejected.

The position route supplies option four. The other route selects 272 for header categories 5 through 10, 15 and 17, and 16 for the other tested categories. This category is header byte two. The event selector is byte three. Confusing them changes the expected result.

Each gate and each writer has 504 fixture combinations per region. These include absent prerequisites and rejection routes. The final service is intercepted. Nothing leaves the offline CPU harness.
