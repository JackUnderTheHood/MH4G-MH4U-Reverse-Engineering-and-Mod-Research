
// Extension store. The native 0x12600-byte body and the first 40 sets keep their original layout.
extern "C" { unsigned BoxReady120=0; }
namespace Storage {
constexpr Word legacy=0x31584256, magic=0x32584256;
constexpr unsigned rowSize=86, extra=80;
struct Record {
    Header h;
    Word match, nativeCount, linked, sex;
    alignas(4) Byte rows[extra][rowSize];
    Look gear[120];
    Word dyes[120][5];
    Byte items[1800*4];
};
static_assert(sizeof(Record)==18216,"Storage record ABI");
static Record data,probe;
static Byte* session;
static Byte *panel,*receipt;
static unsigned jewelMode;
static Word savedKey, legacyKey, selected, anchor;
static bool initialized,blocked,restored;
static bool pendingCheck,checkExtraOnly,retryIdle;
static unsigned prefix;
alignas(4) static Byte arena[0x160+3000*4];
static Byte* const cells=arena+0x15e;
static Word oldKey(Byte* body) {
    Word a=0x76a6bbad;
    for(unsigned i=0;i<0x12600;i+=4)a=(a^At<Word>(body,i))*16777619u;
    return a?a:1;
}
static unsigned count(Byte* c) {
    unsigned bits=At<Word>(c,base+0xf220);
    return 1200+100*((bits>>6)&1)+100*((bits>>7)&1);
}
// VBX2 binds to character identity and the native storage that the extension
// supplements. Play time, scene state, incidental counters and other unrelated
// bytes in the 0x12600-byte body are intentionally outside this signature.
static Word key(Byte* body) {
    Word x=0x42583231u;
    auto feed=[&](unsigned a){ x=(x^a)*16777619u; };
    for (unsigned i=0;i<24;++i)feed(body[i]);
    feed(body[24]&1);
    const unsigned n=count(body-base);
    feed(n);
    for (unsigned i=0;i<n;++i) {
        auto* p=body+0x15e + i*4;
        unsigned id=At<Half>(p,0);
        feed(id ? id|(unsigned(At<Half>(p,2))<<16) : 0u);
    }
    // The visible equipment slots may change at boot. Box order and the
    // identities of the referenced items matter for the saved set indices.
    for (unsigned j=0;j<1500;++j){
        auto* p=body+0x173e + j*28;
        unsigned kind=p[0];
        feed(kind && kind<=20 ? kind|(unsigned(At<Half>(p,2))<<8) : 0u);
    }
    return x?x:1;
}
// Never import a mismatched stack bank. A VBX1 record that disagrees only
// by identity hash may recover empty overflow with a strong equipped witness.
// Require a complete, exact seven-slot loadout, including decorations, and
// reject stale slot types in every other registered extension row.
static bool witness(Record& v,Byte* c) {
    if(v.h.tag!=legacy || !nameMatches(&v.h,c) ||
       v.sex!=(c[base + 24]&1) || v.nativeCount!=count(c))return false;
    for(auto ch:v.items)if(ch)return false;
    bool seen=false;
    for(unsigned i=0;i<extra;++i){
        const auto* b=v.rows[i];
        auto ref=[&](unsigned p)->unsigned{return b[p*2]|(unsigned(b[p*2+1])<<8);};
        if(ref(0)==0xffff)continue;
        bool same=Wardrobe::Equal(b,c+base + 0x104,14);
        for(unsigned p=0;p<7;++p) {
            unsigned ix=ref(p);
            if(ix==0xffff && p){same=false;continue;}
            if(ix>=1500)return false;
            auto* item=c+inventory+28*ix;
            if(p?item[0]!=p:(item[0]<7 || item[0]>20))return false;
            if(!At<Half>(item,2) || !Wardrobe::Equal(item+6,b+42+6*p,6))same=false;
        }
        seen|=same;
    }
    return seen;
}
static bool valid(Record& v) {
    return (v.h.tag==magic || v.h.tag==legacy) && v.h.slot==selected && v.h.revision &&
        (v.nativeCount==1200 || v.nativeCount==1300 || v.nativeCount==1400) &&
        v.linked<=1 && v.sex<=1 && v.h.hash==hashData(&v.h,sizeof(v));
}
static void clear(unsigned i) {
    auto* b=data.rows[i];
    __builtin_memset(b,0,rowSize);
    __builtin_memset(b,255,14);
    unsigned n=i+41;
    auto* s=reinterpret_cast<Half*>(b+14);
    *s++='#';
    if(n>=100)*s++='1';
    *s++='0'+(n/10)%10;
    *s='0'+n%10;
    data.gear[i+40]={};
    __builtin_memset(data.dyes[i+40],0,20);
}
static bool checkpoint(Byte* c,Word match) {
    data.match=match;
    data.h.slot=selected;
    data.h.tag=magic;
    if(!++data.h.revision)++data.h.revision;
    __builtin_memcpy(data.h.name,c+base,24);
    data.sex=c[base+24]&1;
    data.h.hash=hashData(&data.h,sizeof(data));
    unsigned dst=anchor^1;
    return CabinetFile(selected,6+dst,&data,sizeof(data),true)==1 &&
           CabinetFile(selected,6+dst,&probe,sizeof(data),false)==1 &&
           valid(probe) && Wardrobe::Equal(reinterpret_cast<Byte*>(&probe),reinterpret_cast<Byte*>(&data),sizeof(data));
}
@GEAR@

@TALISMAN@

static void reset(Byte* c) {
    Gear::detach();
    Talismans::owner=Talismans::frame=0;
    session=c;panel=receipt=nullptr;jewelMode=0;initialized=false;blocked=false;restored=false;
    pendingCheck=checkExtraOnly=retryIdle=false;
    selected=~0u;savedKey=0;legacyKey=oldKey(c+base);anchor=1;
    active=false;
}
static bool sync(Byte* c,bool entering=false) {
    if(!BoxReady120 || !c || c!=*reinterpret_cast<Byte**>(characterOwner) || !At<Half>(c,base))return false;
    unsigned id=At<Word>(c,0x50);
    if(id>=3)return false;
    if(c!=session || (selected<3 && id!=selected))reset(c);
    // Reset runs just after the initial character copy. Do not use that
    // provisional inventory for the modern record. A failed read can be
    // retried at a box entry, not on every lookup or during a live edit.
    // A failed write owns unsaved working data and must never re-import.
    if(initialized)return !blocked;
    if(blocked && !entering)return false;
    selected=id;
    savedKey=key(c+base);
    blocked=false;
    bool found=false,present=false,modern=false;
    unsigned priority=0;
    for(unsigned k=0;k<2;++k){
        int s=CabinetFile(id,6+k,&probe,sizeof(probe),false);
        present|=s!=0;
        if(s!=1)continue;
        modern|=probe.h.tag==magic;
        if(!valid(probe))continue;
        unsigned rank=0;
        if(probe.h.tag==magic){
            if(probe.match==savedKey && probe.nativeCount<=count(c) && nameMatches(&probe.h,c) && probe.sex==(c[base+24]&1))rank=3;
        }else if(probe.match==legacyKey && nameMatches(&probe.h,c))rank=2;
        else if(witness(probe,c))rank=1;
        if(rank && (rank>priority || (rank==priority && int(probe.h.revision-data.h.revision)>0))){
            data=probe;anchor=k;found=true;priority=rank;
        }
    }
    // Never undo an upgrade by selecting a heuristic fallback over VBX2.
    if(modern && priority==1)found=false;
    if(!found) {
        if(present){blocked=true;return false;}
        __builtin_memset(&data,0,sizeof(data));
        data.nativeCount=count(c);
        for(unsigned i=0;i<extra;++i)clear(i);
        if(!checkpoint(c,savedKey)){blocked=true;return false;}
        anchor^=1;
    }
    initialized=true;
    Gear::load(c);
    if(pendingCheck) {
        // The game already finished the original 40 before this retry.
        // Reuse its own restrictions without touching those 40 again.
        pendingCheck=false;
        checkExtraOnly=true;
        reinterpret_cast<void(*)(Byte*,Byte*)>(REGIONAL_SET_VALIDATOR)(c,c+base);
        checkExtraOnly=false;
    }
    return true;
}
static bool linked(Byte* c) {
    return initialized && c && c==session && At<Word>(c,0x50)==selected;
}
@styles@static void flush(Byte* c) {
    if((!panel && jewelMode<2) || !linked(c))return;
    __builtin_memcpy(c+base+0x15e,cells,prefix*4);
    __builtin_memcpy(data.items,cells+prefix*4,(3000-prefix)*4);
}
static void save(Byte* c) {
    if(!linked(c) && !sync(c))return;
    flush(c);
    if(data.sex!=(c[base+24]&1)) { unsigned n=0;prepare(c,n); }
    if(active && nameMatches(&cache.h,c)){
        styles(c);
        __builtin_memcpy(data.gear,cache.equipment,sizeof(cache.equipment));
        __builtin_memcpy(data.dyes,cache.presetTone,sizeof(cache.presetTone));
        data.linked=1;
    }
    const Word proof=key(c+base);
    const Word oldRevision=data.h.revision;
    if(!Gear::commit(c,proof) || !checkpoint(c,proof)){
        data.h.revision=oldRevision;
        blocked=true;
    }else { anchor^=1;blocked=false;if(Gear::matched)Gear::bankIndex^=1; }
}
static bool snapshot(Byte* c,bool entering=false) {
    if(!sync(c,entering))return false;
    prefix=count(c);
    // Unlocked native pages are empty on first unlock. Keep overflow stacks intact.
    if(prefix!=data.nativeCount){
        unsigned from=data.nativeCount;
        if(prefix<from)return false;
        __builtin_memcpy(cells,c+base+0x15e,from*4);
        __builtin_memcpy(cells+from*4,data.items,(3000-from)*4);
        unsigned dst=0;
        for(unsigned i=from;i<prefix;++i){
            Byte* incoming=c+base+0x15e + i*4;
            if(!At<Half>(incoming,0))continue;
            while(dst<3000 && At<Half>(cells,dst*4))++dst;
            if(dst==3000)return false;
            __builtin_memcpy(cells+dst*4,incoming,4);
        }
        __builtin_memcpy(c+base+0x15e,cells,prefix*4);
        __builtin_memcpy(data.items,cells+prefix*4,(3000-prefix)*4);
        __builtin_memset(data.items+(3000-prefix)*4,0,(prefix-from)*4);
        data.nativeCount=prefix;
    }
    __builtin_memcpy(cells,c+base+0x15e,prefix*4);
    __builtin_memcpy(cells+prefix*4,data.items,(3000-prefix)*4);
    return true;
}
// Only the active character's exact native item span may be extended.
// Never widen scratch buffers, equipment storage or trial inventories.
// The outside read path assembles a temporary view. Only the native insert
// operation commits it, with the same save boundary as the normal box.
static bool outside(Byte* c) {
    if(panel || jewelMode || (blocked && initialized))return false;
    if(!linked(c)){
        if(!pendingCheck || session!=c || retryIdle)return false;
        retryIdle=true;
        if(!sync(c,true))return false;
    }
    if(count(c)!=data.nativeCount)return false;
    return snapshot(c);
}
static bool itemSpan(Byte* c,Word owner,Word ptr,Word len,bool live) {
    if(owner!=Word(c) || ptr!=Word(c+base+0x15e))return false;
    if(live)return len==prefix;
    return len==count(c) && outside(c);
}

static bool open(Byte* c,Byte* m) {
    unsigned mode=m[0x41];
    if(mode<2 || mode>7 || jewelMode || !snapshot(c,true))return false;
    panel=m;
    return true;
}
static bool includes(Byte* row,unsigned id) {
    for(unsigned p=0;p<14;p+=2)if(At<Half>(row,p)==id)return true;
    return false;
}
}
@slot access@

