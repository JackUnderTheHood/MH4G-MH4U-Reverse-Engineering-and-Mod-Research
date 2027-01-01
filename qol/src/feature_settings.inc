#include "feature_settings.hpp"


#include "valor_ed.hpp"
// File I/O stays on the menu thread. Game callbacks publish only bounded status.
namespace Startup126 {
using namespace CTRPluginFramework;
static u32 blocked, firstBad;
static bool route, start, appearance, active;
static u32 result, last=~0u;
extern "C" void LocaleStatus126(unsigned lang,unsigned detail,unsigned tries,unsigned sheets) {
    const u32 value = lang | (detail<<8) | (tries<<16) | (sheets<<24);
    if (__atomic_load_n(&result,__ATOMIC_RELAXED)!=value)
        __atomic_store_n(&result,value,__ATOMIC_RELEASE);
}
static unsigned hint;
extern "C" unsigned LocaleHint126() { return hint; }
static void Prepare() {
    // R2 has already verified the full title, text extent and sixteen witnesses.
    // Only disable consumers of the failed resident instruction.
    for (const auto& hook: SharedAdapter::inventory) {
        if (hook.group!=SharedAdapter::Group::Resident ||
            SharedAdapter::NativeWord(hook.site,hook.native)) continue;
        if (!firstBad) firstBad=hook.site;
        switch(hook.site) {
        case 0xb0134c: blocked|=0x8u; break;
        case 0xb05488: blocked|=0x20402u; break;
        case 0xb10be8: blocked|=0x100u; break;
        case 0xb19550: blocked|=0x200u; break;
        case 0xb294b8: blocked|=0x200u; break;
        case 0xb29544: blocked|=0x100u; break;
        case 0xb38684: blocked|=0x200u; break;
        case 0xb386f8: blocked|=0x100u; break;
        case 0xb4109c: blocked|=0x10u; break;
        case 0xb545b4: blocked|=0x200u; break;
        case 0xb70774: blocked|=0x20u; break;
        case 0xb802bc: blocked|=0x40u; break;
        case 0xb83578: blocked|=0x100u; break;
        case 0xb83668: blocked|=0x200u; break;
        case 0xb851a0: blocked|=0x40u; break;
        case 0xb8d36c: blocked|=0x20u; break;
        case 0xbd1af0: blocked|=0x8u; break;
        }
    }
    File option;
    if (File::Open(option,"/luma/plugins/000400000011D700/MH4GMods-language.txt",File::READ)==File::SUCCESS) {
        char first[2]={};
        if (option.Read(first,2)==File::SUCCESS && option.Tell()==2) {
            if (first[0]=='Z' && first[1]=='H') hint=2;
            if (first[0]=='J' && first[1]=='A') hint=1;
        }
        option.Close();
    }
}
static void Flush() {
    if (!active) return;
    const u32 value=__atomic_load_n(&result,__ATOMIC_ACQUIRE);
    if (value==last) return;
    last=value;
    const char* const reason[]={"WAIT_RESOURCE","OK","CORE_READ","FONT_LAYOUT","LOBBY_ARC",
        "QUEST_ARC","REENTRANT","LANGUAGE_PENDING","ROUTE_CHECK","START_CHECK","FONT_LIMIT"};
    const char* const langs[]={"pending","JA","ZH"};
    const unsigned lang=value&255u, trouble=(value>>8)&255u;
    char row[384];
    for (auto& x:row) x=' ';
    unsigned pos=0;
    auto text=[&](const char* a){while (*a && pos<sizeof(row)-1) row[pos++]=*a++;};
    auto hex=[&](u32 x,unsigned n){while(n && pos<sizeof(row)-1) row[pos++]="0123456789ABCDEF"[(x>>(--n*4))&15u];};
    text("MH4GMods 1.2.7 JPN | R2 accepted, plugin running\nSTART hooks: ");
    text(start?"ready":"unavailable");
    text("\nAppearance hooks: ");text(appearance?"ready":"unavailable");
    text("\nValor hooks: ");text(ValorED::Choice(false)!=~0u?"ready":"unavailable");
    text("\nLocale: ");text(lang<sizeof(langs)/sizeof(langs[0])?langs[lang]:"unknown");
    text("\nStatus: ");text(!route?"ROUTE_CHECK":!start?"START_CHECK":trouble<sizeof(reason)/sizeof(reason[0])?reason[trouble]:"UNKNOWN");
    text("\nHint: ");text(hint==2?"ZH":hint==1?"JA":"AUTO");
    text("\nRetries (hex): ");hex(value>>16,2);
    text("\nFont sheets (hex): ");hex(value>>24,2);
    text("\nFirst resident mismatch: ");hex(firstBad,8);
    text("\nUnavailable switch mask: ");hex(blocked,8);
    text("\nVersion checks stay enabled. Use matching files.\n");
    row[sizeof(row)-1]='\n';
    File file;
    if (File::Open(file,"/luma/plugins/000400000011D700/MH4GMods-startup.txt",File::RWC|File::SYNC)==File::SUCCESS) {
        if (file.Seek(0,File::SET)==File::SUCCESS) file.Write(row,sizeof(row));
        file.Close();
    }
}
static void Report(bool routes,bool installed,bool box) {
    route=routes;start=installed;appearance=box;active=true;
    Flush();
}
}

