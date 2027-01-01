#pragma once
#include <CTRPluginFramework.hpp>

// The only SD boundary. Keep the original save archive and QoL preferences separate.
// Result 1 is a complete transfer, 0 means an absent file, -1 is an I/O failure.
extern "C" __attribute__((noinline)) int TransmogFile(unsigned slot, unsigned bank,
                                                       void* bytes, unsigned size, bool write) {
    using CTRPluginFramework::File;
    constexpr const char* paths[] = {
        "/luma/plugins/000400000011D700/MH4G-transmog-1.bin",
        "/luma/plugins/000400000011D700/MH4G-transmog-2.bin",
        "/luma/plugins/000400000011D700/MH4G-transmog-3.bin",
        "/luma/plugins/000400000011D700/MH4G-transmog-v2-1.bin",
        "/luma/plugins/000400000011D700/MH4G-transmog-v2-2.bin",
        "/luma/plugins/000400000011D700/MH4G-transmog-v2-3.bin",
    };
    if (slot >= 3 || bank > 1 || !bytes) return -1;
    // Read v1 on first import only. Never seek a v2 block in a v1 file.
    if (size==51048)slot+=3;
    else if (size!=45048 || write)return -1;
    File file;
    if (!write && File::Exists(paths[slot]) == 0) return 0;
    if (File::Open(file, paths[slot], write ? File::RWC | File::SYNC : File::READ) != File::SUCCESS)
        return -1;
    const unsigned offset = bank * size;
    const bool complete = file.Seek(offset, File::SET) == File::SUCCESS &&
        (write ? file.Write(bytes, size) : file.Read(bytes, size)) == File::SUCCESS &&
        file.Tell() == offset + size;
    return file.Close() == File::SUCCESS && complete ? 1 : -1;
}
/* @Q22:install.inc@ */// These files have their own magic, revision, checksum and alternating banks.
// MTG1 and the game saves retain their original lengths.

extern "C" __attribute__((noinline)) unsigned InputButtons5(){
    if(!hidSharedMem)return 0;
    unsigned ring=hidSharedMem[4];
    return ring<=7?hidSharedMem[10+ring*4]:0;
}
extern "C" __attribute__((noinline)) int CabinetFile(unsigned slot, unsigned code,
                                                     void* data, unsigned bytes, bool write) {
    using CTRPluginFramework::File;
    static constexpr const char* paths[] = {
        "/luma/plugins/000400000011D700/MH4G-outfits-1.bin",
        "/luma/plugins/000400000011D700/MH4G-outfits-2.bin",
        "/luma/plugins/000400000011D700/MH4G-outfits-3.bin",
/* @Q22:journal_paths.inc@ */
        "/luma/plugins/000400000011D700/MH4G-outfits-v2-1.bin",
        "/luma/plugins/000400000011D700/MH4G-outfits-v2-2.bin",
        "/luma/plugins/000400000011D700/MH4G-outfits-v2-3.bin",
    };
    if (slot >= 3 || code >= 6 || !bytes || !data) return -1;
    if (code<2 ? (bytes!=1164 || write) : code<4 ? bytes!=39568 : bytes!=5164)return -1;
    const char* path=paths[(code>>1)*3+slot];
    File f;
    if (!write && File::Exists(path)==0) return 0;
    if (File::Open(f,path,write ? File::RWC | File::SYNC : File::READ)!=File::SUCCESS) return -1;
    const unsigned offset=(code&1)*bytes;
    const bool ok=f.Seek(offset,File::SET)==File::SUCCESS &&
        (write ? f.Write(data,bytes) : f.Read(data,bytes))==File::SUCCESS && f.Tell()==offset+bytes;
    return f.Close()==File::SUCCESS && ok ? 1 : -1;
}
extern "C" {
    unsigned cabinetReady=0;
    void OutfitWriteHook();
    void OutfitClearHook();
    void OutfitMoveHook();
}
extern "C" {
    unsigned fittingReady=0,paintReady=0,outfitKeyboardReady=0;
    void FittingHook();
    void OutfitInkHook();
}
// Keep both optional routes independent of equipment, quests and of one
// another. The new pages are unreachable until their own replay is live.

