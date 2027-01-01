#include <CTRPluginFramework.hpp>
#include <atomic>
#include "d5_life.hpp"
#include <cstring>
#include "native123_adapter.hpp"
#include "shared_adapter.hpp"
#include "feature_settings.hpp"
#include "guest_perf_trace.hpp"
#include "independent_overlay.hpp"
#include "glyph_geometry.hpp"
#include "detached_arena.hpp"

namespace StockDigits { u32 SampleSource(unsigned); }
using namespace CTRPluginFramework;
extern "C" void native123_entry();
extern "C" u32 hud_r3_upper_frame_match(u32, u32);

namespace {
// Only the game's qualified upper-frame callback writes the layer and publishes hit poses.
IndependentOverlay::Layer layer;
DigitWire::Frame packet{DigitWire::Magic, DigitWire::Version, 0, 0, 0, DigitWire::Normal, {}};
std::atomic<u32> fontSize{10}, fontWeight{DigitWire::Normal};
std::atomic<u32> epoch{0};
std::atomic_flag drawing = ATOMIC_FLAG_INIT;
u32 drawnEpoch, lastBatchStamp, publishSequence;
bool seenStamp, attached, published, baseline;
u32 Word(u32 address) { return *reinterpret_cast<const volatile u32*>(address); }
bool Mapped(u32 address, u32 bytes, u32 permissions) {
    if (!address || !bytes || address > UINT32_MAX-bytes) return false;
    const u32 end = address + bytes;
    while (address < end) {
        MemInfo region; PageInfo page;
        if (R_FAILED(svcQueryMemory(&region, &page, address)) || region.state == MEMSTATE_FREE ||
            (region.perm & permissions) != permissions || region.base_addr > address) return false;
        const u64 next = u64(region.base_addr) + region.size;
        if (next <= address) return false;
        if (next >= end) return true;
        address = u32(next);
    }
    return true;
}
// The build extracts the published camera reader and quake corrections from the pinned release.
#include "independent_camera.inc"

__attribute__((noinline,noclone)) void RenderNumbers(
        IndependentOverlay::Layer& layer,DigitWire::Frame& packet,ImpactCamera& camera,
        ImpactView view,u32 sp,u32 renderer,u32 now,u32 stamp,float scale,u32 traceId);
#include "renderer.inc"
__attribute__((noinline,noclone)) void RenderNumbers(
        IndependentOverlay::Layer& layer,DigitWire::Frame& packet,ImpactCamera& camera,
        ImpactView view,u32 sp,u32 renderer,u32 now,u32 stamp,float scale,u32 traceId) {
    layer.Present(now,stamp,scale,[&](const SharedAdapter::DamageEvent &event) {
        if (view==ImpactView::Unused) view=ReadImpactCamera(sp,renderer,camera);
        DamageDisplay::ImpactClip clip{};
        Placement p=view==ImpactView::Ready ? camera.Project(event.point,&clip) :
                    Placement{0,0,PlacementKind::Hidden};
        unsigned side=0;
        if (clip.flags==4) {
            side=(clip.x < -clip.w?1u:clip.x>clip.w?2u:0u) |
                 (clip.y > clip.w?4u:clip.y< -clip.w?8u:0u);
        }
        return IndependentOverlay::Projection{p,u32(view),side};
    }, [scale,&packet](const IndependentOverlay::Number &n) {
        packet.numbers[packet.count++]={n.contact,n.amount,n.rgba,n.x,n.y,
                                        n.scaleX*scale,n.scaleY*scale,n.critical};
    }, [&](const SharedAdapter::DamageEvent& hit,const IndependentOverlay::Projection& q,
            unsigned mode,unsigned edge,float x,float y,unsigned age) {
        if (!traceId) return;
        if (!mode || mode==4) D1::Log(3,traceId,stamp,hit.contact,hit.amount,now,q.camera);
        D1::Log(17,traceId,stamp,hit.contact,hit.amount,age,mode,q.side,edge,
                D1::Bits(x),D1::Bits(y),q.camera);
    });

}


void Enable(bool on) {
    const u32 next = ((epoch.load() + 2) & ~1u) | u32(on);
    if (!on) epoch.store(next, std::memory_order_release);
    SharedAdapter::SetDamageCapture(on);
    if (on) epoch.store(next, std::memory_order_release);
    else {
        NativePosePending.store(false, std::memory_order_release);
    }
}

#include "d6_menu.inc"

bool CheckSize(const void *input, std::string &error) {
    const auto size = *static_cast<const u32*>(input);
    if (size >= 6 && size <= 18) return true;
    error = "Enter a size from 6 to 18.";
    return false;
}

void SetFontSize(MenuEntry *entry) {
    Keyboard keyboard("Damage font size (6-18)");
    keyboard.IsHexadecimal(false);
    keyboard.SetCompareCallback(CheckSize);
    u32 value;
    std::string error;
    if (keyboard.Open(value, fontSize.load()) != 0 || !CheckSize(&value, error)) return;
    fontSize.store(value);
    entry->Name() = "Font Size [" + std::to_string(value) + "]";
}

void SetFontWeight(MenuEntry *entry) {
    const std::vector<std::string> choices{"1 Extra Thin", "2 Thin", "3 Normal", "4 Bold", "5 Extra Bold"};
    constexpr DigitWire::Weight weights[]{DigitWire::ExtraThin, DigitWire::Thin, DigitWire::Normal,
                                          DigitWire::Bold, DigitWire::ExtraBold};
    Keyboard keyboard("Damage font weight", choices);
    const int selected = keyboard.Open();
    if (selected < 0 || static_cast<unsigned>(selected) >= choices.size()) return;
    fontWeight.store(weights[selected]);
    entry->Name() = "Font Weight [" + choices[selected] + "]";
}
}

