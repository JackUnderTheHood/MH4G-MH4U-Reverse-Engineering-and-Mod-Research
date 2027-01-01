// Equipment paging. Only the grid uses logical indices. Game-facing references,
// existing bindings, set rows, forge results and equipped slots stay physical.
namespace Gear {
constexpr unsigned size=3000, fixed=1100, invalid=0xffff;
constexpr Word signature=0x31514556;
struct Cell { Byte bytes[28]; };
struct Bank {
    Header h;
    Word match, limit;
    Half map[size];
    Cell extra[size-fixed];
};
static_assert(sizeof(Bank)==59248,"Gear projection ABI");
static Bank bank,check;
static bool live,matched,bad;
static Byte *cursor,*mirror;
static unsigned bankIndex, nextEviction;
static Half recent[10];
static Half reverse[size];
static Byte locked[1500];
static unsigned countOf(Byte* c) {
    unsigned flags=At<Word>(c,base+0xf220);
    return fixed+200*((flags>>6)&1)+200*((flags>>7)&1);
}
static Cell* at(Byte* c,unsigned p) {
    return p<bank.limit ? reinterpret_cast<Cell*>(c+inventory+28*p):&bank.extra[p-fixed];
}
static bool valid(const Bank& b) {
    if(b.h.tag!=signature || b.h.slot!=selected || !b.h.revision ||
       (b.limit!=fixed && b.limit!=1300 && b.limit!=1500) ||
       b.h.hash!=hashData(&b.h,sizeof(b)))return false;
    Byte seen[375]={};
    for(unsigned p:b.map) {
        if(p>=size || (seen[p/8]&(1u<<(p&7))))return false;
        seen[p/8]|=1u<<(p&7);
    }
    for(unsigned i=fixed;i<size;++i){
        unsigned kind=b.extra[i-fixed].bytes[0];
        if(kind>20 || (kind && i<b.limit))return false;
    }
    return true;
}
static void inverse(){
    for(unsigned j=0;j<size;++j)reverse[bank.map[j]]=j;
}
static void detach(){
    cursor=mirror=nullptr;live=matched=bad=false;bankIndex=1;
    nextEviction=0;for(auto& p:recent)p=invalid;
}
static bool record(Byte* c,Word keyValue,Word revision,unsigned dest) {
    bank.match=keyValue;
    bank.h.tag=signature;
    bank.h.slot=selected;
    bank.h.revision=revision;
    __builtin_memcpy(bank.h.name,c+base,24);
    bank.h.hash=hashData(&bank.h,sizeof(bank));
    return CabinetFile(selected,8+dest,&bank,sizeof(bank),true)==1 &&
        CabinetFile(selected,8+dest,&check,sizeof(check),false)==1 &&
        valid(check) && Wardrobe::Equal(reinterpret_cast<Byte*>(&check),
                         reinterpret_cast<Byte*>(&bank),sizeof(bank));
}
static void load(Byte* c) {
    detach();
    bool present=false;
    for(unsigned k=0;k<2;++k){
        int res=CabinetFile(selected,8+k,&check,sizeof(check),false);
        present|=res!=0;
        if(res!=1 || !valid(check) || check.match!=data.match ||
           check.h.revision!=data.h.revision || !nameMatches(&check.h,c))continue;
        bank=check;bankIndex=k;live=matched=true;break;
    }
    if(!live && present){bad=true;return;}
    if(live)inverse();
}
static bool grow(Byte* c) {
    const unsigned n=countOf(c);
    if(bank.limit==n)return true;
    if(n<bank.limit)return false;
    // A newly unlocked native page must not overwrite an occupied reserve.
    for(unsigned i=bank.limit;i<n;++i)if(c[inventory+28*i])return false;
    for(unsigned i=bank.limit;i<n;++i){
        auto& e=bank.extra[i-fixed];
        __builtin_memcpy(c+inventory+28*i,&e,28);e={};
    }
    bank.limit=n;
    return true;
}
static bool enable(Byte* c,bool entering=false){
    if(entering && bad && !live && !blocked && initialized && session==c)load(c);
    if(bad || !initialized || blocked || session!=c || At<Word>(c,0x50)!=selected)return false;
    if(live)return grow(c);
    __builtin_memset(&bank,0,sizeof(bank));
    for(unsigned i=0;i<size;++i)bank.map[i]=i;
    bank.limit=countOf(c);
    if(!record(c,data.match,data.h.revision,0)){bad=true;return false;}
    inverse();bankIndex=0;live=matched=true;return true;
}
static bool commit(Byte* c,Word proof) {
    if(!matched)return true;
    Word rev=data.h.revision+1;
    if(!rev)rev=1;
    return record(c,proof,rev,bankIndex^1);
}
static void mark(unsigned p){if(p<bank.limit)locked[p]=1;}
static unsigned protect(Byte* c,Byte* grid){
    __builtin_memset(locked,0,sizeof(locked));
    for(unsigned i=0;i<7;++i)mark(At<Half>(c,base+0x104+2*i));
    for(unsigned i=0;i<120;++i){
        Byte* row=i<40?preset(c,i):data.rows[i-40];
        if(At<Half>(row,0)!=invalid)
            for(unsigned j=0;j<14;j+=2)mark(At<Half>(row,j));
    }
    if(grid)for(unsigned j=0x16;j<=0x1c;j+=2)mark(At<Half>(grid,j));
    auto* p=Wardrobe::Current(c);
    unsigned room=0;
    for(unsigned i=0;i<bank.limit;++i){
        if(p && p->data.items[i].donor)mark(i);
        room+=!locked[i];
    }
    return room;
}
static void exchange(unsigned l,unsigned p){
    unsigned former=bank.map[l],other=reverse[p];
    bank.map[other]=former;reverse[former]=other;
    bank.map[l]=p;reverse[p]=l;
}
// An unmapped slot is brought into the game only when the game needs a
// native slot number. A page of icons never displaces a page of equipment.
static unsigned resolve(Byte* c,unsigned l,Byte* grid) {
    if(l>=size)return invalid;
    unsigned src=bank.map[l];
    if(src<bank.limit)return src;
    protect(c,grid);
    for(auto p:recent)mark(p);
    unsigned dst=invalid;
    for(unsigned i=bank.limit;i;){
        unsigned p=--i;
        if(locked[p])continue;
        if(!at(c,p)->bytes[0]){dst=p;break;}
        if(dst==invalid)dst=p;
    }
    if(dst==invalid)return invalid;
    auto* a=at(c,dst);auto* b=at(c,src);
    Cell tmp=*a;*a=*b;*b=tmp;
    exchange(l,dst);
    recent[(nextEviction++)%10]=dst;
    return dst;
}
static bool activeGrid(Byte* c,Word g) {
    return live && g && (Word(cursor)==g || Word(mirror)==g) && reinterpret_cast<Byte*>(g)[3]==30 && session==c &&
        At<Word>(c,0x50)==selected;
}
static unsigned projectIndex(Byte* c,unsigned index){
    return resolve(c,index,cursor);
}
static unsigned freeCount(Byte* c) {
    unsigned n=0;
    for(unsigned i=0;i<size;++i)n+=!at(c,i)->bytes[0];
    return n;
}
static unsigned empty(Byte* c) {
    for(unsigned i=0;i<size;++i)if(!at(c,bank.map[i])->bytes[0])return resolve(c,i,nullptr);
    return invalid;
}
static bool acquire(Byte* c,bool capacityQuery=false) {
    if(!initialized || session!=c || selected!=At<Word>(c,0x50) || bad || blocked)return false;
    if(live)return grow(c);
    // Reward and gift checks ask for two or five positions before inserting
    // even one record. They need the extended count before the last original
    // slot is used. A single native insertion can still take the stock path.
    if(!capacityQuery){
        const unsigned n=countOf(c);
        for(unsigned i=0;i<n;++i)if(!c[inventory+i*28])return false;
    }
    return enable(c);
}
// Ask the stock selector to compare two real equipment records. Sort only
// the permutation. No item copy, rebinding or quadratic physical swaps.
static bool first(Byte* c,Word owner,unsigned x,unsigned y) {
    auto* a=at(c,x);auto* b=at(c,y);
    if(!b->bytes[0])return true;
    if(!a->bytes[0])return false;
    alignas(4) Cell pair[2]={*a,*b};
    using Pick=Word (*)(Word,Word,Word,Cell*,Word,Word,Word,Word);
    return reinterpret_cast<Pick>(NATIVE_GEAR_PICK)(owner,1,~0u,pair,2,0,0,0)!=1;
}
static Half* order(Byte* c,Word owner) {
    auto* current=check.map;
    auto* other=reverse;
    __builtin_memcpy(current,bank.map,sizeof(bank.map));
    for(unsigned span=1;span<size;span*=2){
        for(unsigned lo=0;lo<size;lo+=span*2){
            unsigned mid=lo+span<size?lo+span:size;
            unsigned end=mid+span<size?mid+span:size;
            unsigned i=lo,j=mid;
            for(unsigned k=lo;k<end;++k){
                if(j==end || (i<mid && first(c,owner,current[i],current[j])))other[k]=current[i++];
                else other[k]=current[j++];
            }
        }
        auto* a=current;current=other;other=a;
    }
    if(current!=check.map)__builtin_memcpy(check.map,current,sizeof(bank.map));
    inverse();
    return check.map;
}
static unsigned preview(Byte* c,Word owner){
    auto* ids=order(c,owner);
    // Use a virtual index list for the temporary sort overlay.
    for(unsigned j=0;j<100;++j)At<Half>(cursor,0x194+2*j)=reverse[ids[j]];
    return reverse[ids[99]];
}
}
