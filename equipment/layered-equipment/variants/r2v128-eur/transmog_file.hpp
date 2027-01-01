#pragma once
#include <CTRPluginFramework.hpp>

// The only SD boundary. Keep the original save archive and QoL preferences separate.
// Result 1 is a complete transfer, 0 means an absent file, -1 is an I/O failure.
extern "C" __attribute__((noinline)) int TransmogFile(unsigned slot, unsigned bank,
                                                       void* bytes, unsigned size, bool write) {
    using CTRPluginFramework::File;
    constexpr const char* paths[] = {
        "/luma/plugins/0004000000126100/MH4U-transmog-1.bin",
        "/luma/plugins/0004000000126100/MH4U-transmog-2.bin",
        "/luma/plugins/0004000000126100/MH4U-transmog-3.bin",
        "/luma/plugins/0004000000126100/MH4U-transmog-v2-1.bin",
        "/luma/plugins/0004000000126100/MH4U-transmog-v2-2.bin",
        "/luma/plugins/0004000000126100/MH4U-transmog-v2-3.bin",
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
        "/luma/plugins/0004000000126100/MH4U-outfits-1.bin",
        "/luma/plugins/0004000000126100/MH4U-outfits-2.bin",
        "/luma/plugins/0004000000126100/MH4U-outfits-3.bin",
/* @Q22:journal_paths.inc@ */
        "/luma/plugins/0004000000126100/MH4U-outfits-v2-1.bin",
        "/luma/plugins/0004000000126100/MH4U-outfits-v2-2.bin",
        "/luma/plugins/0004000000126100/MH4U-outfits-v2-3.bin",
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
        if(!g || g!=*reinterpret_cast<B**>(0xfb6b7c))return false;
        auto* k=*reinterpret_cast<B**>(0x104deb4);
        if(!k || get<B*>(g,0x2fbc)!=k || !g[0x2fbc+4] ||
           get<B*>(k,0x14)!=g+0x3004 || get<U>(k,0x520)!=1 ||
           get<U>(k,0x524)!=~0u || get<U>(k,0x28) || get<U>(k,0x2c))return false;
        auto* e=get<B*>(k,0x518);
        if(!e || !get<B*>(e,4))return false;
        auto* lines=get<B*>(e,4);
        if(!get<B*>(lines,0x10) || !get<B*>(lines,0x24))return false;
        auto* buf=get<char16_t*>(e,0x10);
        const U max=get<U>(g,0x2fbc+8),n=get<U>(e,8),at=get<U>(e,0x14),type=get<U>(k,0x1c);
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
        // These are the native setter and cursor calls paired at 0x400424.
        reinterpret_cast<void(*)(B*,const char16_t*,U)>(0x666db4)(editor,s,n);
        reinterpret_cast<void(*)(B*,U,U,U)>(0x666850)(editor,at,1,1);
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
    const char16_t* hint=f->kind==2?u"Digits only. Cancel keeps the current text.":u"Keyboard / IME. Confirm the result in the game.";
    for(U i=0;hint[i] && i<64;++i)c.hint_text[i]=hint[i];
    using Prepare=int(*)(U);
    using Start=int(*)(U,void*,U,U);
    using Wait=U(*)(U*,void*,U,U*,U,unsigned long long);
    U reply=0,returned=0;
    bool ok=false;
    if(reinterpret_cast<Prepare>(0x56f340)(0x401)>=0 &&
       reinterpret_cast<Start>(0x56ea78)(0x401,&c,sizeof(c),handle)>=0){
        reinterpret_cast<Wait>(0x10ab9c)(&reply,&c,sizeof(c),&returned,0,
            *reinterpret_cast<volatile unsigned long long*>(0x1057558));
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
    if(!live6(node) || get<U>(node,0)!=0xe7cf70u)return nullptr;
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
    B* group=reinterpret_cast<Find>(0x66c854)(root+0x2a0,button+0x20);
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

static void forget6(){
    ks6={};
}
static void prepare6(Field& f,U buttons,bool chordHeld){
    if(!padReady6)return;
    B* list=get<B*>(f.keyboard,0x508);
    if(!live6(list) || get<U>(f.keyboard,0)!=0xe62450u){
        forget6();return;
    }
    if(ks6.editor!=f.editor || ks6.keyboard!=f.keyboard || ks6.buttons!=list){
        forget6();
        ks6.editor=f.editor;ks6.keyboard=f.keyboard;ks6.buttons=list;
        ks6.previous=buttons;ks6.first=true;
    }
    ks6.staged=true;ks6.mask=buttons;
    ks6.shortcut=chordHeld || (buttons&4);
}
static void eat6(B* pad,U mask){
    for(U i=0x10;i<=0x14;i+=2)get<unsigned short>(pad,i)&=static_cast<unsigned short>(~mask);
}
extern "C" __attribute__((noinline)) void KeyPad6(B* k){
    if(!padReady6 || !ks6.staged || k!=ks6.keyboard)return;
    ks6.staged=false;
    auto* pad=get<B*>(k,0x504);
    auto* list=get<B*>(k,0x508);
    if(!live6(pad) || get<U>(pad,0)!=0xe7c360u || list!=ks6.buttons ||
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
        if(!pad[0x1c])ks6.swallow=false;
        pad[0x1c]=pad[0x1d]=0;
        eat6(pad,0xfff);
        return;
    }
    if(pad[0x1c] || (pad[0x1d] && !pulse)){
        if(ks6.target && gather6(list,false))select6(nullptr);
        ks6.bookmark=nullptr;
        ks6.controller=false;ks6.held=0;ks6.age=0;
        return;
    }
    U arrow=repeat6(now,edge);
    if(get<U>(k,0x52c)&0x107u){
        if(ks6.controller)eat6(pad,0xfff);
        return;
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
static void clear(){forget6();activeEditor=nullptr;chord=0;}
extern "C" __attribute__((noinline)) void EditPoll5(B* game){
    if(writing)return;
    U pad=InputButtons5()&0xfffu;
    if(!padReady6 && !pad && !chord && !activeEditor)return;
    Field f;
    if(!f.inspect(game)){clear();return;}
    if(activeEditor!=f.editor){clear();activeEditor=f.editor;}
    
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
        
        ok=EditDesktop5(&f,next,&n);
        pos=n;
    }
    
    if(ok)f.replace(next,n,pos);
    writing=false;
}
}

static void InstallFitting(){
    using CTRPluginFramework::Hook;
    static Hook outfit,color;
    if(!outfitKeyboardReady && SharedAdapter::NativeWord(0x2b5788,0xe92d5ff0) &&
        SharedAdapter::NativeWord(0x2b59dc,0xe1a01002) &&
        SharedAdapter::NativeWord(0x2b58e8,0xe92d4070) &&
        SharedAdapter::NativeWord(0x2afc2c,0xe2800b0b) &&
        SharedAdapter::NativeWord(0x2b5df8,0xe59f1024) &&
        SharedAdapter::NativeWord(0x2b5f48,0xe92d07f0))outfitKeyboardReady=1;
    static CTRPluginFramework::Hook edit;
    static bool installed=false;
    if(!installed && outfitKeyboardReady &&
        SharedAdapter::NativeWord(0x666db4,0xe92d41f0) &&
        SharedAdapter::NativeWord(0x666850,0xe92d41f0) &&
        SharedAdapter::NativeWord(0x56f340,0xe92d47f0) &&
        SharedAdapter::NativeWord(0x56ea78,0xe92d5fff) &&
        SharedAdapter::NativeWord(0x10ab9c,0xe92d4fff) &&
        SharedAdapter::NativeWord(0x2b58f0,0xe2845dbf) &&
        SharedAdapter::AttachReplay(edit,0x2b58ec,0xe1a04000,reinterpret_cast<unsigned>(EditPollHook5)))installed=true;
    static CTRPluginFramework::Hook key6_0;
    if(installed && !FieldInput5::padReady6 &&
        SharedAdapter::NativeWord(0x3ae414,0x1b0ae484) &&
        SharedAdapter::NativeWord(0x3ae41c,0xe3500000) &&
        SharedAdapter::NativeWord(0x3ae428,0xeb0b2b1b) &&
        SharedAdapter::NativeWord(0x667680,0xe1c301b0) &&
        SharedAdapter::NativeWord(0x667728,0xedc30a08) &&
        SharedAdapter::NativeWord(0x67909c,0xe92d41f0) &&
        SharedAdapter::NativeWord(0x66c854,0xe92d4070) &&
        SharedAdapter::NativeWord(0x66c8a4,0xe2440004) &&
        SharedAdapter::NativeWord(0x667d2c,0xeb0012c8) &&
        SharedAdapter::NativeWord(0x67c8ac,0xe92d4070) &&
        SharedAdapter::AttachReplay(key6_0,0x3ae418,0xe5940508,reinterpret_cast<unsigned>(FieldInput5::KeyPadHook6)))
        FieldInput5::padReady6=true;

    if(!fittingReady && SharedAdapter::NativeWord(0xa741a0,0xe2814a01) &&
        SharedAdapter::NativeWord(0xa55d78,0xe92d5ff0) &&
        SharedAdapter::NativeWord(0xa8bb9c,0xe92d4ff7) &&
        SharedAdapter::NativeWord(0x59c2b8,0xe92d41f0) &&
        SharedAdapter::NativeWord(0x595618,0xe92d4070) &&
        SharedAdapter::NativeWord(0xa6ba2c,0xe92d47f0) &&
        SharedAdapter::NativeWord(0x593fc0,0xe92d4070) &&
        SharedAdapter::NativeWord(0x59cc24,0xe1a0cfc1) &&
        SharedAdapter::NativeWord(0x5945f8,0xe92d4030) &&
        SharedAdapter::NativeWord(0x59bdcc,0xe92d4fff) &&
        SharedAdapter::NativeWord(0xcf7fd0,0xe2800c03) &&
        SharedAdapter::NativeWord(0xcf7fc4,0xe2800c03) &&
        SharedAdapter::NativeWord(0x5946dc,0xe2802e32) &&
        SharedAdapter::NativeWord(0x589e2c,0xe5d00000) &&
        SharedAdapter::NativeWord(0xa1e654,0xe92d4070) &&
        SharedAdapter::NativeWord(0xa99430,0xe92d4070) &&
        SharedAdapter::NativeWord(0x595610,0xe5900018) &&
        SharedAdapter::NativeWord(0x595608,0xe5900014) &&
        SharedAdapter::NativeWord(0x594888,0xe2802fce) &&
        SharedAdapter::NativeWord(0xa51a24,0xe92d4070) &&
        SharedAdapter::NativeWord(0x589f18,0xe92d4010) &&
        SharedAdapter::NativeWord(0x589f6c,0xe5d02000) &&
        SharedAdapter::NativeWord(0x59cd54,0xe92d4ff0) &&
        SharedAdapter::NativeWord(0x59c6b4,0xe92d4ff0) &&
        SharedAdapter::NativeWord(0x9b3830,0xe2800b25) &&
        SharedAdapter::NativeWord(0xaa6480,0xe2800b25) &&
        SharedAdapter::NativeWord(0x9ac3a4,0xe2800b25) &&
        SharedAdapter::NativeWord(0x31294c,0xe5902088) &&
        SharedAdapter::NativeWord(0xa66e60,0xe92d43f0) &&
        SharedAdapter::NativeWord(0xa7b74c,0xe3520000) &&
        SharedAdapter::NativeWord(0x2a3ad8,0xe3500014) &&
        SharedAdapter::NativeWord(0xde3ed0,0xe3510000) &&
        SharedAdapter::AttachReplay(outfit,0xa7419c,0xe92d47f0,reinterpret_cast<unsigned>(FittingHook)))
        fittingReady=1;
    if(!paintReady && SharedAdapter::NativeWord(0x9f7764,0xe24dd034) &&
        SharedAdapter::NativeWord(0xa98220,0xe92d47f0) &&
        SharedAdapter::NativeWord(0xa983bc,0xe92d4ff3) &&
        SharedAdapter::NativeWord(0xa929e4,0xe92d4ff8) &&
        SharedAdapter::NativeWord(0xa8dc7c,0xe92d4070) &&
        SharedAdapter::NativeWord(0xa99430,0xe92d4070) &&
        SharedAdapter::NativeWord(0xa65eb8,0xe2800b25) &&
        SharedAdapter::NativeWord(0x22c338,0xeb03150a) &&
        SharedAdapter::AttachReplay(color,0x9f7760,0xe92d4fff,reinterpret_cast<unsigned>(OutfitInkHook)))
        paintReady=1;
}
static void InstallCabinet() {
    InstallFitting();
    using CTRPluginFramework::Hook;
    static Hook hooks[3];
    struct Action { unsigned at,previous; void (*fn)(); };
    const Action actions[] = {
        {0xa86604,0xeb0664b6,OutfitWriteHook},
        {0xa8600c,0xeb065ac9,OutfitClearHook},
        {0xa86cd0,0xeb065d43,OutfitMoveHook},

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
    if (good && SharedAdapter::NativeWord(0xc1dce8,0xe92d47f0) &&
        SharedAdapter::NativeWord(0xa8ca00-4,0xeb0644b9)) cabinetReady=1;
}