extern "C" u32 native123_tail(u32 sp, u32, u32 renderer, u32) {
    const u32 current = epoch.load(std::memory_order_acquire);
    if (!(current & 1) || drawing.test_and_set(std::memory_order_acquire)) return 0;
    struct Release { ~Release() { drawing.clear(std::memory_order_release); } } release;
    if (drawnEpoch != current) {
        drawnEpoch = current;
        layer.Clear();
        seenStamp = published = false;
    }
    static unsigned warmFrames;
    static bool started;
    const bool empty = !layer.Active() && !SharedAdapter::PendingDamageCount();
    const bool warming = warmed < 6 && warmFrames < 120 && (!started || !empty);
    // No new work after a contact, even after a toggle or a quest change.
    const bool privateStep=empty && !started && warmed==6 && stockStep<StockSteps && warmFrames<120;
    if (empty && !warming && !privateStep) { D1::Quiet(); return 0; }
    if (!Mapped(sp, 0xc8, MEMPERM_READ) || !Mapped(renderer, 0x6af4, MEMPERM_READ) ||
        renderer < 0xa0 || Word(0x01037c38) != renderer-0xa0 || Word(renderer+4) != 0x31c ||
        hud_r3_upper_frame_match(sp, renderer) != 1) return 0;
    const u32 stamp = Word(renderer+0x6af0);
    if (seenStamp && lastBatchStamp == stamp) return 0;
    seenStamp = true;
    lastBatchStamp = stamp;
    if (privateStep) {
        ++warmFrames;
        if (epoch.load()!=current || SharedAdapter::PendingDamageCount() ||
            mailbox.test_and_set(std::memory_order_acquire)) return 0;
        if (!NativePosePending.load(std::memory_order_acquire)) {
            const unsigned phase=stockStep++;
            if (StockPrime(phase,sp,renderer)) stockMask|=1u<<phase;
        }
        mailbox.clear(std::memory_order_release);
        return 0;
    }
    if (warming) {
        ++warmFrames;
        WarmOne(renderer,empty && !started);
        if (empty) return 0;
    }
    started = true;
    const u64 tick = svcGetSystemTick();
    const u32 now = tick / (SYSCLOCK_ARM11 / 1000);
    D1::Producer trace(stamp,now,tick);
    if (trace.id) D8Pulse(10,trace.id);
    SharedAdapter::DamageEvent hit;
    while (layer.HasRoom(now) && SharedAdapter::TakeDamage(hit)) {
        const bool ok=layer.Admit(hit,now);
        if (trace.on) D1::Log(2,trace.id,stamp,hit.contact,hit.amount,now,u32(hit.style),ok);
    }
    ImpactCamera camera{};
    ImpactView view = ImpactView::Unused;
    packet.epoch = current;
    packet.count = 0;
    packet.weight = fontWeight.load(std::memory_order_relaxed);
    const float scale = fontSize.load(std::memory_order_relaxed) / 10.f;
    if (trace.id) D8Pulse(11,trace.id);
    RenderNumbers(layer,packet,camera,view,sp,renderer,now,stamp,scale,trace.id);
    if (trace.id) D8Pulse(12,trace.id);
    if (trace.on) D1::Log(4,trace.id,stamp,packet.count,layer.Active(),published);
    if (epoch.load(std::memory_order_acquire) == current && (packet.count || published)) {
        // A new quest may restart the game's renderer stamp within the same plugin epoch.
        packet.stamp = ++publishSequence;
        QueueFrame(packet, renderer, stamp, trace.id);
        published = packet.count != 0;
    }
    return 0;
}

namespace Native123 {
void Patch() {
    baseline = Process::GetTitleID() == 0x000400000011D700ULL && SharedAdapter::HasNativePreimages();
    startupGate=InstallOnce();
}
void AddTo(PluginMenu &menu) {
    auto* entry = new MenuEntry("Damage Display [OFF]", nullptr, Toggle,
        "Show damage on the upper screen. Adjust size and weight in Damage Font.");
    FeatureSettings::Track(FeatureSettings::Id::DamageDisplay, entry, baseline);
    menu.Append(entry);
    auto* appearance = new MenuFolder("Damage Font");
    appearance->Append(new MenuEntry("Font Size [10]", nullptr, SetFontSize,
        "Enter a logical font size from 6 to 18. White digits use 80%."));
    appearance->Append(new MenuEntry("Font Weight [3 Normal]", nullptr, SetFontWeight,
        "Choose from 1 Extra Thin to 5 Extra Bold. Applies on return to gameplay."));
    menu.Append(appearance);
}
void End() { if (epoch.load() & 1) Enable(false); }
}