// Desktop input is opt-in. It feeds the live text editor; the original game
// remains the sole owner of the final confirmation, field checks and actions.
#include <3ds/applets/swkbd.h>
extern "C" void EditPollHook5();
namespace FieldInput5 {
using U=unsigned;
using B=unsigned char;
template<class T> static T& get(B* p,U k){return *reinterpret_cast<T*>(p+k);}
struct Field {
    B *game,*keyboard,*editor;
    char16_t* text;
    U limit,size,cursor,kind;
    bool inspect(B* g){
        if(!g || g!=*reinterpret_cast<B**>(0xf976b8))return false;
        auto* k=*reinterpret_cast<B**>(0x102e8dc);
        if(!k || get<B*>(g,0x2f18)!=k || !g[0x2f18+4] ||
           get<B*>(k,0x14)!=g+0x2f60 || get<U>(k,0x520)!=1 ||
           get<U>(k,0x524)!=~0u || get<U>(k,0x28) || get<U>(k,0x2c))return false;
        auto* e=get<B*>(k,0x518);
        if(!e || !get<B*>(e,4))return false;
        auto* lines=get<B*>(e,4);
        if(!get<B*>(lines,0x10) || !get<B*>(lines,0x24))return false;
        auto* buf=get<char16_t*>(e,0x10);
        const U max=get<U>(g,0x2f18+8),n=get<U>(e,8),at=get<U>(e,0x14),type=get<U>(k,0x1c);
        if(!buf || buf!=get<char16_t*>(k,0x480) || !max || max>28 || n>max || at>n ||
            max!=get<U>(e,12) || max!=get<unsigned short>(k,0x3c) || type>3 ||
            get<U>(k,0x47c)<max+1 || buf[n])return false;
        game=g;keyboard=k;editor=e;text=buf;limit=max;size=n;cursor=at;kind=type;
        return true;
    }
    void replace(const char16_t* s,U n,U at)const {
        Field now;
        if(!s || !n || n>limit || at>n || !now.inspect(game) || now.editor!=editor ||
           now.keyboard!=keyboard || now.text!=text || now.size!=size || now.cursor!=cursor ||
           now.kind!=kind || now.limit!=limit)return;
        for(U i=0;i<n;++i){
            char16_t x=s[i];
            if(x<32 || (x>=0x7f && x<=0x9f) || (x>=0xd800 && x<=0xf8ff) || x>=0xfffe ||
               (x>=0x200b && x<=0x200f) || (x>=0x2028 && x<=0x202e) || (x>=0x2066 && x<=0x2069) ||
               x==0xfeff || (kind==2 && (x<u'0'||x>u'9')))return;
        }
        // These are the native setter and cursor calls paired at 0x3ee060.
        reinterpret_cast<void(*)(B*,const char16_t*,U)>(0x6501d4)(editor,s,n);
        reinterpret_cast<void(*)(B*,U,U,U)>(0x64fc70)(editor,at,1,1);
    }
};
static_assert(sizeof(SwkbdState)==0x400 && __builtin_offsetof(SwkbdState,result)==0x138 &&
              __builtin_offsetof(SwkbdState,text_length)==0x148,"Azahar SWKBD ABI");
// Azahar requires a Private page for a process-backed shared block. 3GX
// code/BSS mappings need not be Private. Commit a free page for this request.
extern "C" __attribute__((noinline)) unsigned EditPage5(){
    u32 last=0,at=0x08000000;
    for(unsigned i=0;i<2048 && at<0x10000000;++i){
        MemInfo mi{};PageInfo pi{};
        if(R_FAILED(svcQueryMemory(&mi,&pi,at)) || !mi.size || mi.base_addr>at)break;
        u32 end=mi.base_addr+mi.size;
        if(!end || end>0x10000000u)end=0x10000000u;
        if(end<=at)break;
        if(mi.state==MEMSTATE_FREE && end-at>=0x1000)last=end-0x1000;
        at=end;
    }
    u32 out=0;
    if(!last || R_FAILED(svcControlMemory(&out,last,0,0x1000,MEMOP_ALLOC,MemPerm(3))))return 0;
    return out;
}
extern "C" __attribute__((noinline)) void EditFreePage5(unsigned ptr){
    u32 out=0;
    svcControlMemory(&out,ptr,0,0x1000,MEMOP_FREE,MemPerm(0));
}
extern "C" __attribute__((noinline)) unsigned EditMap5(unsigned ptr){
    Handle h=0;
    return R_SUCCEEDED(svcCreateMemoryBlock(&h,ptr,0x1000,MemPerm(3),MemPerm(3)))?h:0;
}
extern "C" __attribute__((noinline)) void EditRelease5(unsigned h){svcCloseHandle(h);}
static SwkbdState option;
extern "C" __attribute__((noinline)) bool EditDesktop5(const Field* f,char16_t* output,U* n){
    // Use the title's APT dispatcher and GSP hand-off. Do not initialize a
    // second client, take the applet lock, synthesize input or submit chat.
    U ptr=EditPage5();
    if(!ptr)return false;
    auto* page=reinterpret_cast<B*>(ptr);
    __builtin_memset(page,0,4096);
    U handle=EditMap5(ptr);
    if(!handle){EditFreePage5(ptr);return false;}
    auto& c=option;
    __builtin_memset(&c,0,sizeof(c));
    c.type=f->kind==2?SWKBD_TYPE_NUMPAD:SWKBD_TYPE_NORMAL;
    c.num_buttons_m1=1;c.valid_input=SWKBD_NOTEMPTY_NOTBLANK;
    c.max_text_len=f->limit;c.button_submits_text[SWKBD_BUTTON_CONFIRM]=true;
    c.initial_text_offset=c.dict_offset=c.initial_status_offset=c.initial_learning_offset=-1;
    c.status_offset=c.learning_offset=c.text_offset=-1;
    c.version=5;c.shared_memory_size=4096;
    // The SDK can be built with short enums. APT always transports a full
    // signed little-endian word at 0x138, including its negative sentinel.
    int result=-1;
    __builtin_memcpy(reinterpret_cast<B*>(&c)+0x138,&result,4);
    const char16_t* hint=f->kind==2?u"Digits only. Cancel keeps the current text.":u"Keyboard / IME    \u8f93\u5165\u540e\u8bf7\u5728\u6e38\u620f\u4e2d\u786e\u8ba4";
    for(U i=0;hint[i] && i<64;++i)c.hint_text[i]=hint[i];
    using Prepare=int(*)(U);
    using Start=int(*)(U,void*,U,U);
    using Wait=U(*)(U*,void*,U,U*,U,unsigned long long);
    U reply=0,returned=0;
    bool ok=false;
    if(reinterpret_cast<Prepare>(0x55ba48)(0x401)>=0 &&
       reinterpret_cast<Start>(0x55b180)(0x401,&c,sizeof(c),handle)>=0){
        reinterpret_cast<Wait>(0x10ab9c)(&reply,&c,sizeof(c),&returned,0,
            *reinterpret_cast<volatile unsigned long long*>(0x1037ec0));
        __builtin_memcpy(&result,reinterpret_cast<B*>(&c)+0x138,4);
        if(result==SWKBD_D1_CLICK1 && c.text_length && c.text_length<=f->limit &&
           c.text_offset>=0 && !(c.text_offset&1) &&
           unsigned(c.text_offset)+(c.text_length+1)*2u<=4096){
            auto* t=reinterpret_cast<const char16_t*>(page+c.text_offset);
            if(!t[c.text_length]){
                *n=c.text_length;
                __builtin_memcpy(output,t,(*n+1)*2);
                ok=true;
            }
        }
    }
    if(returned && returned!=handle)EditRelease5(returned);
    __builtin_memset(page,0,4096);
    EditRelease5(handle);
    EditFreePage5(ptr);
    return ok;
}

// No dictionary or conversion code is built for either western route.
extern "C" unsigned StartMenuLocale();
/* @JP:compose@ */

static_assert(sizeof(Tone5)==8,"Pinyin group ABI");
static unsigned char hanHealth5;
extern "C" __attribute__((noinline)) bool SyllablesReady5(){
    if(hanHealth5)return hanHealth5==1;
    unsigned h=2166136261u;
    auto feed=[&](const void* data,U n){
        auto* bytes=reinterpret_cast<const volatile unsigned char*>(data);
        for(U i=0;i<n;++i)h=(h^bytes[i])*16777619u;
    };
    feed(tones,sizeof(tones));feed(characters,sizeof(characters));
    hanHealth5=h==0x1a9aa83du?1:2;
    return hanHealth5==1;
}
static const Tone5* lookup(U key){
    U left=0,right=sizeof(tones)/sizeof(tones[0]);
    while(left<right){
        U mid=(left+right)>>1;
        if(tones[mid].key==key){
            if(!tones[mid].count || U(tones[mid].base)+tones[mid].count>sizeof(characters)/sizeof(characters[0]))return nullptr;
            return &tones[mid];
        }
        if(tones[mid].key<key)left=mid+1;else right=mid;
    }
    return nullptr;
}
static U latin(U ch){
    if(ch>=0xff01 && ch<=0xff5e)ch-=0xfee0;
    if(ch>=97 && ch<=122)ch-=32;
    if(ch==0xfc || ch==0xdc)ch=86;
    return ch>=65 && ch<=90 ? ch-64 : 0;
}
struct Candidate {
    B* owner;
    const Tone5* tone;
    U index,size,cursor;
    bool same(const Field& f)const{
        return owner==f.editor && tone && index<tone->count && U(tone->base)+index<sizeof(characters)/sizeof(characters[0]) && cursor && f.cursor==cursor &&
            f.size==size && f.text[cursor-1]==characters[tone->base+index];
    }
};
static Candidate choice;
extern "C" __attribute__((noinline)) bool EditSyllable5(const Field* ref,bool previous,
                                                        char16_t* out,U* n,U* pos){
    const Field& f=*ref;
    if(f.kind==2 || !f.cursor || f.cursor>f.size || f.size>28 || f.editor[0x2c] || !SyllablesReady5())return false;
    for(U i=0;i<f.size;++i)out[i]=f.text[i];
    if(choice.same(f)){
        auto& c=choice;
        c.index=previous?(c.index?c.index-1:c.tone->count-1):(c.index+1==c.tone->count?0:c.index+1);
        out[f.cursor-1]=characters[c.tone->base+c.index];
        *n=f.size;*pos=f.cursor;out[*n]=0;
        return true;
    }
    U a=f.cursor;
    while(a && latin(f.text[a-1]))--a;
    if(a==f.cursor)return false;
    // The cursor selects the end of the composition. Prefer the fewest
    // syllables; equal costs keep the longest first syllable. The last
    // character remains available for explicit candidate cycling.
    const Tone5* words[29]{};
    B count[29]{},next[29]{};
    for(U end=f.cursor;end>a;--end){
        U i=end-1,key=0;
        count[i]=255;
        for(U j=i;j<f.cursor && j<i+6;++j){
            key=key*27+latin(f.text[j]);
            if(count[j+1]>=count[i])continue;
            auto* t=lookup(key);
            if(t && count[j+1]+1u<=count[i]){
                words[i]=t;next[i]=j+1;count[i]=count[j+1]+1;
            }
        }
    }
    if(count[a]==255)return false;
    U p=a,index=0;
    const Tone5* last=nullptr;
    while(a<f.cursor){
        last=words[a];a=next[a];
        index=previous && a==f.cursor?last->count-1:0;
        out[p++]=characters[last->base+index];
    }
    *pos=p;
    for(U i=f.cursor;i<f.size;++i)out[p++]=f.text[i];
    *n=p;out[p]=0;
    choice={f.editor,last,index,p,*pos};
    return true;
}


// Local focus for the title's own lower-screen keyboard. Never edit HID,
// the title's global pad state, or any native quest or outfit records.
extern "C" void KeyPadHook6();
static bool padReady6;
static bool live6(const void* ptr){
    U a=reinterpret_cast<U>(ptr);
    return !(a&3) && ((a>=0x08000000u && a<0x0ffff000u) ||
        (a>=0x14000000u && a<0x1ffff000u) || (a>=0x30000000u && a<0x3ffff000u));
}
static bool begins6(const char* s,const char* prefix){
    for(U i=0;prefix[i];++i)if(s[i]!=prefix[i])return false;
    return true;
}
static B* pane6(B* node){
    if(!live6(node) || get<U>(node,0)!=0xe5c5acu)return nullptr;
    B* obj=get<B*>(node,8);
    if(!live6(obj))return nullptr;
    B* p=get<B*>(obj,8);
    return live6(p)?p:nullptr;
}
struct Face6 {
    B* node;
    B* pane;
    U low,high;
};
struct Key6 {
    B* button;
    short x,y;
    const char* name() const {return reinterpret_cast<char*>(button+0x20);}
    bool at(const char* id) const {return begins6(name(),id);}
};
static const U maxKeys6=104;
static const U focusInk6=0xff1912e8;
static Key6 row6[maxKeys6];
struct KeyState6 {
    B* editor;
    B* keyboard;
    B* buttons;
    B* head;
    B* target;
    B* bookmark;
    U previous,held,age,mask;
    U pulse;
    U count;
    bool staged,controller,swallow,shortcut,first;
    Face6 ink[2];
};
static KeyState6 ks6;

// Resolve the same type-3 bounds the stock hit test uses. Different keyboard
// layouts can move a key, change its caption or omit it altogether.
static bool bounds6(B* button,Key6& item){
    auto* root=get<B*>(button,0x54);
    if(!live6(root) || !get<U>(root,0x160))return false;
    auto** views=get<B**>(root,0x154);
    if(!live6(views) || !live6(*views))return false;
    using Find=B*(*)(B*,B*);
    B* group=reinterpret_cast<Find>(0x655c24)(root+0x2a0,button+0x20);
    if(!live6(group))return false;
    auto* link=get<B*>(group,0x1c);
    if(!live6(link)||link==group+0x18)return false;
    auto* child=get<B*>(link,12);
    if(!live6(child) || child[0x10]!=3)return false;
    auto* box=get<B*>(child,8);
    if(!live6(box))return false;
    float l=get<float>(box,0x20),t=get<float>(box,0x24),r=get<float>(box,0x28),b=get<float>(box,0x2c);
    float x=160.f+get<float>(*views,0x28)-(l+r)*0.5f;
    float y=120.f+get<float>(*views,0x2c)-(t+b)*0.5f;
    if(!(r-l>=4.f && b-t>=4.f && x>=1.f && x<320.f && y>=1.f && y<240.f))return false;
    item={button,short(x+0.5f),short(y+0.5f)};
    return true;
}
static bool button6(B* b){
    const char* tag=reinterpret_cast<const char*>(b+0x20);
    if(!b[0x18])return false;
    bool known=begins6(tag,"G_key") || begins6(tag,"G_romanKey_") ||
        begins6(tag,"G_ktpMode_") || begins6(tag,"G_btn_");
    return known && pane6(get<B*>(b,0x34));
}
static void tint6(B* btn,bool on){
    for(U i=0;i<2;++i){
        Face6& old=ks6.ink[i];
        B* node=get<B*>(btn,0x34+i*4);
        B* p=pane6(node);
        if(!p){old={};continue;}
        U& lo=get<U>(p,0x3c);
        U& hi=get<U>(p,0x40);
        if(!on){
            if(old.pane==p && old.node==node && lo==focusInk6 && hi==focusInk6){
                lo=old.low;hi=old.high;node[0x10]=1;
            }
            old={};
        }else if(lo!=focusInk6 || hi!=focusInk6){
            old={node,p,lo,hi};
            lo=hi=focusInk6;node[0x10]=1;
        }
    }
}
// Only visit controls that are currently linked to this live keyboard.
// No retained pane pointer is dereferenced after an editor or layout change.
static bool gather6(B* buttons,bool layout){
    U length=get<U>(buttons,8);
    if(!length || length>160)return false;
    B* link=get<B*>(buttons,0x10);
    bool found=false;
    U n=0;
    for(U i=0;i<length;++i){
        if(!live6(link)||link==buttons+12)return false;
        B* b=link-4;
        link=get<B*>(b,8);
        // On an idle frame validate every link, but inspect the face of the focus key only.
        if(!layout && b!=ks6.target)continue;
        if(!get<U>(b,0) || !button6(b))continue;
        if(b==ks6.target)found=true;
        if(layout && n<maxKeys6 && bounds6(b,row6[n]))++n;
    }
    if(link!=buttons+12)return false;
    if(!found){
        ks6.target=nullptr;
        // Discard a cached layout if the active button vanished.
        if(!layout)ks6.count=0;
    }
    if(layout){ks6.count=n;ks6.head=get<B*>(buttons,0x10);}
    return true;
}
static Key6* find6(const char* id){
    for(U i=0;i<ks6.count;++i)if(row6[i].at(id))return &row6[i];
    return nullptr;
}
static Key6* current6(){
    for(U i=0;i<ks6.count;++i)if(row6[i].button==ks6.target)return &row6[i];
    if(ks6.bookmark)for(U i=0;i<ks6.count;++i)
        if(row6[i].button==ks6.bookmark)return &row6[i];
    if(Key6* q=find6("G_key_11"))return q;
    if(Key6* q=find6("G_key_00"))return q;
    for(U i=0;i<ks6.count;++i)if(!row6[i].at("G_btn_"))return &row6[i];
    return nullptr;
}
static void select6(Key6* item){
    if(ks6.target && (!item || item->button!=ks6.target))tint6(ks6.target,false);
    ks6.target=item?item->button:nullptr;
    if(ks6.target){ks6.bookmark=ks6.target;tint6(ks6.target,true);}
}
static unsigned dist6(int x){return unsigned(x<0?-x:x);}
static Key6* walk6(Key6* from,U direction){
    bool horizontal=(direction&0x30)!=0;
    bool forward=(direction&0x90)!=0;
    Key6 *next=nullptr,*wrap=nullptr;
    U best=~0u,around=~0u;
    for(U j=0;j<ks6.count;++j){
        Key6* item=&row6[j];
        if(from==item)continue;
        int dx=item->x-from->x,dy=item->y-from->y;
        int step=horizontal?dx:dy;
        if(!forward)step=-step;
        U side=dist6(horizontal?dy:dx);
        if(horizontal ? side>5 : dist6(step)<=5)continue;
        U score=dist6(step)*8+side;
        if(step>0 && score<best){best=score;next=item;}
        // Wrap within the same row. Vertical motion stops at each edge.
        if(horizontal && step<0 && U(320+step)<around){around=U(320+step);wrap=item;}
    }
    return next?next:(wrap?wrap:from);
}
// A single local stylus press. The native pad refresh provides its trailing
// edge, so actual key entry, shift, backspace and confirm keep their checks.
static void tap6(B* pad,const Key6* key){
    if(!key || pad[0x1c] || pad[0x1d])return;
    get<float>(pad,0x20)=float(key->x); get<float>(pad,0x24)=float(key->y);
    get<float>(pad,0x28)=key->x-160.f; get<float>(pad,0x2c)=120.f-key->y;
    pad[0x1c]=1;
    ks6.pulse=1;
}
static U repeat6(U state,U edge){
    U dir=state&0xf0;
    if(!dir || (dir&(dir-1))){ks6.held=0;ks6.age=0;return 0;}
    if(ks6.held!=dir || (edge&dir)){
        ks6.held=dir;ks6.age=0;return dir;
    }
    if(++ks6.age<19)return 0;
    ks6.age=14;return dir;
}

extern "C" void HanPanelHook6();
static bool panelReady6;
static const U per6=7;
struct Strip6 {
    char16_t text[29];
    B *keyboard,*editor,*manager,*panel;
    const Tone5* tone;
    U size,cursor,begin,end,page,index,version,painted,commit,shoulder;
    U visible,touchCell,touchVersion;
    bool valid,focus,drawn,disabled;
    short left[per6],right[per6];
};
static Strip6 bar6;
static void bump6(){
    if(++bar6.version==0)++bar6.version;
    bar6.painted=0;bar6.commit=0;bar6.visible=0;
}
static bool same6(const Field& f){
    if(!bar6.valid || f.keyboard!=bar6.keyboard || f.editor!=bar6.editor ||
       get<B*>(f.keyboard,0x51c)!=bar6.manager || f.size!=bar6.size || f.cursor!=bar6.cursor)return false;
    for(U i=0;i<f.size;++i)if(bar6.text[i]!=f.text[i])return false;
    return true;
}
static bool service6(const Field& f){
    if(!panelReady6 || f.kind==2 || f.editor[0x2c] || !f.keyboard[0x498] ||
       !f.cursor || !latin(f.text[f.cursor-1]) || StartMenuLocale()!=2)return false;
    B* m=get<B*>(f.keyboard,0x51c);
    return live6(m) && get<U>(m,0)==0xe5bb1cu && get<B*>(m,0x6958c)==f.editor &&
        get<U>(f.keyboard,0)==0xe423ccu && get<U>(f.editor,0)==0xe5b934u && SyllablesReady5();
}
static void drop6(){
    if(bar6.valid || bar6.tone || bar6.commit)bump6();
    bar6.valid=false;bar6.focus=false;bar6.tone=nullptr;
    bar6.touchCell=0;bar6.shoulder=0;bar6.index=0;bar6.page=0;
}
// Prefer the smallest number of full syllables, breaking ties toward a
// longer first syllable. Select them from left to right without replacing
// unconfirmed syllables, search initials, surrounding text or the suffix.
static void phrase6(const Field& f){
    if(!service6(f)){
        if(bar6.valid || bar6.tone || bar6.commit || bar6.focus || bar6.touchCell || bar6.shoulder)drop6();
        return;
    }
    if(same6(f))return;
    drop6();
    bar6.keyboard=f.keyboard;bar6.editor=f.editor;
    bar6.manager=get<B*>(f.keyboard,0x51c);
    bar6.size=f.size;bar6.cursor=f.cursor;
    for(U i=0;i<=f.size;++i)bar6.text[i]=f.text[i];
    bar6.valid=true;
    U a=f.cursor;
    while(a && latin(f.text[a-1]))--a;
    B cost[29]{};
    for(U k=f.cursor;k>a;--k){
        U i=k-1,key=0;
        cost[i]=255;
        for(U j=i;j<f.cursor && j<i+6;++j){
            key=key*27+latin(f.text[j]);
            if(cost[j+1]>=cost[i])continue;
            auto* t=lookup(key);
            if(t){
                cost[i]=B(cost[j+1]+1);
                if(i==a){bar6.begin=a;bar6.end=j+1;bar6.tone=t;}
            }
        }
    }
    if(bar6.tone)bump6();
}
static U pages6(){return bar6.tone?(bar6.tone->count+per6-1)/per6:0;}
static U shown6(){
    if(!bar6.tone || bar6.page>=pages6())return 0;
    U remain=bar6.tone->count-bar6.page*per6;
    return remain<per6?remain:per6;
}
static bool showing6(){
    return bar6.tone && bar6.drawn && bar6.painted==bar6.version && bar6.visible==shown6() && bar6.visible;
}
static void turn6(bool back){
    U total=pages6();
    if(!total)return;
    if(total>1){
        if(back)bar6.page=bar6.page?bar6.page-1:total-1;
        else bar6.page=(bar6.page+1==total)?0:bar6.page+1;
        bump6();
    }
    bar6.index=0;bar6.focus=true;
}
static void request6(U n){
    if(!showing6() || n>=bar6.visible)return;
    bar6.commit=bar6.page*per6+n+1;
}
static void apply6(Field& f){
    if(!bar6.commit)return;
    U n=bar6.commit-1;
    bar6.commit=0;
    if(!showing6() || !same6(f) || !service6(f) || n>=bar6.tone->count ||
       bar6.begin>=bar6.end || bar6.end>f.cursor || f.size>28)return;
    U source=bar6.tone->base+n;
    if(source>=sizeof(characters)/sizeof(characters[0]))return;
    char16_t next[29]={};
    U len=0;
    for(U i=0;i<bar6.begin;++i)next[len++]=f.text[i];
    next[len++]=characters[source];
    for(U i=bar6.end;i<f.size;++i)next[len++]=f.text[i];
    U pos=f.cursor-(f.size-len);
    auto* last=bar6.tone;
    bool final=bar6.end==f.cursor;
    drop6();choice={};
    f.replace(next,len,pos);
    if(f.inspect(f.game) && final && f.size==len && f.cursor==pos && f.text[pos-1]==characters[source])
        choice={f.editor,last,n,len,pos};
}
static U decimal6(char16_t* s,U n){
    U p=0;
    if(n>=10)s[p++]=char16_t(u'0'+n/10);
    s[p++]=char16_t(u'0'+n%10);
    return p;
}
static bool layout6(B* p,B* m,U n){
    // Only the native copy-to-label routine runs during this interval.
    // Save just the prefixes replaced below. The layout calls 0x2D190C,
    // 0x665E58 and 0x20D1C8 which copy UTF-16 strings into owned nodes.
    // No pointer to a stack string is retained by a native control.
    constexpr U base=0x69674,tot=0x69bb4,first=0x69bb8,vis=0x69bbc;
    U all=get<U>(m,tot),offset=get<U>(m,first),shown=get<U>(m,vis);
    if(shown>12 || !n || n>per6 || get<U>(p,0x590)!=208)return false;
    char16_t items[per6+1][6]{},backup[per6+1][6];
    U slots=n,begin=bar6.tone->base+bar6.page*per6;
    if(begin+n>sizeof(characters)/sizeof(characters[0]))return false;
    for(U i=0;i<n;++i)items[i][0]=characters[begin+i];
    using Width=float(*)(B*,const char16_t*);
    Width measure=reinterpret_cast<Width>(0xce050cu);
    float advance=0;
    for(U i=0;i<n;++i){
        float w=measure(p+0x560,items[i]);
        if(!(w>0.f && w<=24.f))return false;
        advance+=w+8.f;
    }
    if(advance-8.f>208.f)return false;
    const U pages=pages6();
    if(pages>1 && pages<100){
        U at=decimal6(items[n],bar6.page+1);
        items[n][at++]=u'/';
        decimal6(items[n]+at,pages);
        float w=measure(p+0x560,items[n]);
        if(w>0.f && advance+w<=208.f)++slots;
    }
    for(U i=0;i<slots;++i){
        B* dest=m+base+i*0x70;
        __builtin_memcpy(backup[i],dest,sizeof(items[i]));
        __builtin_memcpy(dest,items[i],sizeof(items[i]));
    }
    get<U>(m,tot)=slots;get<U>(m,first)=0;get<U>(m,vis)=slots;
    reinterpret_cast<void(*)(B*)>(0x41ad04u)(p);
    get<U>(m,tot)=all;get<U>(m,first)=offset;get<U>(m,vis)=shown;
    for(U i=0;i<slots;++i)__builtin_memcpy(m+base+i*0x70,backup[i],sizeof(items[i]));
    // Use the actual live label positions and widths rather than the
    // emulator window, DPI or a fixed pitch for pointer selection.
    for(U i=0;i<n;++i){
        auto* face=pane6(get<B*>(p,0x530+i*4));
        if(!face)return false;
        float x=160.f-get<float>(face,0x18),half=get<float>(face,0x30)*0.5f;
        if(!(half>0.f && half<=12.f && x>=53.f && x<=263.f))return false;
        bar6.left[i]=short(x-half-3.5f);bar6.right[i]=short(x+half+3.5f);
    }
    return true;
}
// The stock panel owns visibility, layout, text copies and selection ink.
// Replace its row only after its stock delayed redraw has had its turn.
extern "C" __attribute__((noinline)) U HanPanel6(B* p,U native){
    if(!panelReady6 || !live6(p) || get<U>(p,0)!=0xe43dd4u)return native;
    B* k=*reinterpret_cast<B**>(0x102e8dc);
    if(!live6(k) || get<U>(k,0)!=0xe423ccu)return native;
    B* m=get<B*>(k,0x51c);
    if(!live6(m) || get<U>(m,0)!=0xe5bb1cu)return native;
    if(bar6.panel!=p){bar6.drawn=false;bar6.panel=p;bar6.painted=0;}
    B* e=get<B*>(k,0x518);
    U n=shown6();
    bool eligible=!bar6.disabled && bar6.valid && n && k==bar6.keyboard &&
        e==bar6.editor && m==bar6.manager && get<U>(k,0x520)==1 &&
        get<U>(k,0x524)==~0u && k[0x498] && !e[0x2c] &&
        get<U>(e,8)==bar6.size && get<U>(e,0x14)==bar6.cursor &&
        get<char16_t*>(e,0x10)==get<char16_t*>(k,0x480);
    if(eligible){
        auto* text=get<char16_t*>(e,0x10);
        if(!text)eligible=false;
        else for(U j=0;j<bar6.size;++j)if(bar6.text[j]!=text[j]){eligible=false;break;}
    }
    if(eligible && (!showing6() || p[0x4fc])){
        bar6.drawn=true;
        eligible=layout6(p,m,n);
        if(eligible){bar6.visible=n;bar6.painted=bar6.version;}
        else{bar6.disabled=true;drop6();}
    }
    if(!eligible){
        if(bar6.drawn && get<U>(m,0x69bbc)<=12){
            reinterpret_cast<void(*)(B*)>(0x41ad04u)(p);
        }
        bar6.drawn=false;bar6.painted=0;
        return native;
    }
    return bar6.focus && bar6.index<n ? bar6.index : ~0u;
}

static void forget6(){
    ks6={};
    bar6={};
}
static void prepare6(Field& f,U buttons,bool chordHeld){
    if(!padReady6)return;
    B* list=get<B*>(f.keyboard,0x508);
    if(!live6(list) || get<U>(f.keyboard,0)!=0xe423ccu){
        forget6();return;
    }
    if(ks6.editor!=f.editor || ks6.keyboard!=f.keyboard || ks6.buttons!=list){
        forget6();
        ks6.editor=f.editor;ks6.keyboard=f.keyboard;ks6.buttons=list;
        ks6.previous=buttons;ks6.first=true;
    }
    ks6.staged=true;ks6.mask=buttons;
    ks6.shortcut=chordHeld || (buttons&4);
    if(ks6.shortcut){
        bar6.shoulder=0;bar6.commit=0;
        drop6();
    }else if(!bar6.disabled){
        apply6(f);
        phrase6(f);
    }
}
static void eat6(B* pad,U mask){
    for(U i=0x10;i<=0x14;i+=2)get<unsigned short>(pad,i)&=static_cast<unsigned short>(~mask);
}
static U stripHit6(B* pad){
    float x=get<float>(pad,0x20),y=get<float>(pad,0x24);
    if(!(x>=53.f && x<=319.f && y>=58.f && y<=77.f))return ~0u;
    if(x>=262.f)return x<290.f?per6+1:per6+2;
    for(U i=0;i<bar6.visible;++i)if(x>=bar6.left[i] && x<=bar6.right[i])return i+1;
    return 0;
}
static bool stripTouch6(B* pad){
    if(!showing6() || !pad[0x1c] || pad[0x1d])return false;
    U touch=stripHit6(pad);
    if(touch==~0u)return false;
    bar6.touchCell=touch;bar6.touchVersion=bar6.version;
    if(touch && touch<=bar6.visible){bar6.index=touch-1;bar6.focus=true;}
    return true;
}
static void release6(B* pad){
    U i=bar6.touchCell;
    if(!i)return;
    if(!showing6() || bar6.touchVersion!=bar6.version ||
       (pad[0x1c] && stripHit6(pad)!=i)){
        bar6.touchCell=0;bar6.focus=false;return;
    }
    if(pad[0x1c])return;
    if(i<=bar6.visible)request6(i-1);
    else if(i==per6+1 || i==per6+2)turn6(i==per6+1);
    bar6.touchCell=0;
}
static bool stripPad6(U now,U edge,U arrow){
    if(!bar6.tone || !bar6.drawn){bar6.shoulder=0;return false;}
    U shoulder=now&0x300u;
    if(shoulder){
        if(shoulder==0x300 || (now&~0x300u) || (bar6.shoulder && shoulder!=bar6.shoulder))
            bar6.shoulder=~0u;
        else if(edge&shoulder)bar6.shoulder=shoulder;
        return true;
    }
    if(bar6.shoulder){
        U old=bar6.shoulder;bar6.shoulder=0;
        if(old!=~0u){turn6(old==0x200u);return true;}
    }
    if(!showing6())return bar6.focus;
    if(edge&0x400){
        bar6.focus=!bar6.focus;
        return true;
    }
    if(!ks6.controller && (arrow || (edge&1u)))bar6.focus=true;
    if(!bar6.focus)return false;
    if((edge&2u) || arrow==0x80u){bar6.focus=false;return true;}
    if(arrow==0x10u)bar6.index=bar6.index+1==bar6.visible?0:bar6.index+1;
    if(arrow==0x20u)bar6.index=bar6.index?bar6.index-1:bar6.visible-1;
    if(edge&1u)request6(bar6.index);
    return true;
}
extern "C" __attribute__((noinline)) void KeyPad6(B* k){
    if(!padReady6 || !ks6.staged || k!=ks6.keyboard)return;
    ks6.staged=false;
    auto* pad=get<B*>(k,0x504);
    auto* list=get<B*>(k,0x508);
    if(!live6(pad) || get<U>(pad,0)!=0xe5b99cu || list!=ks6.buttons ||
       get<B*>(k,0x518)!=ks6.editor || get<U>(k,0x520)!=1 ||
       get<U>(k,0x524)!=~0u){forget6();return;}
    U now=ks6.mask,prior=ks6.previous,edge=now&~prior;
    ks6.previous=now;
    bool pulse=ks6.pulse!=0;
    ks6.pulse=0;
    if(ks6.first){
        if(now || pad[0x1c] || pad[0x1d]){eat6(pad,0xfff);return;}
        ks6.first=false;
    }
    if(ks6.shortcut){
        ks6.held=0;ks6.age=0;
        eat6(pad,0xfff);
        return;
    }
    // The local native touch record latches the last frame. If we own a
    // strip tap, consume its full lifetime, including drag off and release.
    if(ks6.swallow){
        release6(pad);
        if(!pad[0x1c])ks6.swallow=false;
        pad[0x1c]=pad[0x1d]=0;
        eat6(pad,0xfff);
        return;
    }
    if(pad[0x1c] || (pad[0x1d] && !pulse)){
        if(ks6.target && gather6(list,false))select6(nullptr);
        ks6.bookmark=nullptr;
        ks6.controller=false;ks6.held=0;ks6.age=0;
        bar6.focus=false;bar6.shoulder=0;
        if(stripTouch6(pad)){
            ks6.swallow=true;
            pad[0x1c]=pad[0x1d]=0;
        }
        return;
    }
    U arrow=repeat6(now,edge);
    if(get<U>(k,0x52c)&0x107u){
        if(ks6.controller)eat6(pad,0xfff);
        return;
    }
    if(bar6.tone && bar6.drawn)eat6(pad,0x300);
    if(stripPad6(now,edge,arrow)){
        if(ks6.target && gather6(list,false))select6(nullptr);
        eat6(pad,0xfff);return;
    }
    if(!(ks6.controller || arrow || (edge&0xc00u)))return;
    bool scan=arrow || (edge&0xc0bu) || !ks6.target || get<B*>(list,0x10)!=ks6.head;
    if(!gather6(list,scan) || !ks6.count){
        ks6.controller=false;ks6.target=nullptr;return;
    }
    auto* key=current6();
    if(!key)return;
    bool moving=ks6.target!=nullptr;
    ks6.controller=true;
    eat6(pad,0xfff);
    if(arrow && moving){
        if(arrow==0x40 && showing6() && key->y<=102){
            select6(nullptr);bar6.focus=true;return;
        }
        key=walk6(key,arrow);
    }
    select6(key);
    if(pulse)return;
    Key6* action=nullptr;
    if(edge&2u){
        bool any=get<U>(ks6.editor,8)!=0;
        action=find6(any?"G_key_Bsp":"G_btn_00");
        if(any && !action)action=find6("G_keyUSEU_Bsp");
    }else if(edge&8u){
        action=find6("G_btn_02");
        if(!action)action=find6("G_btn_01");
    }else if(edge&0x800u){
        action=find6("G_ktpMode_00");
    }else if(edge&1u)action=key;
    if(action)tap6(pad,action);
}

static B* activeEditor;
static U chord;
static bool writing;
static void clear(){forget6();activeEditor=nullptr;chord=0;choice={};}
extern "C" __attribute__((noinline)) void EditPoll5(B* game){
    if(writing)return;
    U pad=InputButtons5()&0xfffu;
    if(!padReady6 && !pad && !chord && !activeEditor)return;
    Field f;
    if(!f.inspect(game)){clear();return;}
    if(activeEditor!=f.editor){clear();activeEditor=f.editor;}
    if(choice.tone && !choice.same(f))choice={};
    prepare6(f,pad,chord!=0);
    // L+R+SELECT always belongs to diagnostics. Ignore mixed gameplay
    // presses until the SELECT key has been released.
    if(pad&4){
        if((pad&0x300)==0x300 || (pad&~0x304u)){chord=~0u;return;}
        if(chord!=~0u)chord|=pad;
        return;
    }
    U request=chord;
    chord=0;
    if(!request || request==~0u || pad&~0x300u)return;
    char16_t next[29]{};
    U n=0,pos=0;bool ok=false;
    writing=true;
    if(request==4){
        choice={};
        ok=EditDesktop5(&f,next,&n);
        pos=n;
    }
    else if((request==0x104 || request==0x204) && StartMenuLocale()==2)
        ok=EditSyllable5(&f,request==0x204,next,&n,&pos);
    if(ok)f.replace(next,n,pos);
    writing=false;
}
}

