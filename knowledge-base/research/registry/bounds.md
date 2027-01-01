# Test the complete interval before translating

`J12-06851` receives an address in R0 and a byte count in R1. Read the two global values separately. `J12-06842` supplies the start and `J12-06836` the length. Compute the registration end from that pair.

For a nonwrapping registration the input must begin inside it, have a positive length and end no later than the registration end. The native end calculation wraps at 32 bits. The additional ordering check rejects an end below or equal to the starting address.

A valid interval ending exactly on the upper boundary is a useful control. Test the same start with one more byte, the empty interval at the boundary and an input starting one byte before the lower boundary. The probe varies the independent translation word too. The routine adds it to the original input only after admission. That addition can itself wrap, including to zero.

The [earlier renderer study](../renderer/README.md) recorded a successful registered call. This sweep provides 810 combinations per image, including repeated boundaries for short and empty registrations. These are synthetic memory tests. They cannot prove that the resulting value can be submitted to a live device.
