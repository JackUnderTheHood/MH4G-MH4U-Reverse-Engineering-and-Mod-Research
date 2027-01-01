"""Generate a guarded R2 visual projection using stock regional tables."""
from pathlib import Path
import hashlib,struct,json
HERE=Path(__file__).resolve().parent
# Classifier, boolean test, weapon queries, armor queries and inventory-only consumers.
SITES={
'jpn':(0x2ef088,0x2f3bac,[0x2d29e8,0x348aac,0x348b08,0xaf12ac],
       [0x649384,0x6493f0,0x64947c,0xaf1790,0xb2c698,0xb2c6c0,0xb2c6f4,0xb2c724,0xb2c758],
       [0x9eafc8,0x9eb030,0x9eb074]),
'usa':(0x2f3e64,0x2f8960,[0x2d7788,0x351744,0x3517a0,0xb08490],
       [0x65ff3c,0x65ffa8,0x660034,0xb0898c,0xb438c4,0xb438ec,0xb43920,0xb43950,0xb43984],
       [0xa01d14,0xa01d7c,0xa01dc0]),
'eur':(0x2f3e84,0x2f8980,[0x2d77a8,0x351768,0x3517c4,0xb084e0],
       [0x65ff64,0x65ffd0,0x66005c,0xb089dc,0xb43914,0xb4393c,0xb43970,0xb439a0,0xb439d4],
       [0xa01d4c,0xa01db4,0xa01df8])}

def word(raw,p):return struct.unpack_from('<I',raw,p-0x100000)[0]
def dest(raw,p):
    w=word(raw,p)
    assert w>>24==0xeb,(hex(p),hex(w))
    return p+8+4*(((w&0xffffff)^0x800000)-0x800000)
def tables(r,raw):
    cl,gate,weap,armor,other=SITES[r]
    assert dest(raw,gate+8)==cl and word(raw,gate)==0xe92d4010
    assert word(raw,gate+20)==0xe1d401b0 and word(raw,gate+24)==0xe3100002
    for a in weap+armor+other:assert dest(raw,a)==gate
    for i,site in enumerate(weap[:3]):
        assert dest(raw,site-28)==cl and word(raw,site-24)==0xe3500000
        assert word(raw,site-40)==(0xe5950e30 if not i else 0xe5970e30)
        assert word(raw,site-36)==0xe2801d07 and word(raw,site-16)>>24==10
    counts=word(raw,cl+(0x714 if r=='jpn' else 0x718))
    melee,ranged,gear=word(raw,cl+0x124),word(raw,cl+0x128),word(raw,dest(raw,cl+0xf0)+64)
    rows={}
    for k in [1,2,3,4,5,*range(7,21)]:
        p,stride,off,mask=(gear+k*4,40,6,0xc0) if k<=5 else (
          (ranged+4*(k-7),40,28,128) if k in (11,12,16) else (melee+4*(k-7),24,22,128))
        addr=word(raw,p)
        count=word(raw,counts+4*k)
        assert 50<count<1024 and 0x100000<addr<0x100000+len(raw)-count*stride
        # Exclude the two model-less trailing records per armor slot.
        def match(i):
            o=addr-0x100000+i*stride
            return int(i>0 and any(raw[o:o+(4 if k<6 else 2)]) and raw[o+off]&mask!=0)
        rows[k]=[match(i) for i in range(count)]
    assert sum(sum(row) for k,row in rows.items() if k<=5)==1660
    assert sum(sum(row) for k,row in rows.items() if k>=7)==435
    return rows

def lookup(rows):
    bits=bytearray()
    group=[]
    for k in range(21):
        row=rows.get(k,[])
        group.append('{%d,%d}'%(len(bits),len(row)))
        for first in range(0,len(row),8):
            bits.append(sum(v<<i for i,v in enumerate(row[first:first+8])))
    return '''extern "C" volatile unsigned LayerGlowReady;
// A render-only bit map from this title's armor, melee and ranged definitions.
// It includes G-rank, Charge Blade and Insect Glaive. Upgrade ranges do not
// classify appearances.
static __attribute__((noinline)) bool LuminousDefinition(unsigned k,unsigned id) {
    struct Span { unsigned short start,count; };
    static constexpr Span rows[]={%s};
    static constexpr Byte flags[]={%s};
    return k<=20 && id<rows[k].count && (flags[rows[k].start+(id>>3)]&(1u<<(id&7)));
}
'''%(','.join(group),','.join(map(str,bits)))
def once(s,old,new):
    assert s.count(old)==1,(old,s.count(old))
    return s.replace(old,new)
