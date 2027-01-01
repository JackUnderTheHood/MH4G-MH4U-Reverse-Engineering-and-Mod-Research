"""Reproduce the contact decision table for the documented synthetic controls only."""
from __future__ import annotations

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parents[1]
TABLE = HERE/"formats/contact-routing.tsv"
SPECIAL = (46,77,78,79,82,89)


def routes(code, species=0, flags=0):
    """Mixed roster with ready actors. Both special admission masks are clear."""
    if any(not isinstance(k,int) or not 0<=k<=255 for k in (code,species,flags)):
        raise ValueError("Expected byte selectors")
    hunter = code not in (8,9,12,13,30,52,62)
    monster = code not in (8,9)
    if code==53:
        monster = species==46
    elif code in (14,64,66):
        monster = species in SPECIAL
    if flags&8 and species in (24,83,110,111):
        monster = False
    companion = code not in (8,9,12,13,14,16,17,20,22,23,30,32,33,50,51,52,53,54,55,59,62,64,66)
    return hunter,monster,companion


def body_masks(code):
    """Required overlap, forbidden overlap on the body flags. Apply after the owner check."""
    if not isinstance(code,int) or not 0<=code<=255:
        raise ValueError("Expected byte category")
    if code==8:
        return 3,0
    if code==9:
        return 24,0
    if 37<=code<=47:
        return 4,0
    return 0,0x0152


def body_gate(code,mask,counter=0,control=0):
    """This covers one row with the actor-side exclusion clear and two valid shapes."""
    if not isinstance(mask,int) or not 0<=mask<=65535:
        raise ValueError("Expected halfword body flags")
    need,deny = body_masks(code)
    if need:
        return bool(need&mask)
    return not (mask&deny) and (not mask&0x8000 or (counter>0 and bool(control&4)))


def render():
    lines = ["code\thunter\tmonster\tcompanion\tmonster_body_any\tmonster_body_deny\tcheck_high_bit\tstudy"]
    for code in range(256):
        need,deny = body_masks(code)
        lines.append("\t".join([str(code),*(str(int(b)) for b in routes(code)),
                     f"0x{need:04X}",f"0x{deny:04X}",str(int(not need)),"CTF071"]))
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    if sys.argv[1:]==["--print"]:
        sys.stdout.write(render())
    elif len(sys.argv)>1:
        raise SystemExit("Specify --print or no arguments to check the committed TSV")
    elif TABLE.read_bytes()!=render().encode("utf8"):
        raise SystemExit("Contact table mismatch")
    else:
        print("256 synthetic event categories agree")
