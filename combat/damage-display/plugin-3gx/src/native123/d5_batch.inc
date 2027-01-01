// Count the exact payload before reserving any records. Color state is local
// to one ordinary list. No renderer state survives a split.
constexpr unsigned FixedWords=86, BodyWords=sizeof(commands)/sizeof(u32);
constexpr unsigned MinBatch=(BodyWords-FixedWords)/46;
constexpr unsigned MaxBatches=(DigitHost::MaxGlyphInstances+MinBatch-1)/MinBatch;
static_assert(BodyWords==1016 && MinBatch>=20 && MaxBatches<=48,"GX capacity");

inline u32 Paint(const DigitHost::Glyph& a) {
    return (a.digit&(DigitHost::HaloBit|DigitHost::FillBit)) ?
        a.color : ((a.color&0xff000000)|0x101010);
}

// The outline and ink remain separate blends. A split always
// initializes its own c5. The private flag is set only by a direct
// struct copy of the immediately preceding outline (including signed zeros).
inline bool ShareC5(const DigitHost::Glyph* g,unsigned i) {
    return i && (g[i].digit&DigitHost::CopiedPrevious);
}
__attribute__((noinline,noclone)) unsigned PlanBatch(const DigitHost::Glyph* g,unsigned remaining,u8& batch) {
    unsigned words=FixedWords, i=0;
    u32 previous=0;
    while (i<remaining) {
        const u32 color=Paint(g[i]);
        const unsigned add=(ShareC5(g,i)?14:20)+((!i || color!=previous)?2:0)+((g[i].digit&DigitHost::HaloBit)?24:0);
        if (words+add>BodyWords) break;
        words+=add;
        previous=color;
        ++i;
    }
    batch=u8(i);
    return words*4;
}
