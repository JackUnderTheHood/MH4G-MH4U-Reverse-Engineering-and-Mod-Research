#include "stock_exact.inc"
// Main command validation remains local to this invocation. Capture signatures
// only decide whether to save an additional raw excerpt, never admission.
struct ResolveProbe {
    const u32* list;
    const u32* end;
    const u32* tail;
    D1::Pass* pass;
    u32 ordinal;
    bool Finish(u32 reason,u32 at=0,u32 value=0,u32 wanted=0) const {
        if (pass && pass->id) {
            const u32 words=end-list,span=tail?u32(end-tail):0;
            const u32 key[3]={reason,at,span};
            static u32 seen[8][3],count,session;
            if (session!=D1::run) {session=D1::run;count=0;}
            u32 raw=0;
            if (count<8) {
                unsigned i=0;
                while (i<count && std::memcmp(seen[i],key,sizeof(key))) ++i;
                if (i==count) {
                    std::memcpy(seen[count++],key,sizeof(key));
                    raw=words>256?256:(words&~7u);
                }
            }
            D1::Log(15,pass->id,pass->stamp,reinterpret_cast<u32>(list),words,ordinal,span,
                    reason,at,value,wanted,raw);
            for (u32 left=raw;left;left-=8) {
                const u32* w=end-left;
                D1::Log(16,pass->id,pass->stamp,words-left,w[0],w[1],w[2],w[3],w[4],w[5],w[6],w[7]);
            }
        }
        return !reason;
    }
};

// Keep the complete instruction, material, surface and loader checks. D62724
// can emit an alignment write to 25E:8 before its two flushes and terminal.
__attribute__((noinline,noclone,optimize("O2"))) bool MatchTail(const u32* p,unsigned words,u32 surface,u32 clear,
                                                            Tail& out,D1::Pass* trace=nullptr,u32 ordinal=0) {
    const u32* end=p+words;
    ResolveProbe probe{p,end,nullptr,trace,ordinal};
    const u32*& tail=probe.tail;
    u32 base=0,color=0,dimensions=0,width=0,height=0,origin=~0u,scissor=~0u,left=~0u,right=~0u;
    bool format=false;
    while (p<end) {
        p=unified_skip_plain(p,end);
        if (p==end) break;
        if (end-p<2) return probe.Finish(1,p-probe.list);
        const u32 header=p[1],reg=header&65535,mask=(header>>16)&15,extra=(header>>20)&255;
        if (reg>=0x300 || (header&0x70000000)) return probe.Finish(2,p-probe.list,header);

        const unsigned count=2+extra+(extra&1),last=reg+((header>>31)?extra:0);
        if (count>unsigned(end-p) || last>=0x300 || (reg<=0x23d && last>=0x23c))
            return probe.Finish(3,p-probe.list,header,end-p);
        if (!mask || reg>0x244 || (reg>0x68 && last<0x11d) ||
            (reg>0x11e && last<0x200) || (reg>0x226 && last<0x244)) {p+=count;continue;}
        ObserveLoaders(p,reg,last,mask,clear);
        // A scalar or FIFO packet touches one register, with the last
        // parameter winning. Loader observation above is still mandatory.
        if (reg==last) {
            const u32 v=mask==15 ? p[extra?extra+1:0] : ~0u;
            switch (reg) {
            case 0x11d:color=v;break; case 0x11e:dimensions=v;break;
            case 0x41:width=v;break; case 0x43:height=v;break;
            case 0x65:scissor=v;break; case 0x68:origin=v;break;
            case 0x66:left=v;break; case 0x67:right=v;break;
            case 0x200:base=v;break; case 0x244:tail=p;break;
            default:if(reg>=0x201 && reg<=0x205 && (reg!=0x202 || mask!=12)) format=false;
            }
            p+=count; continue;
        }
        auto field=[&](u32 i,u32& v){
            if (i>=reg && i<=last) v=mask!=15?~0u:LastParameter(p,reg,last,i);
        };
        field(0x11d,color); field(0x11e,dimensions); field(0x41,width); field(0x43,height);
        field(0x65,scissor); field(0x68,origin); field(0x66,left); field(0x67,right);
        field(0x200,base);
        if (mask && reg<=0x205 && last>=0x201) {
            if (reg==0x200 && last>=0x205 && mask==15)
                format=p[2]==15 && p[4]==0 && p[5]==0 && p[6]==0x10100000;
            else if (reg!=0x202 || mask!=12) format=false;
        }
        if (reg==0x244 && mask) tail=p;
        p+=count;
    }
    if (clear!=0x7ff) return probe.Finish(4,0x208,clear,0x7ff);
    if (!tail) return probe.Finish(5,0x244);
    if (!format || !base || base==~0u) return probe.Finish(6,0x200,base,format);
    if ((color<<3)!=surface) return probe.Finish(7,0x11d,color<<3,surface);
    if (dimensions!=0x011ff100) return probe.Finish(8,0x11e,dimensions,0x011ff100);
    if (width!=0x45e000) return probe.Finish(9,0x41,width,0x45e000);
    if (height!=0x469000) return probe.Finish(9,0x43,height,0x469000);
    if (origin) return probe.Finish(9,0x68,origin);
    if (scissor!=0) {
        if (scissor!=3) return probe.Finish(10,0x65,scissor,3);
        if (left) return probe.Finish(10,0x66,left);
        if (right!=0x018f00ef) return probe.Finish(10,0x67,right,0x018f00ef);
    }
    constexpr unsigned n=sizeof(KnownTail)/4;
    static_assert(n==234,"resolve profile");
    const unsigned omit=end-tail>=170 && tail[169]==0x807f0100 ? 4 : 0;
    const unsigned span=end-tail;
    const bool aligned=span==n+10-omit;
    if ((!aligned && span!=n+8-omit) || (words&3)) return probe.Finish(11,omit,span,n+8-omit);
    constexpr unsigned char ranges[][2]={{0,27},{28,33},{34,88},{89,90},
        {94,106},{107,113},{114,168},{168,172},{172,181},{182,191},{192,218},{219,234}};
    for (const auto& range:ranges) {
        const unsigned i=range[0];
        if (i==168 && omit) continue;
        const u32* actual=tail+i-(i>=172?omit:0);
        const u64 mismatch=StockExact(actual,KnownTail+i,range[1]-i);
        if (mismatch) {
            const unsigned j=i+u32(mismatch)-1;
            return probe.Finish(12,j,u32(mismatch>>32),KnownTail[j]);
        }
    }
    constexpr u32 flush[]={1,0xf0111,1,0xf0110,0x12345678,0xf0010};
    const u32* seal=tail+n-omit;
    if (seal[0]!=1 || seal[1]!=0xf0111) return probe.Finish(13,0,seal[0],seal[1]);
    if (aligned && (seal[2] || seal[3]!=0x8025e)) return probe.Finish(14,2,seal[2],seal[3]);
    for (unsigned i=0;i<6;++i)
        if ((end-6)[i]!=flush[i]) return probe.Finish(15,i,(end-6)[i],flush[i]);
    out={tail,base,tail[218-omit]};
    return probe.Finish(0,omit,aligned,clear);
}
