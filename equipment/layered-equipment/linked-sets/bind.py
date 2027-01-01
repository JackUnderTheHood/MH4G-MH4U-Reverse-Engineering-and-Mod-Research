def apply(t,ext,replace,re):
    begin=t.index('extern "C" __attribute__((noinline)) void OutfitEvent(')
    stop=t.index('static bool apply(',begin)
    ev=t[begin:stop].replace('i>=40','i>=120').replace('other>=40','other>=120')
    ev=ev.replace('if (!p) return;', 'if (!p || ((i>=40 || (action==2 && other>=40)) && !Storage::linked(c))) return;\n    Storage::styles(c);')
    ev=ev.replace('preset(c,i)','gearRow(c,i)')
    rec=t.index('extern "C" __attribute__((noinline)) bool OutfitRecall(')
    en=t.index('extern "C" __attribute__((noinline)) bool OutfitAction(',rec)
    rc=t[rec:en].replace('if(off>=40*0x56 || off%0x56)return false;', '''if(off>=40*0x56) {
        unsigned more=Word(slots)-Word(Storage::data.rows);
        if(more>=80*0x56 || !Storage::linked(c))return false;
        off=more+40*0x56;
    }
    if(off%0x56)return false;''').replace('return p && apply','Storage::styles(c);\n    return p && apply')
    def fix(s):
        return re.sub(r'cache\.presetTone\[(.*?)\]',r'gearTone(\1)',re.sub(r'cache\.equipment\[(.*?)\]',r'gearLook(\1)',s))
    t=t[:begin]+ext+fix(ev)+t[stop:rec]+fix(rc)+t[en:]
    t=replace(t,'view[4] >= 5','view[4] >= 15')
    t=replace(t,'preset != block + 0x12602 + index * 0x56','preset != Cabinet::gearRow(character,index)')
    assert 'gearLook(off/0x56)' in t and 'gearTone(other)' in t
    return t
