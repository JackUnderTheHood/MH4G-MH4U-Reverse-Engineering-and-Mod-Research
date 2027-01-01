#include <CTRPluginFramework.hpp>
#include <CTRPluginFrameworkImpl/Preferences.hpp>
#include "charge_blade_gp.hpp"
#include "gp_circular_effect.hpp"
#include "life_honing.hpp"
#include "qol.hpp"
#include "shared_adapter.hpp"
#include "native123_adapter.hpp"
#include "feature_settings.inc"
#include "terrain.inc"
#include "valor_ed.hpp"
#include "start_menu.hpp"

// Keep ordinary HID input. Leave ir:rst and extended input to the game.
extern "C" bool hidShouldUseIrrst(void) { return false; }


namespace CTRPluginFramework {
extern "C" bool InstallLocaleRoutes();
extern "C" bool SetTransmogEnabled(bool);

extern "C" void __real__ZN18CTRPluginFramework11Preferences12LoadSettingsEv();
extern "C" void __wrap__ZN18CTRPluginFramework11Preferences12LoadSettingsEv() {
    // Menu startup reloads the saved shortcut before polling input.
    __real__ZN18CTRPluginFramework11Preferences12LoadSettingsEv();
    Preferences::Clear(Preferences::UseFloatingBtn);
    Preferences::MenuHotkeys = Key::L | Key::R | Key::Select;
}

// This callback always denies the full framework menu. The status dialog has
// no menu callbacks, toggles, file operations or game-side input simulation.
extern "C" __attribute__((noipa)) void ShowDiagnostics126(const char* body) {
    MessageBox("MH4 Mods   |   Diagnostics",body,DialogType::DialogOk,ClearScreen::None)();
}
extern "C" bool OpenDiagnostics126() {
    using namespace ::Startup126;
    if (!active) return false;
    const u32 v=__atomic_load_n(&result,__ATOMIC_ACQUIRE);
    const unsigned lang=v&255, detail=(v>>8)&255;
    const char* const langs[]={"pending","JA","ZH"};
    const char* const reason[]={"Waiting for resources","OK","Core read failed","Unknown font layout",
        "Lobby ARC mismatch","Quest ARC mismatch","Concurrent selection","Waiting for language",
        "Locale route failed","START check failed","Too many font sheets"};
    char buf[480];
    unsigned p=0;
    auto text=[&](const char* s){while(*s && p+1<sizeof(buf))buf[p++]=*s++;};
    auto hex=[&](u32 x){for(int i=28;i>=0;i-=4)buf[p++]="0123456789ABCDEF"[(x>>i)&15u];};
    auto dec=[&](unsigned x){if(x>=10)buf[p++]='0'+x/10;buf[p++]='0'+x%10;};
    (void)dec;
    text("JPN   1.2.7    R2 OK\n");
    text("START ");text(start?"OK":"failed");
    text("    Appearance ");text(Startup126::appearance?"OK":"failed");
    text("\nValor ");text(ValorED::Choice(false)!=~0u?"ready":"unavailable");
    text("    Language ");text(lang<sizeof(langs)/sizeof(langs[0])?langs[lang]:"?");
    text("\n");text(!route?reason[8]:!start?reason[9]:detail<sizeof(reason)/sizeof(reason[0])?reason[detail]:"Unknown");
    text("\nFont pages ");dec(v>>24);text("   Retries ");dec((v>>16)&255);
    text("   ");text(hint==2?"ZH":hint==1?"JA":"AUTO");
    text("\nResident guard  ");if(firstBad)hex(firstBad);else text("OK");
    u32 mask=Startup126::blocked;
    for(unsigned i=0;i<26;++i) {
        if (i==7 || i==13) continue; // retired IDs
        if (i==21) { if(!Startup126::appearance) mask|=1u<<i; continue; }
        auto* entry=FeatureSettings::entries[i];
        if (!entry) {mask|=1u<<i;continue;}
        const auto& name=entry->Name();
        if (name.find("refused")!=std::string::npos ||
            (name.find("[ON]")==std::string::npos && name.find("[OFF]")==std::string::npos)) mask|=1u<<i;
    }
    text("\nUnavailable  ");if(mask)hex(mask);else text("none");
    constexpr const char* names[]={"Fast GP","Charge GP","GP ring","Honing","Whetstone","Map",
      "Tracking","Legacy","Cold","Heat","Gathering","Combining","Drive","Legacy","Sharpen roll",
      "Quests","Intro skip","Items","Sharpness","Direction","Retreat","Appearance","Damage","Target","Rewards","Terrain"};
    unsigned shown=0;
    for(unsigned i=0;i<26;++i)if(mask&(1u<<i)){
        if(shown==4){text(" ...");break;}
        text(shown%2?" / ":"\n");text(names[i]);++shown;
    }
    buf[p]=0;
    ShowDiagnostics126(buf);
    return false;
}
void PatchProcess(FwkSettings& settings) {
    settings.AllowActionReplay = false;
    settings.AllowSearchEngine = false;
    settings.TryLoadSDSounds = false;
    settings.AreN3DSButtonsAvailable = false;
    Native123::Patch();
}

static MenuEntry* Inactive(const char* name) {
    auto* entry = new MenuEntry(name);
    entry->CanBeSelected(false);
    return entry;
}

int main() {
    if (Process::GetTitleID() != 0x000400000011D700ULL)
        return 0;

    PluginMenu menu("MH4G mods", "MH4G JPN v1.2 unified 3GX.");
    // Yield between frames; this SDK otherwise polls input without sleeping.
    menu.OnOpening = OpenDiagnostics126;
    menu.SynchronizeWithFrame(true);
    Startup126::Prepare();
    const bool native = Process::GetTitleID() == 0x000400000011D700ULL;
    if (!native) return 0;
    menu.Append(Inactive(!Startup126::blocked ? "Shared Adapter: baseline matches" :
                                "Shared Adapter: unexpected base code"));

    const bool localized = native && InstallLocaleRoutes();
    if (native) InstallGpCircularEffect();
    ChargeBladeGp::AppendMenu(menu, native);
    LifeHoning::AppendMenu(menu, native);
    QoL::AppendMenu(menu, native);
    Native123::AddTo(menu);
    Flattened::append(menu, native);
    FeatureSettings::Restore();
    if (native) SetTransmogEnabled(true);
    if (localized) StartMenu::Install(menu);
    // Only restore previously saved choices. START is not a gameplay dependency.
    const bool menuReady = localized && StartMenu::Read(StartMenu::ready);
    ValorED::Install(localized && !(Startup126::blocked & (1u<<17)));
    StartMenu::RestoreBladeStyle();
    Startup126::Report(localized,menuReady,
        __atomic_load_n(&StartMenu::transmogEnabled,__ATOMIC_ACQUIRE));
    const int result = menu.Run();
    Native123::End();
    return result;
}

}  // namespace CTRPluginFramework