def apply(src,r,raw,inv):
    cl,gate,weap,armor,other=SITES[r]
    rows=tables(r,raw)
    def patch(name,fn):
        p=src/name
        p.write_text(fn(p.read_text(encoding='utf8')),encoding='utf8')
    # Only the disposable mannequin, never the true equipment or sound records.
    patch('wardrobe.hpp',lambda s:once(s,'namespace Wardrobe {','namespace Wardrobe {\n'+lookup(rows)))
    def mannequin(s):
        anchor='Wardrobe::VisualRecord(copy, original, donor, i != 0);'
        return once(s,anchor,anchor+'''
            if(Wardrobe::LayerGlowReady && Wardrobe::LuminousDefinition(copy[0],donor))copy[16]|=2;''')
    patch('menu.cpp' if r=='jpn' else 'visual.inc',mannequin)
    def cases(lst):return ' '.join(f'case 0x{x+4:x}:' for x in lst)
    cpp=(HERE/'projection.inc').read_text(encoding='utf8')
    cpp=cpp.replace('@WEAPON@',cases(weap)).replace('@ARMOR@',cases(armor)).replace('@OLD@',hex(armor[0]+4))
    cpp=cpp.replace('!LayerGlowReady','!Wardrobe::LayerGlowReady')
    patch('menu.cpp' if r=='jpn' else 'box.hpp',lambda s:s+'\n'+cpp)
    hooks={gate:'LayerGlowGate',**{addr-24:'LayerGlowPre'+str(i) for i,addr in enumerate(weap[:3])}}
    for a in hooks:
        assert all(abs(a-x)>=8 for x in inv)
        inv[a]=hooks[a]
    # The original push is replayed on fallback. Return 0 and 1 are both
    # definitive, so a crafted appearance can suppress an underlying relic.
    asm=f'''
.text
.arm
.align 2
entry LayerGlowGate
    save_frame
    mov r0, r1
    mov r1, lr
    mov r4, sp
    bic sp, sp, #7
    bl LayerGlowCheck
    mov sp, r4
    cmp r0, #2
    bhs 1f
    str r0, [sp,#72]
    restore_frame
    bx lr
1:  restore_frame
    push {{r4,lr}}
    ldr pc, =0x{gate+4:x}
.ltorg
'''
    for i,call in enumerate(weap[:3]):
        asm+=f'''
entry LayerGlowPre{i}
    cmp r0, #0
    bne 1f
    save_frame
    mov r0, r{5 if i==0 else 7}
    mov r4, sp
    bic sp, sp, #7
    bl LayerGlowWeapon
    mov sp, r4
    str r0, [sp,#72]
    restore_frame
1:  cmp r0, #0
    ldr pc, =0x{call-20:x}
.ltorg
'''
    patch('hooks.S',lambda s:s+asm)
    decl='extern "C" {\nvolatile unsigned LayerGlowReady=0;\n'+''.join('void '+name+'();\n' for name in hooks.values())+'}\n'
    guards=''.join('    if(!SharedAdapter::NativeWord(%s,%s))return;\n'%(hex(p),hex(word(raw,p))) for p in [*weap,*armor,*[x-28 for x in weap[:3]],gate+8,gate+20,gate+24])
    table=''.join('        {%s,%s,%s},\n'%(hex(p),hex(word(raw,p)),name) for p,name in hooks.items())
    decl+='''static void InstallLayerGlow(){
    if(LayerGlowReady)return;
    static CTRPluginFramework::Hook parts[4];
    struct Entry {unsigned pc,word;void (*callback)();};
    static const Entry table[]={
%s    };
%s    for(auto g:table)if(!SharedAdapter::NativeWord(g.pc,g.word))return;
    unsigned used=0;
    for(auto g:table){
        if(!SharedAdapter::AttachReplay(parts[used],g.pc,g.word,reinterpret_cast<unsigned>(g.callback))){
            while(used)parts[--used].Disable();
            return;
        }
        ++used;
    }
    LayerGlowReady=1;
}
'''%(table,guards)
    hook='static void InstallCabinet() {'
    patch('transmog_file.hpp',lambda s:once(s,hook,decl+hook+'\n    InstallLayerGlow();'))