// Use one snapshot for the whole existing Send All transaction, including its native capacity checks.
extern "C" bool BoxRewardBegin(Byte* c) {
    using namespace Storage;
    if(!BoxReady120 || panel || jewelMode || !snapshot(c))return false;
    jewelMode=3;
    return true;
}
extern "C" void BoxRewardEnd(Byte* c) {
    if(Storage::jewelMode==3){Storage::flush(c);Storage::jewelMode=0;}
}
extern "C" __attribute__((noinline)) unsigned BoxPolicy(Word* r,unsigned site) {
    using namespace Storage;
    if(!BoxReady120)return 0;
    auto* c=*reinterpret_cast<Byte**>(characterOwner);
    if(!c)return 0;
    Word body=Word(c+base);
    unsigned id=r[2];
    bool live=(panel || jewelMode) && linked(c);
    // In the send-to-box popup the owner is still in state 0 when the grid
    // is constructed. State 0x1a is installed only after the first draw.
    // This is a read-only receipt. It never owns a mutable item transaction.
    if(!live && receipt && linked(c)){
        Word candidate=0;
        switch(site){
            case 0x5718e8:case 0x571900:case 0x5719f4:candidate=r[14+0xfc/4];break;
            case 0xa701e0:candidate=r[4];break;
            case 0xa492e0:candidate=r[4]-0x1148;break;
            case 0x5758a0:candidate=r[5]-0x1148;break;
        }
        if(candidate==Word(receipt) && (receipt[0x41]==0 || receipt[0x41]==0x1a) &&
           receipt[0x1148+3]==30 && !receipt[0x1148+0x1a]){
            switch(site){
                case 0x5718e8:r[1]=3000;break;
                case 0x571900:case 0x5719f4:case 0xa492e0:
                    if(r[0]==body)r[0]=Word(arena);
                    break;
                case 0xa701e0:if(r[6]==body)r[6]=Word(arena);break;
                case 0x5758a0:if(r[6]==body && r[0]<3000){r[6]=Word(arena);r[1]=3000;}break;
            }
            return 0;
        }
    }
    switch(site){
    @SMITH@
    case 0xa5d7c0: {
        auto* g=reinterpret_cast<Byte*>(r[4]);
        Gear::mirror=nullptr;
        if(r[6]==6 && r[7] && Word(g)==r[7]+0xfa1c && r[14+11]==FROM_a7d2c4){
            if(Word(Gear::cursor)!=r[7]+0xbc5c)Gear::cursor=nullptr;
            if(r[0]*100==Gear::countOf(c) && sync(c,true) && Gear::enable(c,true) &&
               Gear::protect(c,nullptr)>=16){
                Gear::mirror=g;
                r[0]=30;
            }
            break;
        }
        if(r[6]!=6 || Gear::cursor==g)Gear::cursor=nullptr;
        if((r[6]==0 || r[6]==4 || r[6]==5 || r[6]==12) &&
           r[0]*100==Gear::countOf(c) && sync(c,true) && Gear::enable(c,true) &&
           Gear::protect(c,nullptr)>=16){
            Gear::cursor=g;
            r[0]=30;
        }
        break;
    }
    case 0xa3eb98:case 0xa44af4:
        if(Gear::activeGrid(c,r[1])){
            auto* g=reinterpret_cast<Byte*>(r[1]);
            r[0]=Gear::projectIndex(c,100*g[2]+10*At<Half>(g,0x12)+At<Half>(g,0x10));
            return 1;
        }
        break;
    case 0x572864:
        if(Gear::activeGrid(c,r[14+0x1cc/4]) && r[1]==body && r[7]<3000){
            unsigned phys=Gear::bank.map[r[7]];
            r[7]=phys;
            r[0]=Word(Gear::at(c,phys)) - 0x173e;
        }
        break;
    case 0xa08ad4:case 0xa08e8c:
        if(Gear::activeGrid(c,r[4]))r[7]=Gear::projectIndex(c,r[7]);
        break;
    case 0xa2e554:
        if(Gear::activeGrid(c,r[6]))r[8]=Gear::projectIndex(c,r[8]);
        break;
    case 0xa4749c:
        if(Gear::activeGrid(c,r[5]))r[6]=Gear::projectIndex(c,r[6]);
        break;
    case 0xa533e0:case 0xa677d8:case 0xa67984:case 0xa758f8:
        if(Gear::activeGrid(c,r[4]))r[0]=Gear::projectIndex(c,r[0]);
        break;
    case 0xa5c790:case 0xa5c84c:
        if(Gear::activeGrid(c,r[11]))r[0]=Gear::projectIndex(c,r[0]);
        break;
    case 0xa6e670:
        if(Gear::activeGrid(c,r[5]))r[7]=Gear::projectIndex(c,r[7]);
        break;
    case 0xa79348:
        if(Gear::activeGrid(c,r[4]))r[5]=Gear::projectIndex(c,r[5]);
        break;
    case 0xa794b8:case 0xa7d1b4:
        if(Gear::activeGrid(c,r[4]))r[1]=Gear::projectIndex(c,r[1]);
        break;
    case 0xa79748:
        if(Gear::activeGrid(c,r[4]))r[10]=Gear::projectIndex(c,r[10]);
        break;
    case 0xa5a254:
        if(!r[4] && Word(Gear::cursor)==r[6] && Gear::activeGrid(c,r[6])){
            r[0]=Gear::preview(c,r[14+0x18/4]);
            r[4]=99;
        }
        break;
    case 0xa4fca4:
        if(r[4]==body && Gear::activeGrid(c,r[14+0x68/4])){
            auto* sorted=Gear::order(c,r[14+0x64/4]);
            __builtin_memcpy(Gear::bank.map,sorted,sizeof(Gear::bank.map));
            Gear::inverse();
            r[0]=0;
        }
        break;
    case 0xc07a54:
        if(r[0]==Word(c) && Gear::acquire(c,true)){
            r[0]=Gear::freeCount(c);
            if(r[13]==GEAR_COUNT_RETURN)r[5]=3000;
            return 1;
        }
        break;
    case 0xc0a820:
        if(r[0]==Word(c) && Gear::acquire(c)){
            r[0]=Gear::empty(c);return 1;
        }
        break;
    case 0xc092bc:
        if(r[9]==Word(c) && r[6]==body && Gear::acquire(c)){
            unsigned p=Gear::empty(c);
            if(p<r[0])r[4]=p;
        }
        break;
    case 0xc0c748: if(r[5]==Word(c) && r[14+3]==LOAD_RETURN)reset(c);break;
    case 0xc0c800: if(r[1]==body && id==0x12600 && r[13]==SAVE_RETURN)save(c);break;
@sets@    case 0xa599e0:case 0xa454e8:
        if(!panel && !jewelMode && snapshot(c))
            jewelMode=(site==0xa454e8 && r[1]==0)?2:1;
        break;
    case 0xa59ba8:case 0xa45b84:
        if(jewelMode==2)flush(c);
        jewelMode=0;
        break;
    case 0xa1ce74:{
        Byte* m=reinterpret_cast<Byte*>(r[4]-0x1148);
        receipt=nullptr;
        if(r[14+3]==FROM_a5d918 && r[5] && Word(m)==r[5]+0xe8b8 && m[0x41]==0){
            if(!panel && !jewelMode && r[0]*100==count(c) && snapshot(c,true)){
                receipt=m;
                r[0]=30;
            }
            break;
        }
        // Previous menus already committed at their update boundary.
        panel=nullptr;
        if(open(c,m))r[0]=30;
        break;
    }
    case 0x9b3a20:
        // The direct box exit bypasses the normal submenu result handler.
        if(Word(panel)==r[4])panel=nullptr;
        if(Word(Gear::cursor)==r[4]+0x1164)Gear::cursor=nullptr;
        break;
    case 0x9b3bd0:
        if(Word(Gear::cursor)==r[4]+0x1164 && r[0]==2)Gear::cursor=nullptr;
        if(live && panel && Word(panel)==r[4]){
            flush(c);
            if(r[0]==2 || !panel[0x41])panel=nullptr;
        }
        break;
    // Selection detail is a different routine from the 100 icons.
    // Redirect the two together only for this panel's native grid.
    case 0x5758a0: {
        if(!panel || !live || r[5]!=Word(panel+0x1148) || r[6]!=body)break;
        auto* cursor=panel+0x1148;
        const bool summary=cursor[0x1a]!=0;
        Word index=r[0];
        Word extent=summary?100u:3000u;
        if(index>=extent) {
            // The stock blank branch still checks the item field via r5.
            // Point it at an empty cell instead of a null or negative offset.
            static const Word empty=0;
            r[6]=Word(&empty)-0x15e;r[0]=0;
        } else r[6]=summary?Word(panel+0x1450)-0x15e:Word(arena);
        r[1]=extent;
        break;
    }
    case 0x5d98f4:
        if(panel && live && r[4]==body){r[4]=Word(arena);r[3]=r[12]=3000;}
        break;
    case 0x5ddac0:
        if(panel && live && r[4]==body){r[4]=Word(arena);r[1]=r[3]=3000;}
        break;
    case 0xc05718:
        if(itemSpan(c,r[0],r[2],r[3],live)){r[2]=Word(cells);r[3]=3000;}
        break;
    case 0xc08a20:
        if(itemSpan(c,r[0],r[1],r[2],live)){r[1]=Word(cells);r[2]=3000;}
        break;
    case 0xc03148: {
        if(!itemSpan(c,r[0],r[1],r[2],live))break;
        r[1]=Word(cells);r[2]=3000;
        if(live)break;
        // Keep the game's stack limits, acquisition event, destination index
        // and unaccepted remainder. The nested entry has a different pointer
        // and extent and therefore cannot take this branch a second time.
        using Insert=Word (*)(Byte*,Byte*,Word,Word,Word,Half*);
        jewelMode=3;
        r[0]=reinterpret_cast<Insert>(REGIONAL_BOX_INSERT)(
            c,cells,3000,r[3],r[14],reinterpret_cast<Half*>(r[15]));
        flush(c);
        jewelMode=0;
        return 1;
    }
    case 0xc009dc:if(r[1]==Word(cells))r[0]=3000;break;
    default:
        if(!live)return 0;
        switch(site){
        case 0xa1d37c:r[11]=Word(arena);break;
        case 0x62af5c:if(r[6]==body)r[6]=Word(arena);break;
        case 0xc04e18:if(r[5]==body){r[5]=Word(arena);r[0]=3000;}break;
        case 0xa2fe24:if(r[4]-body-0x15e<12000)r[4]+=Word(arena)-body;break;
        case 0xa49bac:case 0xa701e0:r[6]=Word(arena);break;
        case 0xa2ffa8:r[7]=Word(arena);break;
        case 0xa492e0:case 0x571900:case 0x5719f4:r[0]=Word(arena);break;
        case 0xa1dc80:r[8]=Word(arena);break;
        case 0xa70384:case 0xa1dd14:
            if(r[7]-body-0x15e<12000)r[7]+=Word(arena)-body;
            break;
        case 0x5d74e4:case 0xa495ec:case 0xa1e060:case 0xa704c8:r[2]=3000; r[1]=Word(cells);break;
        case 0xa30394:case 0xa1e52c:case 0xa1e5a4:r[1]=Word(cells);break;
        case 0x5718e8:r[1]=3000;break;
        case 0xa5a2d0:r[4]=Word(cells);break;
        case 0xa5a330:r[7]=3000;break;
        case 0xa4ff28:r[8]=r[0]=3000;r[1]=Word(arena)+0x100;break;

        case 0xc04ef8:if(jewelMode && r[4]==body){r[3]=3000;r[4]=Word(arena);}break;
        case 0xa59b64:if(jewelMode==1)r[1]=Word(cells);break;
        case 0xc03d64:if(r[5]==Word(c)){r[1]=Word(cells);r[2]=3000;}break;
        }
    }
    return 0;
}