static void InstallFitting(){
    using CTRPluginFramework::Hook;
    static Hook outfit,color;
    if(!outfitKeyboardReady && SharedAdapter::NativeWord(0x2ae01c,0xe92d5ff0) &&
        SharedAdapter::NativeWord(0x2ae274,0xe1a01002) &&
        SharedAdapter::NativeWord(0x2ae17c,0xe92d4070) &&
        SharedAdapter::NativeWord(0x2a8a68,0xe2800b0b) &&
        SharedAdapter::NativeWord(0x2ae694,0xe59f1028) &&
        SharedAdapter::NativeWord(0x2ae7d8,0xe92d07f0))outfitKeyboardReady=1;
    static CTRPluginFramework::Hook edit;
    static bool installed=false;
    if(!installed && outfitKeyboardReady &&
        SharedAdapter::NativeWord(0x6501d4,0xe92d41f0) &&
        SharedAdapter::NativeWord(0x64fc70,0xe92d41f0) &&
        SharedAdapter::NativeWord(0x55ba48,0xe92d47f0) &&
        SharedAdapter::NativeWord(0x55b180,0xe92d5fff) &&
        SharedAdapter::NativeWord(0x10ab9c,0xe92d4fff) &&
        SharedAdapter::NativeWord(0x2ae184,0xe2845b0b) &&
        SharedAdapter::AttachReplay(edit,0x2ae180,0xe1a04000,reinterpret_cast<unsigned>(EditPollHook5)))installed=true;
    static CTRPluginFramework::Hook key6_0;
    if(installed && !FieldInput5::padReady6 &&
        SharedAdapter::NativeWord(0x3a1e58,0x1b0abafb) &&
        SharedAdapter::NativeWord(0x3a1e60,0xe3500000) &&
        SharedAdapter::NativeWord(0x3a1e6c,0xeb0b01f5) &&
        SharedAdapter::NativeWord(0x650aa0,0xe1c301b0) &&
        SharedAdapter::NativeWord(0x650b48,0xedc30a08) &&
        SharedAdapter::NativeWord(0x662648,0xe92d41f0) &&
        SharedAdapter::NativeWord(0x655c24,0xe92d4070) &&
        SharedAdapter::NativeWord(0x655c74,0xe2440004) &&
        SharedAdapter::NativeWord(0x651124,0xeb0012be) &&
        SharedAdapter::NativeWord(0x665e58,0xe92d4070) &&
        SharedAdapter::AttachReplay(key6_0,0x3a1e5c,0xe5940508,reinterpret_cast<unsigned>(FieldInput5::KeyPadHook6)))
        FieldInput5::padReady6=true;
    static CTRPluginFramework::Hook key6_1;
    if(FieldInput5::padReady6 && !FieldInput5::panelReady6 &&
        SharedAdapter::NativeWord(0x41b87c,0xe92d4ff3) &&
        SharedAdapter::NativeWord(0x41b92c,0xebfffcf4) &&
        SharedAdapter::NativeWord(0x41b954,0xe2841b01) &&
        SharedAdapter::NativeWord(0x41b98c,0xe1500005) &&
        SharedAdapter::NativeWord(0x41ad04,0xe92d4ff0) &&
        SharedAdapter::NativeWord(0x41ad84,0xeb2318bc) &&
        SharedAdapter::NativeWord(0x41adb4,0xeb2315d4) &&
        SharedAdapter::NativeWord(0x41b320,0xebfad979) &&
        SharedAdapter::NativeWord(0x2d194c,0xea0e5141) &&
        SharedAdapter::NativeWord(0xce050c,0xe92d40f0) &&
        SharedAdapter::NativeWord(0x20d1c8,0xe92d41f0) &&
        SharedAdapter::AttachReplay(key6_1,0x41b950,0xe284bb01,reinterpret_cast<unsigned>(FieldInput5::HanPanelHook6)))
        FieldInput5::panelReady6=true;

    if(!fittingReady && SharedAdapter::NativeWord(0xa5d2fc,0xe2814a01) &&
        SharedAdapter::NativeWord(0xa3ef64,0xe92d5ff0) &&
        SharedAdapter::NativeWord(0xa74c50,0xe92d4ff7) &&
        SharedAdapter::NativeWord(0x588508,0xe92d41f0) &&
        SharedAdapter::NativeWord(0x581868,0xe92d4070) &&
        SharedAdapter::NativeWord(0xa54b6c,0xe92d47f0) &&
        SharedAdapter::NativeWord(0x5802e8,0xe92d4070) &&
        SharedAdapter::NativeWord(0x588e74,0xe1a0cfc1) &&
        SharedAdapter::NativeWord(0x580920,0xe92d4030) &&
        SharedAdapter::NativeWord(0x58801c,0xe92d4fff) &&
        SharedAdapter::NativeWord(0xcdaef8,0xe2800c03) &&
        SharedAdapter::NativeWord(0xcdaeec,0xe2800c03) &&
        SharedAdapter::NativeWord(0x580a04,0xe2802e32) &&
        SharedAdapter::NativeWord(0x575ffc,0xe5d00000) &&
        SharedAdapter::NativeWord(0xa07880,0xe92d4070) &&
        SharedAdapter::NativeWord(0xa822dc,0xe92d4070) &&
        SharedAdapter::NativeWord(0x581860,0xe5900018) &&
        SharedAdapter::NativeWord(0x581858,0xe5900014) &&
        SharedAdapter::NativeWord(0x580bb0,0xe2802fce) &&
        SharedAdapter::NativeWord(0xa3ad1c,0xe92d4070) &&
        SharedAdapter::NativeWord(0x5760e8,0xe92d4010) &&
        SharedAdapter::NativeWord(0x57613c,0xe5d02000) &&
        SharedAdapter::NativeWord(0x588fa4,0xe92d4ff0) &&
        SharedAdapter::NativeWord(0x588904,0xe92d4ff0) &&
        SharedAdapter::NativeWord(0x99ce78,0xe2800b25) &&
        SharedAdapter::NativeWord(0xa8f328,0xe2800b25) &&
        SharedAdapter::NativeWord(0x9959ec,0xe2800b25) &&
        SharedAdapter::NativeWord(0x30d544,0xe5902088) &&
        SharedAdapter::NativeWord(0xa4ff9c,0xe92d43f0) &&
        SharedAdapter::NativeWord(0xa64828,0xe3520000) &&
        SharedAdapter::NativeWord(0x29cc14,0xe3500014) &&
        SharedAdapter::NativeWord(0xdc5420,0xe3510000) &&
        SharedAdapter::AttachReplay(outfit,0xa5d2f8,0xe92d47f0,reinterpret_cast<unsigned>(FittingHook)))
        fittingReady=1;
    if(!paintReady && SharedAdapter::NativeWord(0x9e0ab4,0xe24dd034) &&
        SharedAdapter::NativeWord(0xa810c8,0xe92d47f0) &&
        SharedAdapter::NativeWord(0xa81264,0xe92d4ff3) &&
        SharedAdapter::NativeWord(0xa7b87c,0xe92d4ff8) &&
        SharedAdapter::NativeWord(0xa76b18,0xe92d4070) &&
        SharedAdapter::NativeWord(0xa822dc,0xe92d4070) &&
        SharedAdapter::NativeWord(0xa4eff4,0xe2800b25) &&
        SharedAdapter::NativeWord(0x22b234,0xeb0305ca) &&
        SharedAdapter::AttachReplay(color,0x9e0ab0,0xe92d4fff,reinterpret_cast<unsigned>(OutfitInkHook)))
        paintReady=1;
}
static void InstallCabinet() {
    InstallFitting();
    using CTRPluginFramework::Hook;
    static Hook hooks[3];
    struct Action { unsigned at,previous; void (*fn)(); };
    const Action actions[] = {
        {0xa6f6a0,0xeb0654ef,OutfitWriteHook},
        {0xa6f0a8,0xeb064b97,OutfitClearHook},
        {0xa6fd6c,0xeb064d9a,OutfitMoveHook},

    };
/* @Q22:activate.inc@ */
    if (cabinetReady) return;
    bool good=true;
    for (unsigned k=0;k<3;++k) {
        const auto& a=actions[k];
        if (!SharedAdapter::NativeWord(a.at-4,a.previous) ||
            !SharedAdapter::NativeWord(a.at+4,0xe2840018) ||
            !SharedAdapter::AttachReplay(hooks[k],a.at,0xe5943040,reinterpret_cast<unsigned>(a.fn))) good=false;
    }
    if (good && SharedAdapter::NativeWord(0xc02ee0,0xe92d47f0) &&
        SharedAdapter::NativeWord(0xa7589c-4,0xeb063590)) cabinetReady=1;
}
