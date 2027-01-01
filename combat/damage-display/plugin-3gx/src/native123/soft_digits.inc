// A non-GX consumer for a readable linked atlas that the GPU cannot address.
// Only the stock upper HUD produces numbers. CTRPF owns the screen and cache.
namespace SoftDigits {
static std::atomic_flag transfer = ATOMIC_FLAG_INIT;
static std::atomic<u32> available{0};
static DigitWire::Frame input, snapshot;
static u64 updated;

extern "C" __attribute__((noinline)) void BoxPostDigits(const DigitWire::Frame& frame) {
    if (!frame.count || frame.count > DigitWire::Capacity) {
        available.store(0, std::memory_order_release);
        return;
    }
    if (transfer.test_and_set(std::memory_order_acquire)) return;
    std::memcpy(&input, &frame, DigitWire::Bytes(frame.count));
    updated = svcGetSystemTick();
    available.store(frame.epoch, std::memory_order_release);
    transfer.clear(std::memory_order_release);
}

// Decode the shipped tiled A4 digit masks and the two tiled A8 pulse masks.
static unsigned sample(unsigned x, unsigned y, bool halo, bool negative) {
    const unsigned i = ((y >> 3) * (halo ? 8 : 128) + (x >> 3)) * 64 +
        (x & 1) + ((y & 1) << 1) + ((x & 2) << 1) + ((y & 2) << 2) +
        ((x & 4) << 2) + ((y & 4) << 3);
    if (halo) return NativeDigitAtlas[DigitTextureBytes + (negative ? 4096 : 0) + i];
    return ((NativeDigitAtlas[i >> 1] >> ((i & 1) * 4)) & 15) * 17;
}

static unsigned mix(unsigned a, unsigned b, unsigned alpha) {
    return (a * (255 - alpha) + b * alpha + 127) / 255;
}

static void color(u8* p, unsigned fmt, unsigned ink, unsigned alpha) {
    const unsigned r = ink & 255, g = (ink >> 8) & 255, b = (ink >> 16) & 255;
    if (fmt <= 1) {
        if (!fmt) ++p; // ABGR in memory. Preserve the destination alpha.
        p[0] = mix(p[0], b, alpha);
        p[1] = mix(p[1], g, alpha);
        p[2] = mix(p[2], r, alpha);
        return;
    }
    const unsigned original = p[0] | (unsigned(p[1]) << 8);
    const unsigned rs = (fmt == 4 ? 12 : 11), gs = (fmt == 4 ? 8 : fmt == 3 ? 6 : 5);
    const unsigned bs = (fmt == 4 ? 4 : fmt == 3 ? 1 : 0);
    const unsigned rb = fmt == 4 ? 15 : 31, green = fmt == 2 ? 63 : rb;
    const unsigned out = (original & ((1u << bs) - 1)) |
        (mix(original >> rs, r >> (rs-8), alpha) << rs) |
        (mix((original >> gs) & green, g >> (8-rs+gs), alpha) << gs) |
        (mix((original >> bs) & rb, b >> (rs-8), alpha) << bs);
    p[0] = out;
    p[1] = out >> 8;
}

static bool draw(const Screen& s, const DigitHost::Glyph& glyph, unsigned fmt, bool stereo) {
    const float left = 200.f*(1.f+glyph.x), top = 120.f*(1.f+glyph.y);
    const float w = glyph.xx*200.f, h = glyph.yy*120.f;
    if (!(w > .25f && w <= 256 && h > .25f && h <= 128 &&
          left > -w && left < 400 && top > -h && top < 240)) return false;
    const unsigned flags = glyph.digit;
    const bool halo = flags & DigitHost::HaloBit;
    const unsigned tile = halo ? 100 : 2*(10*((flags >> 5)&7)+(flags&15)) + !!(flags & DigitHost::FillBit);
    if (tile > 100) return false;
    float uv[16];
    std::memcpy(uv, NativeDigitMesh + tile*64, sizeof(uv));
    const unsigned n = halo ? 64 : 1024;
    const float x0 = uv[2]*n, y0 = (1-uv[3])*n;
    const float dx = (uv[14]-uv[2])*n/w, dy = (uv[3]-uv[15])*n/h;
    if (!(x0 >= 0 && y0 >= 0 && dx > 0 && dy > 0 && x0+dx*w <= n+.01f && y0+dy*h <= n+.01f)) return false;
    const unsigned ink = Paint(glyph);
    const int x1 = left < 0 ? 0 : int(left+.5f), y1 = top < 0 ? 0 : int(top+.5f);
    bool wrote = false;
    for (int y=y1; y < 240 && y+.5f < top+h; ++y) {
        const unsigned ty = unsigned(y0+(y+.5f-top)*dy);
        if (ty >= n) continue;
        for (int x=x1; x < 400 && x+.5f < left+w; ++x) {
            const unsigned tx = unsigned(x0+(x+.5f-left)*dx);
            if (tx >= n) continue;
            const unsigned a = (sample(tx,ty,halo,flags & DigitHost::NegativeHaloBit)*(ink >> 24)+127)/255;
            if (!a) continue;
            wrote = true;
            const unsigned off = x*s.Stride+(239-y)*s.BytesPerPixel;
            color(reinterpret_cast<u8*>(s.LeftFramebuffer+off),fmt,ink,a);
            if (stereo) color(reinterpret_cast<u8*>(s.RightFramebuffer+off),fmt,ink,a);
        }
    }
    return wrote;
}

// Highest milestones for this enabled interval. The HUD and OSD each have
// one writer. An empty frame must not erase evidence from the last hit.
static std::atomic<u32> hudStep{0}, screenStep{0};
static void mark(std::atomic<u32>& field, u32 step) {
    if (field.load(std::memory_order_relaxed) < step)
        field.store(step, std::memory_order_relaxed);
}
extern "C" unsigned ModernDigitsProgress() {
    return 10*hudStep.load(std::memory_order_relaxed) + screenStep.load(std::memory_order_relaxed);
}

extern "C" __attribute__((noinline)) bool BoxDrawDigits(const Screen& incoming) {
    const unsigned current = epoch.load(std::memory_order_acquire);
    if (!softReason || !incoming.IsTop || !(current & 1)) return false;
    mark(screenStep, 1);
    if (available.load(std::memory_order_acquire)!=current) return false;
    mark(screenStep, 2);
    // CTRPF's public GetBPP sees the display mode flags. For these two
    // RGB565 modes it reports 3 even though one 240-pixel column is 480 bytes.
    // Keep the descriptor private and use its corrected pitch in every write.
    Screen s = incoming;
    const unsigned raw = unsigned(s.Format);
    const bool fixed = (raw == 0x22 || raw == 0x42) && s.BytesPerPixel == 3 && s.Stride == 480;
    if (fixed) {
        s.Format = static_cast<GSPFormat>(2);
        s.BytesPerPixel = 2;
    }
    const unsigned fmt = unsigned(s.Format) & 7;
    const unsigned bpp = fmt == 0 ? 4 : fmt == 1 ? 3 : 2;
    if (fmt > 4 || s.BytesPerPixel != bpp || s.Stride < 240*bpp || s.Stride > 4096 ||
        !s.LeftFramebuffer || s.LeftFramebuffer > UINT32_MAX-400*s.Stride) return false;
    const bool stereo = s.Is3DEnabled && s.RightFramebuffer && s.RightFramebuffer != s.LeftFramebuffer;
    if (stereo && (s.RightFramebuffer > UINT32_MAX-400*s.Stride ||
        (s.RightFramebuffer < s.LeftFramebuffer+400*s.Stride &&
         s.LeftFramebuffer < s.RightFramebuffer+400*s.Stride))) return false;
    mark(screenStep, 3);
    if (transfer.test_and_set(std::memory_order_acquire)) return false;
    const bool fresh = input.epoch==current && input.count && input.count <= DigitWire::Capacity &&
        svcGetSystemTick()-updated <= SYSCLOCK_ARM11/8;
    if (fresh) std::memcpy(&snapshot, &input, DigitWire::Bytes(input.count));
    else available.store(0,std::memory_order_release);
    transfer.clear(std::memory_order_release);
    if (!fresh || available.load(std::memory_order_acquire)!=current ||
        epoch.load(std::memory_order_acquire)!=current) return false;
    mark(screenStep, 4);
    const unsigned count=Layout(snapshot);
    if (!count) return false;
    mark(screenStep, 5);
    bool wrote=false;
    for (unsigned i=0; i<count; ++i) wrote |= draw(s,glyphs[i],fmt,stereo);
    if (wrote) mark(screenStep, !fixed ? 6 : raw == 0x22 ? 7 : 8);
    return wrote;
}
}
