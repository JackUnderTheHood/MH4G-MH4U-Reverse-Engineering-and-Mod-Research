namespace Cabinet {
struct Record { Byte raw[0x130]; };
static_assert(sizeof(Record)==304, "Native quest stride");
struct QuestPages {
    Header h;
    Word page[2];
    Record pool[100];
    Record enrolled[30];
};
static QuestPages qstore;
static unsigned qbank;
static Byte* seenOwner;

static QuestPages pending;
static Word marks[2];
static Record draft;
static Byte* drafting;
static Word draftIndex;
constexpr Word expanded=0x32514e47;
constexpr unsigned poolOffset=0xca2e8,registeredOffset=0xdd04;
static bool occupied(const Record& q){return q.raw[0x129]!=0;}
static unsigned cap(unsigned group){return group?30:100;}
static unsigned baseCap(unsigned group){return group?10:50;}
static Record* rows(QuestPages& q,unsigned group){return group?q.enrolled:q.pool;}
static Record* live(Byte* c,unsigned group){return reinterpret_cast<Record*>(c+(group?registeredOffset:poolOffset));}
static Word* descriptor(unsigned g){return reinterpret_cast<Word*>(g?0x1090b20:0x1090b3c);}
static unsigned count(const Record* p,unsigned n){
    unsigned total=0;
    for(unsigned i=0;i<n;++i)total+=occupied(p[i]);
    return total;
}
static int locate(const Record* p,unsigned n,const Record& rec){
    for(unsigned i=0;i<n;++i)if(occupied(p[i]) && Wardrobe::Equal(p[i].raw+24,rec.raw+24,8))return i;
    return -1;
}
static void changeName(Byte* c,Byte* previous) {
    active=false;seenOwner=nullptr;drafting=nullptr;
    if(!c || c!=owner())return;
    if(readStyles(c,previous) && cache.h.revision)persist(c);
    if(readPage(&pending.h,c,sizeof(pending),true,qbank,previous) && pending.h.revision)
        writePage(&pending.h,c,sizeof(pending),true,qbank);
}
static bool current(Byte* c){return c && seenOwner==c && nameMatches(&qstore.h,c);}
static void copyRows(Record* dst,const Record* src,unsigned n){
    __builtin_memcpy(dst,src,n*sizeof(Record));
}
static bool matches(Record* p,Record* q,unsigned n){
    for(unsigned i=0;i<n;++i)if(occupied(p[i])!=occupied(q[i]) ||
        (occupied(p[i])&&!Wardrobe::Equal(p[i].raw,q[i].raw,sizeof(Record))))return false;
    return true;
}
// The two stock windows remain the save prefix. Import native level changes,
// then fold in the dormant slots. Support an existing test.1 page journal.
static bool commitGuild(Byte* c);

static bool expeditionPayload(const Record* q){
    Word sum=2166136261u;
    const auto* bytes=reinterpret_cast<const Byte*>(q);
    for(unsigned i=0;i<80*sizeof(Record);++i)sum=(sum^bytes[i])*16777619u;
    return sum==0x7794a4a3u;
}
// If the player declined the in-game save immediately after an import,
// the native 50-slot prefix will still be the old prefix on a cold load.
// Never surface the unanchored overflow alone.
static bool abandonedBatch(const QuestPages& stored,Byte* c){
    auto* p=live(c,0);
    unsigned before=count(p,50);
    if(before>20 || count(stored.pool,100)!=80+before || !expeditionPayload(stored.pool+before))return false;
    for(unsigned i=0,ix=0;i<50;++i)if(occupied(p[i]) &&
        !Wardrobe::Equal(p[i].raw,stored.pool[ix++].raw,sizeof(Record)))return false;
    return true;
}
static bool loadGuild(Byte* c,bool refresh=false){
    if(!c)return false;
    if(!current(c)){
        seenOwner=nullptr;
        if(!readPage(&pending.h,c,sizeof(pending),true,qbank))return false;
    }else{
        if(!refresh)return true;
        pending=qstore;
    }
    const bool flat=pending.page[0]==expanded && pending.page[1]==~expanded;
    if(!flat && (pending.page[0]>=2||pending.page[1]>=3))return false;
    if(flat && !current(c) && abandonedBatch(pending,c))
        __builtin_memset(pending.pool+50,0,sizeof(Record)*50);
    for(unsigned g=0;g<2;++g){
        auto* from=rows(pending,g);
        auto* dest=rows(qstore,g);
        const unsigned size=baseCap(g),pages=cap(g)/size;
        unsigned activePage=flat?0:pending.page[g];
        auto* prefix=live(c,g);
        if(!flat && pending.h.revision && !matches(prefix,from+size*activePage,size)){
            for(unsigned k=0;k<pages;++k)if(matches(prefix,from+size*k,size)){activePage=k;break;}
        }
        // A full registered window may be a projection of a later counter
        // page. Join native progress by the same eight-byte quest ID as retail.
        if(flat && g && count(prefix,size)==size && count(from,cap(g))>size){
            // The registered prefix is always ten rows. Resolve each ID just once.
            unsigned target[10],i=0;
            for(;i<size;++i){
                int slot=locate(from,cap(g),prefix[i]);
                if(slot<0)break;
                target[i]=unsigned(slot);
            }
            if(i==size){
                copyRows(dest,from,cap(g));
                for(unsigned j=0;j<size;++j)dest[target[j]]=prefix[j];
                continue;
            }
        }
        unsigned used=0;
        for(unsigned i=0;i<size;++i)if(occupied(prefix[i]))dest[used++]=prefix[i];
        for(unsigned k=0;k<pages;++k)if(k!=activePage){
            for(unsigned i=k*size;i<(k+1)*size;++i)if(occupied(from[i]) && locate(dest,used,from[i])<0)
                dest[used++]=from[i];
        }
        __builtin_memset(dest+used,0,sizeof(Record)*(cap(g)-used));
    }
    qstore.h=pending.h;qstore.page[0]=expanded;qstore.page[1]=~expanded;
    seenOwner=c;
    if(!flat && qstore.h.revision){
        pending=qstore;
        if(!commitGuild(c)){seenOwner=nullptr;return false;}
    }
    return true;
}
static bool commitGuild(Byte* c){
    if(!current(c)||!writePage(&pending.h,c,sizeof(pending),true,qbank))return false;
    qstore=pending;
    for(unsigned g=0;g<2;++g)copyRows(live(c,g),rows(qstore,g),baseCap(g));
    return true;
}
extern "C" void GqBind(Word* d,Word origin){
    unsigned g=d==descriptor(1);
    if(d!=descriptor(g))return;
    auto* c=owner();
    if(!c || d[6]!=Word(live(c,g)) || d[3]!=baseCap(g))return;
    if(!g)marks[0]=marks[1]=0;
    if(loadGuild(c,true)){
        (void)origin;
        d[6]=Word(rows(qstore,g));d[3]=cap(g);
    }
}
static bool bound(Word* d){
    unsigned g=d==descriptor(1);
    return d==descriptor(g)&&d[3]==cap(g)&&d[6]==Word(rows(qstore,g));
}
// Read only fixed descriptor fields, never follow a UI pointer on the plugin thread.
extern "C" __attribute__((noinline)) unsigned GuildListStatus() {
    unsigned status=0;
    for(unsigned i=0;i<2;++i) {
        auto* d=descriptor(i);
        if(!bound(d)) continue;
        auto n=__atomic_load_n(d+2,__ATOMIC_ACQUIRE);
        auto capacity=__atomic_load_n(d+3,__ATOMIC_ACQUIRE);
        if(n<=capacity && capacity==cap(i) && bound(d))
            status|=(n|(capacity<<8))<<(16*i);
    }
    return status;
}
extern "C" unsigned GqFlag(Word* d,unsigned index,unsigned toggle){
    if(index>=d[2]||index>=d[3]||index>=100)return 0;
    Word* ptr=index<64?d+4+(index>>5):marks+((index-64)>>5);
    const Word bit=1u<<(index&31u);
    bool old=(*ptr&bit)!=0;
    if(toggle)*ptr^=bit;
    return old;
}
// Only the first two selection words reside in the native descriptor.
static unsigned markedWords(Word* d,bool toggle,bool clear){
    if(!d)return 0;
    unsigned total=0,n=d[2]<d[3]?d[2]:d[3];
    if(n>100)n=100;
    for(unsigned i=0;n;++i){
        Word& bits=i<2?d[4+i]:marks[i-2];
        const unsigned take=n<32?n:32;
        const Word mask=~Word(0)>>(32-take);
        if(toggle)bits=clear?(bits&~mask):(bits|mask);
        else{
            Word x=bits&mask;
            x-=(x>>1)&0x55555555u;
            x=(x&0x33333333u)+((x>>2)&0x33333333u);
            total+=(((x+(x>>4))&0x0f0f0f0fu)*0x01010101u)>>24;
        }
        n-=take;
    }
    return total;
}
extern "C" unsigned GqCount(Word* d){
    return markedWords(d,false,false);
}
extern "C" unsigned GqAll(Word* d){
    if(!d)return 0;
    const bool clear=GqCount(d)==d[2];
    markedWords(d,true,clear);
    return clear;
}
extern "C" unsigned GqSubmit(Word* d,unsigned promote){
    auto* c=owner();
    const unsigned g=d==descriptor(1);
    if(!bound(d)||!current(c)||d[2]>cap(g)||(promote&&g))return 0;
    if(!loadGuild(c,true) || d[2]!=count(rows(qstore,g),cap(g)))return 0;
    unsigned keep=0,tail=count(qstore.enrolled,30),changes=0;
    pending=qstore;
    auto* target=rows(pending,g);
    for(unsigned i=0;i<d[2];++i){
        auto& rec=rows(qstore,g)[i];
        if(!GqFlag(d,i,0)){target[keep++]=rec;continue;}
        if(promote){
            if(tail>=30||locate(pending.enrolled,tail,rec)>=0)return 0;
            pending.enrolled[tail++]=rec;
        }
        ++changes;
    }
    __builtin_memset(target+keep,0,(cap(g)-keep)*sizeof(Record));
    if(!changes || !commitGuild(c))return 0;
    if(!g)marks[0]=marks[1]=0;
    d[4]=d[5]=0;
    return changes;
}
extern "C" unsigned GqTotal(unsigned group){
    auto* c=owner();
    if(!loadGuild(c))return ~0u;
    // Prefix levels can be updated by the native completion path.
    unsigned n=baseCap(group);
    return count(live(c,group),n)+count(rows(qstore,group)+n,cap(group)-n);
}
extern "C" unsigned GqSpace(unsigned g){
    unsigned n=GqTotal(g);
    return n==~0u?n:cap(g)-n;
}
extern "C" unsigned GqLookup(const Record* q,unsigned g){
    auto* c=owner();
    if(!q||!loadGuild(c))return ~0u;
    unsigned n=baseCap(g);
    if(g && occupied(qstore.enrolled[10]))return unsigned(locate(qstore.enrolled,30,*q)+1);
    int index=locate(live(c,g),n,*q);
    if(index>=0)return unsigned(index)+1;
    index=locate(rows(qstore,g)+n,cap(g)-n,*q);
    return index<0?0:n+1+index;
}
extern "C" unsigned GqDuplicate(const Record* q){
    auto n=GqLookup(q,0);return n?n:GqLookup(q,1);
}
extern "C" Record* GqRegistered(unsigned index) {
    auto* c=owner();
    if(!loadGuild(c))return reinterpret_cast<Record*>(~0u);
    if(index>=30)return nullptr;
    auto* q=qstore.enrolled+index;
    if(!occupied(qstore.enrolled[10]) && index<10 && occupied(live(c,1)[index]))q=live(c,1)+index;
    return occupied(*q)?q:nullptr;
}
// Quest counter IDs are fixed at 45100..45109. The following 16 IDs belong
// to a different list. Keep the ten-slot native cache and stage only valid
// records for the selected eight-row page. Management order stays canonical.
static unsigned counterPage,counterTotal;
extern "C" unsigned GqBoard(unsigned requested){
    counterTotal=0;
    auto* c=owner();
    auto* mgr=*reinterpret_cast<Byte**>(0xfbeffc);
    if(!mgr || !loadGuild(c,true))return 0;
    const unsigned total=count(qstore.enrolled,30);
    if(total<=10 || !qstore.h.revision || count(live(c,1),10)!=10)return 0;
    auto resolve=reinterpret_cast<Byte*(*)(Byte*,unsigned)>(0x6ae838);
    auto pack=reinterpret_cast<void(*)(Byte*,Byte*,unsigned)>(0xc2041c);
    Byte* table[10];
    for(unsigned i=0;i<10;++i){
        table[i]=resolve(mgr,45100+i);
        if(!table[i] || (i && table[i]!=table[i-1]+0x128))return 0;
    }
    // Flush changed levels/rare flags before evicting a native slot.
    if(hashData(&qstore.h,sizeof(qstore))!=qstore.h.hash){
        pending=qstore;
        if(!commitGuild(c))return 0;
    }
    counterPage=requested<(total+7)/8?requested:0;
    for(unsigned i=0;i<10;++i){
        unsigned ix=counterPage*8+i;
        if(ix>=total)ix-=total;
        live(c,1)[i]=qstore.enrolled[ix];
        __builtin_memset(table[i],0,0x128);
        pack(c,table[i],i);
    }
    counterTotal=total;
    return total;
}
extern "C" unsigned GqPageInfo(){
    if(!counterTotal)return 0;
    const unsigned left=counterTotal-8*counterPage;
    return (counterTotal<<16)|(counterPage<<8)|(left>8?8:left);
}
extern "C" unsigned GqBegin(Record* first,Record** dest){
    drafting=nullptr;
    auto* c=owner();
    if(!c || live(c,0)!=first || !loadGuild(c,true))return ~0u;
    draftIndex=count(qstore.pool,100);
    if(draftIndex<100){
        __builtin_memset(&draft,0,sizeof(draft));
        drafting=c;
        *dest=&draft;
    }
    return draftIndex;
}
extern "C" unsigned GqEnd(Record* p,unsigned index){
    if(p!=&draft)return index;
    auto* c=drafting;drafting=nullptr;
    if(!current(c)||index!=draftIndex||index>=100||!occupied(*p)||occupied(qstore.pool[index]))return ~0u;
    pending=qstore;pending.pool[index]=*p;
    return commitGuild(c)?index:~0u;
}
extern "C" unsigned GqAccept(Record* p){
    auto* c=owner();
    if(!loadGuild(c,true))return ~0u;
    auto n=count(qstore.pool,100);
    if(!p||!occupied(*p)||n==100||GqDuplicate(p))return 0;
    pending=qstore;
    // Preserve the title's normalized 0x12e payload. No network format changes.
    reinterpret_cast<void(*)(Byte*,Record*,Record*)>(0xc23e60)(c,pending.pool+n,p);
    return commitGuild(c);
}
}


