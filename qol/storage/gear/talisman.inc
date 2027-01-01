// The native filtered talisman list holds nine rows per page. The stock
// list allocator only holds 1500 entries. Feed the native ranker a private
// linear view and its own output pointer. Neither native allocation grows.
namespace Talismans {
using namespace Gear;
alignas(4) static Cell records[3000];
static Word ranked[3000];
static Word* target=ranked;
static Word owner,frame,total,offset;
constexpr unsigned window=2250; // 250 nine-row pages, below the byte limit
static bool active(Byte* c,Word parent){
    return parent && parent==owner && activeGrid(c,parent+0xfa1c) &&
        At<Byte>(reinterpret_cast<Byte*>(parent),0xe8b8+0x41)==13;
}
static unsigned visible(){
    unsigned n=total-offset;
    return n>window?window:n;
}
static void showPage(){
    At<Word>(reinterpret_cast<Byte*>(owner),0x1f564)=visible();
}
static void build(Byte* c,Word* r) {
    Word link=r[14+9];
    if(link!=FROM_a47a88 && link!=FROM_a47edc && link!=FROM_a48630)return;
    Word prev=owner;owner=r[4];
    if(!active(c,owner) || r[5]!=Word(c+base) || r[0]!=bank.limit || r[7]!=owner+0x1f564){
        owner=0;return;
    }
    if(link==FROM_a47a88 || owner!=prev)offset=0;
    frame=Word(r+14);
    total=0;
    for(unsigned i=0;i<Gear::size;++i){
        auto* q=at(c,bank.map[i]);
        if(q->bytes[0]==6)records[i]=*q;
        else records[i].bytes[0]=0;
    }
    r[0]=Gear::size;
    r[5]=Word(records)-0x173e;
}
static void endBuild(Word* r){
    if(!frame || frame!=Word(r+14) || !owner || r[7]!=owner+0x1f564)return;
    frame=0;
    total=*reinterpret_cast<Word*>(r[7]);
    if(total>Gear::size){owner=0;return;}
    if(total<=window)offset=0;
    showPage();
}
static void navigate(Byte* c, Word* r) {
    if(!active(c,r[7]) || total<=window || r[4]!=owner+0xe8b8+0x140c)return;
    Byte* list=reinterpret_cast<Byte*>(r[4]);
    unsigned old=list[2],pages=list[3];
    bool back=(r[8]&4) && old==0;
    bool next=!(r[8]&4) && (r[8]&8) && old+1==pages;
    if(!back && !next)return;
    offset=offset?0:window;
    showPage();
    list[3]=(visible()+8)/9;
    r[1]=list[3]; // The following native last-page row clamp uses this copy.
    r[0]=back?list[3]-1:0;
}
}
