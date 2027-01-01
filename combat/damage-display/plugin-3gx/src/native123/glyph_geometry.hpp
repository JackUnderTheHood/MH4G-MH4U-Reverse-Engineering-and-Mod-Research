#pragma once
#include "packet.hpp"
namespace DigitHost {
#include "positive_halo.inc"
struct Glyph {
    float x,y, xx,xy, yx,yy;
    uint32_t color, digit, crop;
};
static_assert(sizeof(Glyph) == 36);
struct View { float x,y,w,h, targetWidth,targetHeight; bool landscape; float renderScale{1.f}; };
constexpr unsigned FillBit = 16;
constexpr unsigned CopiedPrevious = 2048;
constexpr unsigned WeightShift = 5;
constexpr unsigned HaloBit = 256;
constexpr unsigned NegativeHaloBit = 512;
constexpr unsigned CompactBit = 1024;
#include "common/mh4g_digits/glyph_bounds.inc"
constexpr unsigned MaxGlyphInstances = DigitWire::Capacity * (5 * 2 + 1);
inline unsigned LayoutGlyphs(const DigitWire::Frame& frame, View v, Glyph (&glyphs)[MaxGlyphInstances], unsigned* ranges=nullptr) {
    unsigned count = 0;
    if (frame.count > DigitWire::Capacity || frame.weight >= DigitWire::WeightCount ||
        v.w <= 0 || v.h <= 0 || v.targetWidth <= 0 || v.targetHeight <= 0) return 0;
    const float sx = 2*v.w/v.targetWidth, sy = 2*v.h/v.targetHeight;
    const float ux = (v.landscape ? v.w : v.h)/400;
    const float uy = (v.landscape ? v.h : v.w)/240;
    const float paneScale = ux > uy ? ux : uy;
    const float sampleScale = paneScale < v.renderScale ? paneScale : v.renderScale;
    auto place = [&](float left, float top, float w, float h, uint32_t color, unsigned tile, unsigned crop) {
        if (left >= 400 || left+w <= 0 || top >= 240 || top+h <= 0) return;
        const float u = left/400, t = top/240;
        glyphs[count++] = {2*v.x/v.targetWidth - 1 + sx*(v.landscape ? u : t),
                           2*v.y/v.targetHeight - 1 + sy*(v.landscape ? t : 1-u),
                           v.landscape ? sx*w/400 : 0, v.landscape ? 0 : -sy*w/400,
                           v.landscape ? 0 : sx*h/240, v.landscape ? sy*h/240 : 0, color, tile, crop};
    };
    for (unsigned i = 0; i < frame.count; ++i) {
        if (ranges) ranges[i]=count;
        const auto& n = frame.numbers[i];
        unsigned digits[5], length = 0, amount = n.amount;
        if (!amount || amount > 32767 || !(n.rgba >> 24)) continue;
        while (amount) { digits[length++] = amount % 10; amount /= 10; }
        // The 72-em atlas is drawn at 24 em per 720 screen rows. Its cell includes padding.
        constexpr float em = 24.f * 240 / 720;
        float w = em * n.scaleX, h = (128.f / 72) * em * n.scaleY;
        if (n.critical > 0.f && n.critical <= 1.f) {
            const auto& pulse = RedPulse[unsigned(550.f * (1.f-n.critical)+.5f)];
            w *= pulse.scale;
            h *= pulse.scale;
            const float rx = 2.6f*w*pulse.width;
            constexpr float thin = .35f/3.f; // logical 240 lines from 720
            const float ry = thin + (2.6f*em*n.scaleY*pulse.scale-thin)*pulse.height;
            if (pulse.color >> 24)
                place(n.x-rx,n.y-ry,2.f*rx,2.f*ry,pulse.color,HaloBit,0);
        }
        const float advance = 0.574f * w;
        const float numberWidth = w + (length-1)*advance;
        float left = n.x - numberWidth/2, top = n.y - h/2;
        const bool negative = n.critical < 0;
        const float glow = negative ? -n.critical : n.critical;
        if (negative && glow <= 1.f) {
            const float elapsed = 550.f * (1.f - glow);
            const float flatten = elapsed < 240.f ? elapsed / 240.f : 1.f;
            const float stretch = elapsed > 240.f ? (elapsed - 240.f) / 310.f : 0.f;
            const float haloWidth = numberWidth * (1.3f + .35f*flatten + 1.2f*stretch);
            const float haloHeight = h * (1.f - .45f*flatten - .48f*stretch);
            const unsigned alpha = unsigned(175.f * glow);
            const unsigned rgb = 0x00d64488;
            place(n.x-haloWidth/2, n.y-haloHeight/2-.32f*h, haloWidth, haloHeight,
                  (alpha << 24) | rgb, HaloBit | (negative ? NegativeHaloBit : 0), 0);
        }
        const bool compact = sampleScale * (n.scaleX > n.scaleY ? n.scaleX : n.scaleY) <= 2.5f;
        const float cellX = compact ? 36.f : 72.f, cellY = compact ? 64.f : 128.f;
        const unsigned bank = (frame.weight << WeightShift) | (compact ? CompactBit : 0);
        const unsigned first = count;
        while (length) {
            const auto digit = digits[--length];
            const unsigned crop = DigitCrop[compact][frame.weight][digit];
            const unsigned l = crop & 255, t = (crop >> 8) & 255;
            const unsigned r = (crop >> 16) & 255, b = crop >> 24;
            place(left+w*l/cellX, top+h*t/cellY, w*(r-l)/cellX, h*(b-t)/cellY,
                  n.rgba, bank | digit, crop);
            left += advance;
        }
        // Complete this number's outline before any of its ink, as for a single text run.
        const unsigned end = count;
        for (unsigned k = first; k < end; ++k) {
            glyphs[count] = glyphs[k];
            glyphs[count++].digit |= FillBit | (end-first==1 ? CopiedPrevious : 0u);
        }
        if (ranges) ranges[i]=count;
    }
    return count;
}
}
