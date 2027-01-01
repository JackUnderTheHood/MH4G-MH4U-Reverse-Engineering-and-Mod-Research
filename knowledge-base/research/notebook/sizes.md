# Separate stored size, threshold class and display value

`J12-12101` reads two halfwords per selector. Zero selects the smaller lane. One selects the larger lane. The four combined selectors 54, 68, 73 and 77 take extrema over their own groups. Other tested selectors use their own value. A stored zero can win a minimum.

For `J12-13479`, keep three quantities separate.

1. Multiply the stored integer by 0.01 in single precision. This ratio drives the comparisons.
2. Multiply the base by the ratio for the display size. Negative base or an out-of-range selector leaves that output word untouched and writes tag 255.
3. For a nonnegative base, a negative lower threshold leaves tag zero. Otherwise test the low boundary first, the upper boundary second and the middle boundary last. Inclusive matches select tags three, one and two respectively. Other ratios yield zero.

The larger-size marker helper handles tags one and two. The smaller-size comparison with tag three is in the calling page. `J12-12103` adds 0.005 before extracting the integer and fractional values for a positive input. The empty path uses a different label.

## A control for reused scratch memory

The [test](../../tools/notebook_probes.py) forces size 75 into both lanes for a row with a negative base. The two size calls receive the preceding conversion result as raw float bits. Varying the earlier synthetic length between one, two and five changes those bits exactly. This is an intentionally inconsistent profile. The result demonstrates why a caller must check validity before interpreting a size. Whether a normal profile can reach the combination remains unknown.
