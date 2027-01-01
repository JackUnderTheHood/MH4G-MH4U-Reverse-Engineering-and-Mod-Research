"""Numerical controls for the ordinary contact branch, with explicit float rounding."""
from __future__ import annotations

import math
import struct


def f(value):
    if not math.isfinite(value):
        raise ValueError("Expected a finite input")
    return struct.unpack("<f",struct.pack("<f",value))[0]


def signed(n):
    return (n+32768)%65536-32768


def fold(a,b):
    return f(f(a)*f(b))


def ordinary_critical(affinity,seed):
    """The ordinary roll only. A nonzero hunter adjustment can select another branch."""
    if not (-32768<=affinity<=32767 and 0<=seed<=65535):
        raise ValueError("Require signed affinity and an unsigned seed in their halfword ranges")
    if seed%100>=abs(affinity):
        return 0,1.0
    return (2,1.25) if affinity>0 else (1,0.75)


def merge(power,source,zone,subtype,critical,condition,element):
    """Inputs in S17, S26, S16, S20, S19, S25 and S18 at J12-21199 +0x1A44."""
    physical = f(power)
    for multiplier in (source,zone,subtype,critical,condition):
        physical = fold(physical,multiplier)
    combined = f(physical+f(element))
    if not -2147483648<=combined<2147483648:
        raise ValueError("Outside the tested integer conversion")
    return physical,combined,signed(1 if 0<combined<1 else int(combined))


def contribution(amount,received,mode=0):
    """Supply the final effective factor. No status or first-use tests are inferred."""
    if not -32768<=amount<=32767 or mode not in (0,1,2):
        raise ValueError("Outside the covered amount or mode")
    if amount<=0:
        return amount
    value = fold(amount,received)
    if not -2147483648<=value<2147483648:
        raise ValueError("Outside the tested integer conversion")
    return 10000 if mode==2 else max(1,signed(int(value)))


def total(entries):
    entries = tuple(entries)
    if len(entries)!=8 or not all(-32768<=x<=32767 for x in entries):
        raise ValueError("Supply eight signed ledger entries")
    return sum(entries)


def hp_writes(before,delta,limit,maximum,floor):
    """Three stores inside J12-16251. A later setter may still change HP."""
    raw = before+delta
    if not -2147483648<=raw<2147483648 or min(before,limit,maximum)<0 or not 0<=floor<=1:
        raise ValueError("Outside the helper control")
    bounded = max(0,min(raw,max(before,limit)))
    return raw,bounded,max(bounded,int(fold(maximum,floor)))
