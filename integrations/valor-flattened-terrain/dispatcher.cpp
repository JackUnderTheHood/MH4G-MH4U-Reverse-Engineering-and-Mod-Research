// Regional entry for the local experimental Modernized + Valor build.
// Each native profile comes from the same source generator. Its zero-initialized
// storage is live exclusively from successful admission until process exit.
#include <CTRPluginFramework.hpp>

namespace CTRPluginFramework {
namespace {
using Initializer = void (*)();
struct Check { u32 site, expected; };
struct Profile {
    u64 title;
    u32 textBytes;
    const Check* checks;
    unsigned count;
    Initializer const* first;
    Initializer const* last;
    void (*patch)(FwkSettings&);
    int (*run)();
};

#include "profiles.inc"

const Profile* selected;
enum class Phase : u32 { Cold, Checking, Rejected, Ready, Running, Done };
u32 lifecycle;

bool matches(const Profile& p, u64 title, u32 bytes) {
    if (title != p.title || bytes != p.textBytes || bytes < 4) return false;
    for (unsigned i=0;i<p.count;++i) {
        const Check& c=p.checks[i];
        if ((c.site&3) || c.site<0x100000u || c.site-0x100000u>bytes-4 ||
            *reinterpret_cast<volatile const u32*>(c.site)!=c.expected) return false;
    }
    return true;
}
const Profile* identify() {
    const u64 title=Process::GetTitleID();
    const u32 size=Process::GetTextSize();
    for (const Profile& p:profiles)
        if (matches(p,title,size)) return &p;
    return nullptr;
}
bool enter(Phase from,Phase to) {
    u32 old=static_cast<u32>(from);
    return __atomic_compare_exchange_n(&lifecycle,&old,static_cast<u32>(to),false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
}
void publish(Phase phase) {
    __atomic_store_n(&lifecycle,static_cast<u32>(phase),__ATOMIC_RELEASE);
}
}

void PatchProcess(FwkSettings& settings) {
    settings.AllowActionReplay=false;
    settings.AllowSearchEngine=false;
    settings.TryLoadSDSounds=false;
    settings.AreN3DSButtonsAvailable=false;
    if (!enter(Phase::Cold,Phase::Checking)) return;
    const Profile* p=identify();
    if (!p) {
        publish(Phase::Rejected);
        return;
    }
    // All other banks remain unconstructed. Constructors register only this
    // bank's Hook and File destructors with the framework's normal exit list.
    for (auto init=p->first;init!=p->last;++init) (*init)();
    p->patch(settings);
    selected=p;
    publish(Phase::Ready);
}

int main() {
    if (!enter(Phase::Ready,Phase::Running)) return 0;
    if (!selected || identify()!=selected) {
        publish(Phase::Rejected);
        return 0;
    }
    const int value=selected->run();
    publish(Phase::Done);
    return value;
}
}


// Applies only at this kit's final link. The shared SDK archive stays unchanged.
// Remove unused services at the link boundary. Pair retained services even
// when libctru's secondary shutdown path runs after the keep thread.
extern "C" {
// In this exact link the keep thread has one Init site per service. Three
// of the four also have an Exit edge from __appExit. Consume a successful
// acquisition once across both exit paths. Relay real service errors.
static unsigned ownedServices;
#define RETAIN_SERVICE(name, bit) \
    int __real_##name##Init(); \
    void __real_##name##Exit(); \
    int __wrap_##name##Init() { \
        const int rc = __real_##name##Init(); \
        if (rc >= 0) __atomic_fetch_or(&ownedServices, bit, __ATOMIC_RELEASE); \
        return rc; \
    } \
    void __wrap_##name##Exit() { \
        if (__atomic_fetch_and(&ownedServices, ~bit, __ATOMIC_ACQ_REL) & bit) \
            __real_##name##Exit(); \
    }
RETAIN_SERVICE(srv, 1u)
RETAIN_SERVICE(fs, 2u)
RETAIN_SERVICE(cfgu, 4u)
RETAIN_SERVICE(hid, 8u)
#undef RETAIN_SERVICE

// Only the emulator path through InitializeRandomEngine uses this short
// session. On failure libctru has already rolled back its reference count.
// The caller initialized the destination to zero and handles no error.
int __real_sslcInit(unsigned);
int __real_sslcGenerateRandomData(void *, unsigned);
void __real_sslcExit();
int __wrap_sslcInit(unsigned handle) {
    const int rc = __real_sslcInit(handle);
    if (rc >= 0) __atomic_fetch_or(&ownedServices, 16u, __ATOMIC_RELEASE);
    return rc;
}
int __wrap_sslcGenerateRandomData(void *out, unsigned size) {
    if (!(__atomic_load_n(&ownedServices, __ATOMIC_ACQUIRE) & 16u)) return -1;
    return __real_sslcGenerateRandomData(out, size);
}
void __wrap_sslcExit() {
    if (__atomic_fetch_and(&ownedServices, ~16u, __ATOMIC_ACQ_REL) & 16u)
        __real_sslcExit();
}

// The plugin initializes its own framebuffer subsystem. The libctru GSP
// service has no acquisition in this link, only a dangling ThreadExit call.
void __wrap_gspExit() {}
int __wrap_acInit() { return -1; }
void __wrap_acExit() {}
int __wrap_amInit() { return -1; }
void __wrap_amExit() {}
int __wrap_ncsndInit(bool) { return -1; }
void __wrap_ncsndExit() {}
void __wrap__ZN18CTRPluginFramework15SoundEngineImpl17InitializelibcwavEv() {}
void __wrap__ZN18CTRPluginFramework15SoundEngineImpl21SetVaToPaConvFunctionEPFmPKvE(unsigned long (*)(const void*)) {}
void __wrap__ZN18CTRPluginFramework15SoundEngineImpl14NotifyAptEventE12APT_HookType(unsigned) {}
void __wrap__ZN18CTRPluginFramework15SoundEngineImpl20InitializeMenuSoundsEv() {}
void __wrap__ZN18CTRPluginFramework15SoundEngineImpl15ClearMenuSoundsEv() {}
// Match the return for the five empty menu sounds. No menu vector is allocated.
int __wrap__ZN18CTRPluginFramework11SoundEngine13PlayMenuSoundENS0_5EventE(unsigned event) {
    return event < 5 ? 0 : 2;
}
}
