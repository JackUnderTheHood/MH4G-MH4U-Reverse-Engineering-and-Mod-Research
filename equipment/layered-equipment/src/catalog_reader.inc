// Included inside Western. Only the native appearance page loads a catalog.
// One aligned slot keeps returned strings stable until the next language change.
namespace Catalog {
constexpr unsigned count = 8468;
constexpr unsigned capacity = 278308;
struct File { const char* path; unsigned size, hash; };
constexpr File files[] = {
    {"eng/data/tm5_names.dat", 246408u, 0x9d330896u},
    {"fre/data/tm5_names.dat", 261960u, 0x68a4fa10u},
    {"spa/data/tm5_names.dat", 278308u, 0xb168fde4u},
    {"ger/data/tm5_names.dat", 273100u, 0x0d48aff4u},
    {"ita/data/tm5_names.dat", 270480u, 0x6ecf2668u}
};
constexpr unsigned api[] = { 0x00cfca8cu, 0x0064c6b0u, 0x0064c82cu, 0x0064c714u, 0x0064e68cu };
constexpr unsigned guards[] = { 0xe92d4070u, 0xe92d41f0u, 0xe5d01008u, 0xe92d4010u, 0xe92d4010u };
struct Table {
    unsigned magic, format, locale, entries;
    unsigned offsets[count];
    char16_t pool[(capacity-16-4*count)/2];
};
static_assert(sizeof(Table)==capacity && sizeof(files)/sizeof(*files)==languages);
alignas(32) static Table cache;
static unsigned active;

static bool Valid(const File& file, unsigned language) {
    if (cache.magic != 0x4e354d54u || cache.format != 1 ||
        cache.locale != language || cache.entries != count) return false;
    const unsigned chars = (file.size-16-4*count)/2;
    if (!chars || cache.pool[chars-1]) return false;
    for (unsigned offset : cache.offsets)
        if (offset >= chars || !cache.pool[offset]) return false;
    unsigned hash = 2166136261u;
    const auto* raw = reinterpret_cast<const unsigned char*>(&cache);
    for (unsigned i=0; i<file.size; i+=4) {
        unsigned word;
        __builtin_memcpy(&word,raw+i,4);
        hash = (hash ^ word) * 16777619u;
    }
    return hash == file.hash;
}
}

extern "C" __attribute__((noinline)) bool LoadEquipmentNames(unsigned lang) {
    using namespace Catalog;
    if (!lang || lang > languages) return false;
    if (active == lang) return true;
    active = 0;
    for (unsigned i=0; i<5; ++i)
        if (*reinterpret_cast<const volatile unsigned*>(api[i]) != guards[i]) return false;
    const File& spec = files[lang-1];
    if (spec.size > capacity || spec.size <= 16+4*count || (spec.size&3)) return false;
    auto* file = reinterpret_cast<void* (*)()>(api[0])();
    if (!file) return false;
    const bool ok = reinterpret_cast<int (*)(void*,const char*,unsigned)>(api[1])(file,spec.path,0x11)==1 &&
        reinterpret_cast<unsigned (*)(void*)>(api[2])(file)==spec.size &&
        reinterpret_cast<unsigned (*)(void*,void*,unsigned)>(api[3])(file,&cache,spec.size)==spec.size;
    reinterpret_cast<void (*)(void*)>(api[4])(file);
    if (!ok || !Valid(spec,lang)) return false;
    active = lang;
    return true;
}

struct NameRef {
    unsigned short id;
    Text operator[](unsigned slot) const {
        if (!id || id > Catalog::count || slot >= languages || Catalog::active != slot+1) return nullptr;
        return Catalog::cache.pool + Catalog::cache.offsets[id-1];
    }
};

static Text CatalogError(unsigned lang) {
    static constexpr Text errors[] = {
        u"Check name file", u"Vérifier les noms", u"Revisar nombres",
        u"Namensdatei prüfen", u"Verifica i nomi"
    };
    return errors[lang && lang <= languages ? lang-1 : 0];
}