namespace FeatureSettings {
using namespace CTRPluginFramework;
namespace {

constexpr char settingsPath[] = "/luma/plugins/000400000011D700/MH4GMods-switches.bin";
constexpr u32 format = 0x314c4f51;
constexpr unsigned count = static_cast<unsigned>(Id::Count);
static_assert(count < 32, "The switch record stores a 32-bit mask");
constexpr u32 known = (1u << count) - 1;
constexpr u32 whetstoneBits = (1u << static_cast<unsigned>(Id::Whetstone)) |
                              (1u << static_cast<unsigned>(Id::LegacySpareWhetstone));

constexpr u32 trackingBits = (1u << static_cast<unsigned>(Id::TrackingAndCapture)) |
                             (1u << static_cast<unsigned>(Id::LegacyCaptureGuru));

struct Record {
    u32 magic, revision, knownBits, enabledBits, checksum;
};
static_assert(sizeof(Record) == 20, "SD card record layout");

MenuEntry* entries[count]{};
Record preference{format, 0, known, known, 0};
unsigned newest = 1;
bool restoring = false;

u32 Checksum(const Record& record) {
    u32 hash = 2166136261u;
    for (u32 word : {record.magic, record.revision, record.knownBits, record.enabledBits}) {
        for (unsigned i = 0; i < 4; ++i, word >>= 8)
            hash = (hash ^ (word & 0xff)) * 16777619u;
    }
    return hash;
}

bool Read(File& file, unsigned slot, Record& record) {
    const u32 offset = slot * sizeof(Record);
    return file.Seek(offset, File::SET) == File::SUCCESS &&
           file.Read(&record, sizeof(record)) == File::SUCCESS &&
           file.Tell() == offset + sizeof(record) &&
           record.magic == format && !(record.enabledBits & ~record.knownBits) &&
           record.checksum == Checksum(record);
}

bool Save() {
    Record next = preference;
    ++next.revision;
    next.checksum = Checksum(next);
    // Alternate slots so a short write leaves the prior complete record readable.
    const unsigned slot = newest ^ 1u;
    const u32 offset = slot * sizeof(Record);
    File file;
    if (File::Open(file, settingsPath, File::RWC | File::SYNC) != File::SUCCESS)
        return false;
    const bool written = file.Seek(offset, File::SET) == File::SUCCESS &&
                         file.Write(&next, sizeof(next)) == File::SUCCESS &&
                         file.Tell() == offset + sizeof(next);
    if (file.Close() != File::SUCCESS || !written)
        return false;
    newest = slot;
    preference = next;
    return true;
}

}

void Track(Id id, MenuEntry* entry, bool available) {
    if (Startup126::blocked & (1u << static_cast<unsigned>(id))) available=false;
    entry->CanBeSelected(available);
    if (available)
        entries[static_cast<unsigned>(id)] = entry;
}

void Changed(MenuEntry* entry, bool enabled) {
    if (restoring)
        return;
    for (unsigned i = 0; i < count; ++i) {
        if (entries[i] != entry)
            continue;
        u32 bits = 1u << i;
        if (i == static_cast<unsigned>(Id::Whetstone))
            bits = whetstoneBits;
        if (i == static_cast<unsigned>(Id::TrackingAndCapture))
            bits = trackingBits;
        preference.enabledBits = (preference.enabledBits & ~bits) | (enabled ? bits : 0);
        if (!Save())
            entry->Name() += " (save failed)";
        return;
    }
}

namespace {
constexpr char legacySettingsPath[] = "/luma/plugins/000400000011D700/MH4GMods-v1.1.4-switches.bin";
constexpr u32 legacyDamage = 1u << 15;
constexpr u32 sharedSettings = legacyDamage - 1;
constexpr u32 damage = 1u << static_cast<unsigned>(Id::DamageDisplay);

bool ReadLatest(const char* path, Record& selected, unsigned& newestSlot) {
    File file;
    if (File::Open(file, path, File::READ) != File::SUCCESS)
        return false;
    bool found = false;
    for (unsigned slot = 0; slot < 2; ++slot) {
        Record record{};
        if (Read(file, slot, record) &&
            (!found || static_cast<s32>(record.revision - selected.revision) > 0)) {
            newestSlot = slot;
            selected = record;
            found = true;
        }
    }
    file.Close();
    return found;
}

void LoadPreferences() {
    static bool loaded = false;
    if (loaded) return;
    loaded = true;
    preference = {format, 0, 0, 0, 0};
    ReadLatest(settingsPath, preference, newest);
    // P7 stored damage at 18. Test.8 uses 18 for sharpness and reserves 21.
    if (preference.knownBits == ((1u << 19) - 1)) {
        constexpr u32 old = 1u << 18;
        const bool on = (preference.enabledBits & old) != 0;
        preference.enabledBits = (preference.enabledBits & ~old) | (on ? damage : 0);
        preference.knownBits = (preference.knownBits & ~old) | damage;
    }
    const u32 missing = (sharedSettings | damage) & ~preference.knownBits;
    Record legacy{};
    unsigned legacySlot = 0;
    if (missing && ReadLatest(legacySettingsPath, legacy, legacySlot)) {
        // The official QoL file uses bit 15 for Advanced Quests.
        const u32 available = (legacy.knownBits & sharedSettings) |
                              ((legacy.knownBits & legacyDamage) ? damage : 0);
        const u32 enabled = (legacy.enabledBits & sharedSettings) |
                            ((legacy.enabledBits & legacyDamage) ? damage : 0);
        const u32 migrate = missing & available;
        preference.knownBits |= migrate;
        preference.enabledBits |= enabled & migrate;
    }
    // Older 24-bit records predate the paired Q20/Q21 settings. A genuine
    // Q20 off choice always carries both known bits and must be respected.
    if ((preference.knownBits & 0x3fffffffu) == 0x00ffffffu)
        preference.knownBits &= ~(1u << static_cast<unsigned>(Id::TargetCycle));
    preference.enabledBits |= known & ~preference.knownBits;
    preference.knownBits |= known;
    // Keep an explicit OFF from either old switch when upgrading to the combined switch.
    for (u32 bits : {whetstoneBits, trackingBits}) {
        if ((preference.enabledBits & bits) != bits)
            preference.enabledBits &= ~bits;
    }
}
}

bool Wants(Id id) {
    LoadPreferences();
    return preference.enabledBits & (1u << static_cast<unsigned>(id));
}

void Restore() {
    LoadPreferences();
    restoring = true;
    for (unsigned i = 0; i < count; ++i) {
        MenuEntry* entry = entries[i];
        if (entry && (preference.enabledBits & (1u << i)))
            entry->GetMenuFunc()(entry);
    }
    restoring = false;
}

}
