#include "replay_frame.hpp"

namespace QoL {
namespace Q19Retreat {
using namespace CTRPluginFramework;

namespace {
constexpr u32 ownerUpdateSite = 0x00936a14;
constexpr u32 ownerUpdate = 0x008f7d44;
constexpr u32 spawnTickSite = 0x00678b20;
constexpr u32 spawnTick = 0x00673810;
constexpr u32 spawnEntry = 0x00677060;
constexpr u32 spawnPublishSite = 0x00679ab0;
constexpr u32 retireRecordSite = 0x0091ec48;
constexpr u32 rosterReset = 0x00678ff8;
constexpr u32 localExitEndSite = 0x0085eb7c;
constexpr u32 localExitEnd = 0x008fb2f8;
constexpr u32 hermitaurBuriedSite = 0x008e8310;
constexpr u32 hermitaurBuriedRetire = 0x008e8448;
constexpr u32 markRetired = 0x008fe924;
constexpr u32 selectScript = 0x00926c7c;
constexpr u32 selectAction = 0x0093755c;
constexpr u32 selectTarget = 0x009003f4;
constexpr u32 setTargetPosition = 0x009168c8;
constexpr u32 resolveAreaRequest = 0x0091f91c;
constexpr u32 managerRoot = 0x00f12214;
constexpr u32 hunterRoot = 0x0106c3f4;
constexpr u32 spawnRecords = 0x0108f6e0;
constexpr unsigned spawnRecordSize = 0x80;
constexpr unsigned spawnRecordCount = 0x80;
constexpr unsigned rosterSize = 32;
constexpr u8 offMap = 0xfe;
constexpr u8 noRoute = 0xff;
constexpr u8 localExitTarget = 6;
constexpr u16 noAction = 0xffff;
constexpr u8 hermitaurSpecies = 0x6d;
constexpr u16 hermitaurBuriedAction = 0x1107;
constexpr u8 terrainRetryLimit = 2;

Hook ownerUpdateHook, spawnTickHook, spawnEntryHook, resetHook, localExitEndHook;
Hook spawnPublishHook, retireRecordHook, hermitaurBuriedHook;
std::atomic<bool> enabled{false};
std::atomic<bool> outstandingScript{false};
std::atomic_flag busy = ATOMIC_FLAG_INIT;

struct Room {
    u8 leader = 0;
    bool pressure = false;
};

struct Actor {
    u32 owner, state;
    u16 key;
    u8 species, area;
};

enum class ExitProgress : u8 { None, ScriptRequested, NativeExit, Local3E, Retry, AreaRetry, AreaScriptRequested };

bool IsScriptPending(ExitProgress progress) {
    return progress == ExitProgress::ScriptRequested || progress == ExitProgress::AreaScriptRequested;
}

struct ExitAttempt {
    Actor actor;
    ExitProgress progress;
    u8 interruptedArea;
    u16 retriedAction;
    u8 terrainRestarts;
    bool terrainInterrupted;
};
static_assert(sizeof(ExitAttempt) == 20, "Q19 attempt layout");

struct RetiredSpawn {
    u16 key;
    u8 species, area;
};

Room rooms[offMap]{};
ExitAttempt attempts[rosterSize]{};
RetiredSpawn retiredSpawns[spawnRecordCount]{};
u32 currentManager = 0;
unsigned lastSpawnRecord = spawnRecordCount;

struct ExitRoute {
    u8 species, program, entry, opcode, group, action;
    u16 movementAction;
};

// A script entry retains route selection and movement. The action column is the
// stock retirement command for selectors with a direct exit or a local fallback.
constexpr ExitRoute routes[] = {
    {0x33, noRoute, 0, 0, 0x01, 0x07, noAction},
    {0x34, 0x01, 0x15, 0x2a, 0x02, 0x17, 0x1f02},
    {0x35, 0x01, 0x15, 0x2a, 0x02, 0x17, 0x1f02},
    {0x36, 0x01, 0x15, 0x2a, 0x02, 0x17, 0x1f02},
    {0x37, 0x01, 0x15, 0x2a, 0x02, 0x17, 0x1f02},
    {0x38, 0x00, 0x19, 0x2a, 0x01, 0x08, 0x0203},
    {0x39, 0x00, 0x0f, 0x2a, 0x01, 0x0b, 0x0b02},
    {0x3a, 0x00, 0x12, 0x2a, 0x02, 0x17, 0x1703},
    {0x3b, 0x00, 0x12, 0x2a, 0x02, 0x17, 0x1703},
    {0x3c, 0x00, 0x12, 0x2a, 0x02, 0x17, 0x1703},
    {0x3d, noRoute, 0, 0, 0x03, 0x1a, noAction},
    {0x3e, 0x00, 0x06, 0x40, 0x06, 0x0f, noAction},
    {0x3f, noRoute, 0, 0, 0x01, 0x07, noAction},
    {0x40, 0x01, 0x09, 0x2a, 0x02, 0x10, 0x0a02},
    {0x41, noRoute, 0, 0, 0x01, 0x0e, noAction},
    {0x42, noRoute, 0, 0, 0x01, 0x0e, noAction},
    {0x43, noRoute, 0, 0, 0x01, 0x0b, noAction},
    {0x44, noRoute, 0, 0, 0x03, 0x0e, noAction},
    {0x45, noRoute, 0, 0, 0x03, 0x0e, noAction},
    {0x46, noRoute, 0, 0, 0x03, 0x0e, noAction},
    {0x47, noRoute, 0, 0, 0x03, 0x0e, noAction},
    {0x48, noRoute, 0, 0, 0x01, 0x0d, noAction},
    {0x49, noRoute, 0, 0, 0x06, 0x06, noAction},
    {0x4a, noRoute, 0, 0, 0x06, 0x06, noAction},
    {0x4b, noRoute, 0, 0, 0x06, 0x06, noAction},
    {0x4c, noRoute, 0, 0, 0x06, 0x06, noAction},
    {0x6a, 0x00, 0x10, 0x40, 0x01, 0x17, 0x2b05},
    {hermitaurSpecies, noRoute, 0, 0, 0x07, 0x07, noAction},
    {0x76, 0x01, 0x09, 0x2a, 0x02, 0x0e, 0x0f02},
};
static_assert(sizeof(routes) / sizeof(routes[0]) == 29, "Q19 selector coverage");

const ExitRoute* FindExitRoute(u8 species) {
    for (const auto& route : routes) {
        if (route.species == species) return &route;
    }
    return nullptr;
}

template<typename T>
T Read(u32 address, u32 offset = 0) {
    return *reinterpret_cast<volatile const T*>(address + offset);
}

void WriteByte(u32 address, u32 offset, u8 value) {
    *reinterpret_cast<volatile u8*>(address + offset) = value;
}

bool Q19Heap(u32 address, unsigned span) {
    return address >= 0x08000000 && address <= 0x10000000 - span && (address & 3) == 0;
}

bool ScriptMemory(u32 address, unsigned span) {
    // EMC programs can be loaded in the game heap or the linear heap.
    return (address >= 0x08000000 && address <= 0x10000000 - span) ||
        (address >= 0x30000000 && address <= 0x40000000 - span);
}

constexpr bool Q19IsSmall(u8 species) {
    // Gargwa (0x32) leave on their own, even before hunter lock. Keep their spawn clock native too.
    return (species >= 0x33 && species <= 0x4c) ||
        species == 0x6a || species == hermitaurSpecies || species == 0x76;
}

constexpr bool Q19IsLarge(u8 species) {
    return (species > 0 && species <= 0x31) ||
        (species >= 0x4d && species <= 0x50) || species == 0x52 ||
        (species >= 0x58 && species <= 0x67) || species == 0x69 ||
        species == 0x6b || species == 0x6c || species == 0x6e ||
        (species >= 0x70 && species <= 0x75) || (species >= 0x77 && species <= 0x7a);
}

u8 Q19PackLeader(u8 species) {
    switch (species) {
    case 0x38:
    case 0x39: return 0x0f;
    case 0x3a: return 0x10;
    case 0x3b: return 0x0d;
    case 0x3c: return 0x0e;
    default: return 0;
    }
}

void ClearRooms() {
    for (auto& room : rooms) room = {};
    lastSpawnRecord = spawnRecordCount;
}

void ClearQ19State() {
    ClearRooms();
    for (auto& attempt : attempts) attempt = {};
    for (auto& spawn : retiredSpawns) spawn = {};
    outstandingScript.store(false, std::memory_order_release);
    currentManager = 0;
}

void RefreshPendingScripts() {
    bool pending = false;
    for (const auto& attempt : attempts) pending |= IsScriptPending(attempt.progress);
    outstandingScript.store(pending, std::memory_order_release);
}

u8 HunterArea() {
    const u32 hunter = Read<u32>(hunterRoot);
    if (!Q19Heap(hunter, 0xe34) || Read<u32>(hunter) != 0x00e4f8f8) return noRoute;
    const u32 state = Read<u32>(hunter, 0xe30);
    return Q19Heap(state, 12) ? Read<u8>(state, 9) : noRoute;
}

Actor ReadLiveActor(u32 manager, unsigned slot) {
    const u32 owner = Read<u32>(manager, 0x18 + 4 * slot);
    if (!Q19Heap(owner, 0xe2c)) return {};
    const u32 vtable = Read<u32>(owner);
    if (vtable < 0x00e45620 || vtable > 0x00e4a980 || (vtable & 3)) return {};
    const u32 state = Read<u32>(owner, 0xe28);
    if (!Q19Heap(state, 0x798b) || Read<u8>(state, 0x1c2) != slot ||
        !Read<u8>(state, 0x140) || Read<u8>(state, 0x143) >= 2) return {};
    return {owner, state, Read<u16>(state, 0x1c4), Read<u8>(state, 0x1c0), Read<u8>(state, 0x14c)};
}

void RefreshQ19Rooms(u32 manager, u8 hunterArea) {
    for (auto& room : rooms) room.leader = 0;
    for (unsigned slot = 0; slot < rosterSize; ++slot) {
        const Actor actor = ReadLiveActor(manager, slot);
        if (actor.area >= offMap || !Q19IsLarge(actor.species) || Read<s32>(actor.state, 0x3e8) <= 0) continue;
        Room& room = rooms[actor.area];
        if (!room.leader) room.leader = actor.species;
        else if (room.leader != actor.species) room.leader = noRoute;
        if (actor.area == hunterArea && Read<u8>(actor.state, 0x34c) == 1 &&
            Read<u8>(actor.state, 0x278) == 1 && Read<u8>(actor.state, 0x27e) < 4)
            room.pressure = true;
    }
    for (auto& room : rooms) if (!room.leader) room.pressure = false;
}

bool RetreatRequired(u8 area, u8 species) {
    return area < offMap && Q19IsSmall(species) && rooms[area].pressure &&
        Q19PackLeader(species) != rooms[area].leader;
}

bool LockQ19(u32 manager, bool finishPending = false) {
    if ((!enabled.load(std::memory_order_acquire) && !finishPending) || !Q19Heap(manager, 0x9c) ||
        manager != Read<u32>(managerRoot) || busy.test_and_set(std::memory_order_acquire)) return false;
    if (!enabled.load(std::memory_order_acquire) && !finishPending) {
        busy.clear(std::memory_order_release);
        return false;
    }
    if (manager != currentManager) {
        ClearQ19State();
        currentManager = manager;
    }
    return true;
}

void UnlockQ19() {
    busy.clear(std::memory_order_release);
}

bool SameInstance(const Actor& a, const Actor& b) {
    return a.owner == b.owner && a.state == b.state && a.key == b.key &&
        a.species == b.species;
}

bool SameActor(const Actor& a, const Actor& b) {
    return SameInstance(a, b) && a.area == b.area;
}

bool CanStartExit(u32 state) {
    // Match the ordinary local action admission path and leave an active native
    // transition or a hard reaction to its existing controller.
    return Read<s32>(state, 0x3e8) > 0 && Read<u8>(state, 0x1d9) == 1 && Read<u8>(state, 0x1dd) == 0 &&
        Read<u8>(state, 0x1cf) == 0 && Read<u8>(state, 0x1ca) < 8 &&
        Read<u8>(state, 0x7984) == 0 && Read<u8>(state, 0x798a) == 0 &&
        (Read<u32>(state, 0x1b4) & 9) != 9;
}

bool HasStockScript(u32 state) {
    const u32 table = Read<u32>(state, 0xb04);
    return (table & 3) == 0 && ScriptMemory(table, 4);
}

bool HasExitEntry(u32 state, const ExitRoute& route) {
    const u32 table = Read<u32>(state, 0xb04);
    if ((table & 3) != 0 || !ScriptMemory(table, 4 * (route.program + 1))) return false;
    const u32 program = Read<u32>(table, 4 * route.program);
    if ((program & 3) != 0 || !ScriptMemory(program, 4 * (route.entry + 1))) return false;
    const u32 entry = Read<u32>(program, 4 * route.entry);
    return ScriptMemory(entry, 1) && Read<u8>(entry) == route.opcode;
}

bool HasNativeDeparture(u32 state) {
    return Read<u8>(state, 0x1f2) != 0 || Read<u8>(state, 0x278) == 8 || Read<u8>(state, 0x14c) == offMap;
}

bool CanRoute3E(const Actor& actor) {
    // Mode 4 resolves the stock quest-record destination. Sample it while the
    // request byte is clear, then restore the scratch area bytes.
    constexpr u8 request[] = {4, 0};
    const u8 oldArea = Read<u8>(actor.state, 0x201);
    const u8 oldDestination = Read<u8>(actor.state, 0x202);
    reinterpret_cast<void (*)(u32, const u8*)>(resolveAreaRequest)(actor.owner, request);
    const u8 result = Read<u8>(actor.state, 0x201);
    WriteByte(actor.state, 0x201, oldArea);
    WriteByte(actor.state, 0x202, oldDestination);
    return result < offMap && result != actor.area;
}

bool BeginExitScript(const Actor& actor, const ExitRoute& route) {
    if (!HasExitEntry(actor.state, route)) return false;
    if (actor.species == 0x3e && !CanRoute3E(actor)) return false;
    if (!reinterpret_cast<unsigned (*)(u32, unsigned, unsigned, unsigned)>(selectScript)(
        actor.owner, route.program, route.entry, 0)) return false;
    // Opcode 03 consumes an existing request. Publish the ordinary request once
    // and allow the selected stock script to resolve the destination and action.
    WriteByte(actor.state, 0x1f3, 0);
    WriteByte(actor.state, 0x1f4, noRoute);
    WriteByte(actor.state, 0x1f1, 1);
    return true;
}

bool ExitActionSelected(u32 state, const ExitRoute& route) {
    const u16 action = Read<u16>(state, 0x1ca);
    return action == (route.group | (route.action << 8)) ||
        (route.species == hermitaurSpecies && action == hermitaurBuriedAction);
}

void SelectLocalExitTarget(u32 owner) {
    // Match the stock target change when an off-map route runs out.
    reinterpret_cast<void (*)(u32, unsigned, unsigned, unsigned, unsigned)>(selectTarget)(owner, localExitTarget, offMap, 0, 0);
}

ExitProgress BeginExitAction(const Actor& actor, const ExitRoute& route, bool finishAfterTerrain) {
    if (ExitActionSelected(actor.state, route)) return ExitProgress::NativeExit;
    reinterpret_cast<void (*)(u32, unsigned, unsigned, unsigned)>(selectAction)(
        actor.owner, route.group, route.action, 0);
    if (!ExitActionSelected(actor.state, route)) return ExitProgress::Retry;
    if (finishAfterTerrain && actor.species == 0x40) {
        // Kelbi's terminal action uses the target position for its remaining step.
        if (Read<u8>(actor.state, 0x278) != localExitTarget) SelectLocalExitTarget(actor.owner);
        reinterpret_cast<void (*)(u32, u32, unsigned)>(setTargetPosition)(actor.owner, actor.state + 0x198, 0);
    }
    return actor.species == 0x3e ? ExitProgress::Local3E : ExitProgress::NativeExit;
}

bool ScriptAtEnd(u32 state) {
    const u32 cursor = Read<u32>(state, 0xb08);
    return cursor == 0 || (ScriptMemory(cursor, 1) && Read<u8>(cursor) == 0xff);
}

bool MatchesRequest(u32 state, u8 transition) {
    return Read<u8>(state, 0x1f1) == 1 && Read<u8>(state, 0x1f2) == transition &&
        Read<u8>(state, 0x1f3) == 0 && Read<u8>(state, 0x1f4) == noRoute;
}

bool ReleaseRequest(u32 state, u8 transition = 0) {
    if (!MatchesRequest(state, transition)) return false;
    WriteByte(state, 0x1f1, 0);
    if (transition != 0) WriteByte(state, 0x1f2, 0);
    return true;
}

bool AtActionBoundary(const Actor& actor, u16 action) {
    return (action & 0xff) == 0 || Read<u8>(actor.state, 0x144) == 0 ||
        (Read<u16>(actor.owner, 0x246) & 4) != 0;
}

bool TerrainInterruptAction(u8 species, u16 action) {
    const u8 group = action & 0xff;
    const u8 index = action >> 8;

    // Terrain callbacks can replace the exit script while its request remains armed.
    const bool groundMove = group == 3 && index <= 2;
    switch (species) {
    case 0x38: return groundMove || action == 0x0901 || action == 0x0a01;
    case 0x39: return (group == 3 && index >= 3 && index <= 5) || action == 0x0c01 || action == 0x0d01;
    case 0x3a:
    case 0x3b:
    case 0x3c: return (group == 3 && index >= 0x14 && index <= 0x16) || action == 0x1507 || action == 0x0201;
    case 0x3e: return action == 0x0003 || action == 0x0203 || action == 0x0603;
    case 0x40: return groundMove || action == 0x0201;
    case 0x6a: return groundMove;
    default: return false;
    }
}

bool StockExitProgram(u32 state, const ExitRoute& route) {
    const u8 program = Read<u8>(state, 0xb0c);
    return program == 2 || program == 0x12 ||
        (program == route.program && Read<u8>(state, 0xb0d) == route.entry);
}

bool StockExitInProgress(const Actor& actor, const ExitRoute& route, u16 action, bool staleMoveTarget) {
    const u32 state = actor.state;
    const u8 target = Read<u8>(state, 0x278);
    // The stock area-boundary handler can still finish the crossing after losing its target.
    if ((target == 8 && !staleMoveTarget) || target == 9 ||
        (Read<u8>(state, 0x1ee) == 1 && Read<u8>(state, 0x1ef) == 1 && Read<u8>(state, 0x1f0) == 1) ||
        (StockExitProgram(state, route) && !ScriptAtEnd(state)) ||
        action == route.movementAction || ExitActionSelected(state, route)) return true;
    switch (actor.species) {
    case 0x38: return action == 0x0701 || action == 0x0b01;
    case 0x39: return action == 0x0a01 || action == 0x0e01;
    case 0x6a: return action == 0x0305 || action == 0x1a05 || action == 0x2905 || action == 0x2c05;
    default: return false;
    }
}

bool StockExitRouteOrigin(u32 state, const ExitRoute& route) {
    return Read<u8>(state, 0xb50) == route.program && Read<u8>(state, 0xb51) == route.entry;
}

void RecoverInterruptedRequest(const Actor& actor, ExitAttempt& attempt) {
    if (!IsScriptPending(attempt.progress) || actor.area != attempt.actor.area) return;
    const ExitRoute* route = FindExitRoute(actor.species);
    if (!route) return;
    const u32 state = actor.state;
    const u8 destination = Read<u8>(state, 0x201);
    const u8 resolved = Read<u8>(state, 0x202);
    if (!MatchesRequest(state, 1) || destination == noRoute ||
        destination == actor.area || resolved == noRoute) {
        attempt.interruptedArea = noRoute;
        attempt.terrainInterrupted = false;
        return;
    }
    const bool localTerrainRoute = attempt.progress == ExitProgress::ScriptRequested &&
        destination == offMap && resolved == offMap &&
        (actor.species == 0x38 || actor.species == 0x39 || actor.species == 0x40);
    const u16 action = Read<u16>(state, 0x1ca);
    const bool terrain = TerrainInterruptAction(actor.species, action);
    if (terrain || (action & 0xff) == 0x0a) {
        attempt.terrainInterrupted = localTerrainRoute &&
            (terrain || (attempt.terrainInterrupted && attempt.interruptedArea == destination));
        attempt.interruptedArea = destination;
        return;
    }
    if (attempt.interruptedArea != destination) {
        attempt.interruptedArea = noRoute;
        attempt.terrainInterrupted = false;
        return;
    }
    const bool terrainRetry = localTerrainRoute && attempt.terrainInterrupted;
    if (terrainRetry && Read<u8>(state, 0x1ee) != 0) return;
    const bool staleMoveTarget = terrainRetry && Read<u8>(state, 0x278) == 8 &&
        !StockExitProgram(state, *route) && StockExitRouteOrigin(state, *route);
    if (StockExitInProgress(actor, *route, action, staleMoveTarget) || !CanStartExit(state) ||
        !AtActionBoundary(actor, action) || !ReleaseRequest(state, 1)) return;
    if (staleMoveTarget) SelectLocalExitTarget(actor.owner);
    const bool keepAreaRoute = destination < offMap || attempt.progress == ExitProgress::AreaScriptRequested;
    attempt.progress = keepAreaRoute ? ExitProgress::AreaRetry : ExitProgress::Retry;
    attempt.interruptedArea = noRoute;
    attempt.retriedAction = noAction;
    attempt.terrainInterrupted = false;
    if (terrainRetry && attempt.terrainRestarts < terrainRetryLimit) ++attempt.terrainRestarts;
}

void UpdateRetreat(u32 manager, const Actor& actor, ExitAttempt& attempt) {
    if (!SameActor(actor, attempt.actor)) attempt = {actor, ExitProgress::None, noRoute, noAction, 0, false};
    const ExitRoute* route = FindExitRoute(actor.species);
    if (!route) return;

    const u32 state = actor.state;
    const bool departing = HasNativeDeparture(state) || Read<u8>(state, 0x7984) != 0 ||
        Read<u8>(state, 0x798a) != 0;
    if (attempt.progress == ExitProgress::NativeExit || attempt.progress == ExitProgress::Local3E) {
        if (departing || ExitActionSelected(state, *route)) return;
        attempt.progress = ExitProgress::Retry;
    }

    const bool scriptPending = IsScriptPending(attempt.progress);
    const bool keepAreaRoute = attempt.progress == ExitProgress::AreaRetry ||
        attempt.progress == ExitProgress::AreaScriptRequested;
    const u16 action = Read<u16>(state, 0x1ca);
    bool restartScript = false;
    if (scriptPending) {
        if (departing || (attempt.terrainInterrupted && TerrainInterruptAction(actor.species, action))) return;
        if (actor.species != 0x3e && ExitActionSelected(state, *route)) {
            attempt.progress = ExitProgress::NativeExit;
            return;
        }
        if (Read<u8>(state, 0xb0c) == route->program && Read<u8>(state, 0xb0d) == route->entry) {
            if (!ScriptAtEnd(state)) return;
        } else {
            restartScript = true;
        }
    }

    const bool retry = attempt.progress == ExitProgress::Retry || keepAreaRoute || restartScript;
    const bool finishAfterTerrain = attempt.terrainRestarts >= terrainRetryLimit;
    const bool fallback = !keepAreaRoute && (finishAfterTerrain || (scriptPending && !restartScript));
    // Linked Konchu use the same entry to start their scripted death sequence.
    const bool linkedKonchu = actor.species >= 0x49 && actor.species <= 0x4c && Read<u32>(state, 0x38) != 0;
    const bool portalInProgress = finishAfterTerrain &&
        (Read<u8>(state, 0x278) == 9 || Read<u8>(state, 0x1ee) != 0);
    const bool ready = !departing && !linkedKonchu && !portalInProgress && CanStartExit(state) && HasStockScript(state) &&
        (scriptPending || Read<u8>(state, 0x1f1) == 0);
    // The stock motion-end check reads bit 2 at owner+0x246. A neutral
    // action or an action about to start can also yield to a retry.
    const bool boundary = AtActionBoundary(actor, action);
    if (!ready || (retry && !boundary)) {
        if (retry) attempt.retriedAction = noAction;
        return;
    }
    if (retry && attempt.retriedAction == action) return;

    RefreshQ19Rooms(manager, actor.area);
    if (!RetreatRequired(actor.area, actor.species)) return;
    if (retry) attempt.retriedAction = action;

    if (scriptPending && Read<u8>(state, 0x1f1) && !ReleaseRequest(state)) {
        attempt.progress = keepAreaRoute ? ExitProgress::AreaRetry : ExitProgress::Retry;
        attempt.retriedAction = action;
        return;
    }
    if (!fallback && route->program != noRoute && BeginExitScript(actor, *route)) {
        attempt.progress = keepAreaRoute ? ExitProgress::AreaScriptRequested : ExitProgress::ScriptRequested;
        attempt.interruptedArea = noRoute;
        attempt.terrainInterrupted = false;
        outstandingScript.store(true, std::memory_order_release);
    } else if (keepAreaRoute) {
        attempt.progress = ExitProgress::AreaRetry;
    } else {
        attempt.progress = BeginExitAction(actor, *route, finishAfterTerrain);
        if (attempt.progress == ExitProgress::Retry) attempt.retriedAction = action;
    }
}

bool IsSpawnRecord(u32 record) {
    return record >= spawnRecords && record < spawnRecords + spawnRecordCount * spawnRecordSize &&
        ((record - spawnRecords) % spawnRecordSize) == 0 && Read<u8>(record) != 0;
}

bool HoldSpawnRecord(u32 manager, u32 record, bool sceneEntry) {
    if (!IsSpawnRecord(record)) return false;
    const u8 species = Read<u8>(record, 2);
    const u8 area = Read<u8>(record, 0x0a);
    if (!Q19IsSmall(species) || area >= offMap || !LockQ19(manager)) return false;
    const unsigned index = (record - spawnRecords) / spawnRecordSize;
    // The native periodic walker visits records in ascending order. Re-sample
    // at the start of a pass, or for a separate scene-entry load.
    const bool refresh = sceneEntry || index <= lastSpawnRecord;
    if (refresh) RefreshQ19Rooms(manager, HunterArea());
    if (!sceneEntry) lastSpawnRecord = index;

    auto& retired = retiredSpawns[index];
    if (retired.species != 0) {
        if (retired.key != Read<u16>(record, 0x18) || retired.species != species || retired.area != area ||
            Read<u8>(record, 8) != 4 || Read<u8>(record, 0x4c) != 0) {
            retired = {};
        } else if (!rooms[area].leader) {
            // Confirm that no living large monster remains before releasing the wait.
            if (!refresh) RefreshQ19Rooms(manager, HunterArea());
            if (!rooms[area].leader) {
                *reinterpret_cast<volatile u32*>(record + 0x1c) = 0;
                retired = {};
            }
        }
    }
    const bool hold = RetreatRequired(area, species);
    UnlockQ19();
    return hold;
}
}

extern "C" __attribute__((used, noinline))
void Q19OwnerPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->lr = ownerUpdateSite + 4;
    frame->next = ownerUpdate;
    const bool active = enabled.load(std::memory_order_acquire);
    const bool finishPending = outstandingScript.load(std::memory_order_acquire);
    if (!active && !finishPending) return;
    const u32 manager = Read<u32>(managerRoot);
    if (!LockQ19(manager, finishPending)) return;
    const bool mayRetreat = enabled.load(std::memory_order_acquire);
    const u8 area = mayRetreat ? HunterArea() : noRoute;
    const u32 owner = frame->r[0];
    if (Q19Heap(owner, 0xe2c)) {
        const u32 state = Read<u32>(owner, 0xe28);
        if (Q19Heap(state, 0x798b)) {
            const unsigned slot = Read<u8>(state, 0x1c2);
            const Actor actor = slot < rosterSize ? ReadLiveActor(manager, slot) : Actor{};
            if (actor.owner == owner) {
                auto& attempt = attempts[slot];
                const bool hadScript = IsScriptPending(attempt.progress);
                if (!SameInstance(actor, attempt.actor) || (actor.area != attempt.actor.area && actor.area != offMap))
                    attempt = {};
                RecoverInterruptedRequest(actor, attempt);
                if (mayRetreat && Q19IsLarge(actor.species)) RefreshQ19Rooms(manager, area);
                else if (mayRetreat && actor.area == area && RetreatRequired(area, actor.species))
                    UpdateRetreat(manager, actor, attempt);
                else {
                    attempt.retriedAction = noAction;
                    attempt.terrainRestarts = 0;
                }
                if (IsScriptPending(attempt.progress) &&
                    (!mayRetreat || !RetreatRequired(actor.area, actor.species)) &&
                    !HasNativeDeparture(state) && ScriptAtEnd(state)) {
                    ReleaseRequest(state);
                    attempt = {};
                }
                if (hadScript && !IsScriptPending(attempt.progress)) RefreshPendingScripts();
            }
        }
    }
    UnlockQ19();
}

extern "C" __attribute__((used, noinline))
void Q19SpawnTickPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->lr = spawnTickSite + 4;
    frame->next = HoldSpawnRecord(frame->r[0], frame->r[1], false) ? frame->lr : spawnTick;
}

// Both native entries begin with the same push. Replay it before returning to
// the real routine, with the original arguments and link register in place.
#define Q19_REPLAY_INSTRUCTION(name, instruction, continuation) \
    extern "C" __attribute__((naked, used)) void name() { \
        asm volatile(instruction "\nldr pc, [pc, #-4]\n.word " #continuation "\n"); \
    }

Q19_REPLAY_INSTRUCTION(Q19SpawnNativePrologue, "push {r4-r8, lr}", 0x00677064)
Q19_REPLAY_INSTRUCTION(Q19ResetNativePrologue, "push {r4-r8, lr}", 0x00678ffc)
Q19_REPLAY_INSTRUCTION(Q19SpawnPublishNative, "str r4, [r7]", 0x00679ab4)
Q19_REPLAY_INSTRUCTION(Q19RetireRecordNative, "movs r1, r0", 0x0091ec4c)
#undef Q19_REPLAY_INSTRUCTION

extern "C" __attribute__((used, noinline))
void Q19SpawnEntryPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = reinterpret_cast<u32>(&Q19SpawnNativePrologue);
    // Scene-entry loads use the same roster publisher. Both callers already
    // handle a null result by advancing to the next record.
    if ((frame->lr == 0x0066be84 || frame->lr == 0x00675ef4) &&
        HoldSpawnRecord(frame->r[0], frame->r[1], true)) {
        frame->r[0] = 0;
        frame->next = frame->lr;
    }
}

extern "C" __attribute__((used, noinline))
void Q19SpawnPublishPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = reinterpret_cast<u32>(&Q19SpawnPublishNative);
    const unsigned slot = frame->r[5];
    const u32 manager = frame->r[6];
    if (slot >= rosterSize || frame->r[7] != manager + 0x18 + 4 * slot || !LockQ19(manager, true)) return;
    const u32 owner = frame->r[4];
    if (!Read<u32>(frame->r[7]) && Q19Heap(owner, 0xe2c)) {
        const bool hadScript = IsScriptPending(attempts[slot].progress);
        attempts[slot] = {};
        if (hadScript) RefreshPendingScripts();

        const u32 state = Read<u32>(owner, 0xe28);
        if (Q19Heap(state, 0x1c8) && Q19IsSmall(Read<u8>(state, 0x1c0))) {
            const u8 species = Read<u8>(state, 0x1c0);
            const u16 key = Read<u16>(state, 0x1c4);
            for (auto& spawn : retiredSpawns)
                if (spawn.key == key && spawn.species == species) spawn = {};
        }
    }
    UnlockQ19();
}

extern "C" __attribute__((used, noinline))
void Q19RetireRecordPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = reinterpret_cast<u32>(&Q19RetireRecordNative);
    const u32 owner = frame->r[5];
    const u32 record = frame->r[0];
    const u32 manager = Read<u32>(managerRoot);
    if (frame->r[7] != managerRoot || !IsSpawnRecord(record) || !Q19Heap(owner, 0xe2c) || !LockQ19(manager)) return;
    const u32 state = Read<u32>(owner, 0xe28);
    if (Q19Heap(state, 0x798b)) {
        const unsigned slot = Read<u8>(state, 0x1c2);
        const u8 area = Read<u8>(state, 0x14c);
        const u8 species = Read<u8>(state, 0x1c0);
        const u16 key = Read<u16>(state, 0x1c4);
        if (slot < rosterSize && Read<u32>(manager, 0x18 + 4 * slot) == owner && Q19IsSmall(species) &&
            Read<s32>(state, 0x3e8) > 0 && Read<u8>(state, 0x798a) == 0 && Read<u8>(state, 0x7984) == 2) {
            const auto& attempt = attempts[slot];
            // Reason 1 has published the retired actor's spawn record. FE is a stock off-map exit.
            if (SameInstance({owner, state, key, species, area}, attempt.actor) &&
                attempt.progress != ExitProgress::None && attempt.progress != ExitProgress::Retry &&
                attempt.progress != ExitProgress::AreaRetry &&
                (area == attempt.actor.area || area == offMap) &&
                attempt.actor.area < offMap && Read<u8>(record, 2) == species &&
                Read<u16>(record, 0x18) == key && Read<u8>(record, 0x0a) == attempt.actor.area &&
                Read<u8>(record, 0x4c) == 0) {
                retiredSpawns[(record - spawnRecords) / spawnRecordSize] = {key, species, attempt.actor.area};
            }
        }
    }
    UnlockQ19();
}

extern "C" __attribute__((used, noinline))
void Q19ResetPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->next = reinterpret_cast<u32>(&Q19ResetNativePrologue);
    if (!LockQ19(frame->r[0], true)) return;
    ClearQ19State();
    UnlockQ19();
}

extern "C" __attribute__((used, noinline))
void Q19LocalExitEndPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->lr = localExitEndSite + 4;
    frame->next = localExitEnd;
    const u32 manager = Read<u32>(managerRoot);
    if (!LockQ19(manager)) return;
    const u32 owner = frame->r[0];
    if (Q19Heap(owner, 0xe2c)) {
        const u32 state = Read<u32>(owner, 0xe28);
        if (Q19Heap(state, 0x798b)) {
            const unsigned slot = Read<u8>(state, 0x1c2);
            if (slot < rosterSize) {
                const Actor actor = ReadLiveActor(manager, slot);
                auto& attempt = attempts[slot];
                if (actor.owner == owner && actor.species == 0x3e && SameActor(actor, attempt.actor) &&
                    attempt.progress == ExitProgress::Local3E && Read<u8>(state, 0x1ca) == 6 &&
                    Read<u8>(state, 0x1cb) == 0x0f && Read<u8>(state, 0x144) == 2 &&
                    Read<u8>(state, 0x798a) == 0 && !HasNativeDeparture(state)) {
                    // The native action has signaled completion at this call site.
                    attempt.progress = ExitProgress::NativeExit;
                    frame->next = markRetired;
                }
            }
        }
    }
    UnlockQ19();
}

extern "C" __attribute__((used, noinline))
void Q19HermitaurBuriedPolicy(SharedAdapter::ReplayFrame* frame, unsigned) {
    frame->r[1] = 0x79af;
    frame->next = hermitaurBuriedSite + 4;
    const u32 state = frame->r[0];
    if (!Q19Heap(state, 0x79b0) || Read<u8>(state, 0x1c0) != hermitaurSpecies ||
        Read<u16>(state, 0x1ca) != hermitaurBuriedAction || !CanStartExit(state) || HasNativeDeparture(state)) return;
    const unsigned slot = Read<u8>(state, 0x1c2);
    const u32 manager = Read<u32>(managerRoot);
    if (slot >= rosterSize || !LockQ19(manager)) return;
    const Actor actor = ReadLiveActor(manager, slot);
    const auto& attempt = attempts[slot];
    if (actor.owner == frame->r[5] && actor.state == state && SameActor(actor, attempt.actor) &&
        attempt.progress == ExitProgress::NativeExit && actor.area == HunterArea() &&
        RetreatRequired(actor.area, actor.species)) {
        RefreshQ19Rooms(manager, actor.area);
        // The buried loop already has a stock retirement branch.
        if (RetreatRequired(actor.area, actor.species)) frame->next = hermitaurBuriedRetire;
    }
    UnlockQ19();
}

FRAME_REPLAY(Q19OwnerReplay, 0, Q19OwnerPolicy)
FRAME_REPLAY(Q19SpawnTickReplay, 0, Q19SpawnTickPolicy)
FRAME_REPLAY(Q19SpawnEntryReplay, 0, Q19SpawnEntryPolicy)
FRAME_REPLAY(Q19SpawnPublishReplay, 0, Q19SpawnPublishPolicy)
FRAME_REPLAY(Q19RetireRecordReplay, 0, Q19RetireRecordPolicy)
FRAME_REPLAY(Q19RosterResetReplay, 0, Q19ResetPolicy)
FRAME_REPLAY(Q19LocalExitEndReplay, 0, Q19LocalExitEndPolicy)
FRAME_REPLAY(Q19HermitaurBuriedReplay, 0, Q19HermitaurBuriedPolicy)

namespace {
constexpr char q19Name[] = "Small Monster Retreat";

bool AttachQ19() {
    constexpr struct { u32 at, word; } guards[] = {
        {0x00936a10, 0xe1a00004}, {0x00936a18, 0xe1a06000},
        {0x00678b18, 0xe1a01004}, {0x00678b24, 0xe2866001},
        {0x00677064, 0xe1a04001}, {0x00678ffc, 0xe1a05000},
        {0x00679aac, 0x0a0003d6}, {0x00679ab4, 0xe5961098},
        {0x0091ec44, 0xebf55ef8}, {0x0091ec4c, 0x15970000}, {0x0091ec50, 0x1bf54f03},
        {0x0085eb6c, 0xeb02e261}, {0x0085eb74, 0x0a0000ae},
        {0x0087abb4, 0xe5813000}, {0x00878cc8, 0xe5900038}, {0x00878ce4, 0xea02fe58},
        {0x00878cf0, 0xea02170b}, {0x00879ba4, 0xea02faa8},
        {0x008e7b18, 0xea0142cb}, {0x008e8314, 0xe7d11000}, {0x008e8318, 0xe3510001},
        {0x008e831c, 0x0a000049}, {0x008e8448, 0xecbd8b02}, {0x008e8454, 0xea005932},
        {0x008e8554, 0x000079af},
        {0x008fe924, 0xe5901e28}, {0x00926c7c, 0xe280cb03},
        {0x0093755c, 0xe92d40f8}, {0x0091f91c, 0xe92d41f0},
        {0x009003f4, 0xe92d47f0}, {0x009185d8, 0xe5c81000},
        {0x00919a78, 0xe5901b58}, {0x00919a88, 0x0a00000e}, {0x00919ae0, 0xebff9a43},
        {0x00910f90, 0xe5d001ee}, {0x0092a8cc, 0xe5c32b4c}, {0x0092a8e4, 0xe5c23b50},
        {0x0092a8f0, 0xe5c23b51}, {0x0092f184, 0xe5840b58},
        {0x00917434, 0xeaff9d3a}, {0x008447b0, 0xea02e85b}, {0x0084e940, 0xea02bff7}, {0x00851aa8, 0xea02b39d},
        {0x009168c8, 0xe92d40f0}, {0x008f7ea8, 0xeb007a86}, {0x00924268, 0x00925020},
        {0x009241f8, 0xe5910000}, {0x0092420c, 0xe5840008},
        {0x0091747c, 0xe92d41f0}, {0x00927fa0, 0xed941a00},
        {0x00aeebc4, 0xe2800d09}, {0x00aeebc8, 0xea07da13},
        {0x00ce541c, 0xe1d000b6}, {0x00ce5420, 0xe2100004},
    };
    for (const auto& guard : guards)
        if (!SharedAdapter::NativeWord(guard.at, guard.word)) return false;

    const struct { Hook* hook; u32 at, word, replay; } hooks[] = {
        {&ownerUpdateHook, ownerUpdateSite, 0xebff04ca, reinterpret_cast<u32>(&Q19OwnerReplay)},
        {&spawnTickHook, spawnTickSite, 0xebffeb3a, reinterpret_cast<u32>(&Q19SpawnTickReplay)},
        {&spawnEntryHook, spawnEntry, 0xe92d41f0, reinterpret_cast<u32>(&Q19SpawnEntryReplay)},
        {&spawnPublishHook, spawnPublishSite, 0xe5874000, reinterpret_cast<u32>(&Q19SpawnPublishReplay)},
        {&retireRecordHook, retireRecordSite, 0xe1b01000, reinterpret_cast<u32>(&Q19RetireRecordReplay)},
        {&resetHook, rosterReset, 0xe92d41f0, reinterpret_cast<u32>(&Q19RosterResetReplay)},
        {&localExitEndHook, localExitEndSite, 0xeb0271dd, reinterpret_cast<u32>(&Q19LocalExitEndReplay)},
        {&hermitaurBuriedHook, hermitaurBuriedSite, 0xe59f123c, reinterpret_cast<u32>(&Q19HermitaurBuriedReplay)},
    };
    for (const auto& item : hooks)
        if (!item.hook->IsEnabled() && !SharedAdapter::NativeWord(item.at, item.word)) return false;
    for (const auto& item : hooks)
        if (!SharedAdapter::AttachReplay(*item.hook, item.at, item.word, item.replay)) return false;
    return true;
}

void ToggleQ19(MenuEntry* entry) {
    const bool enable = !enabled.load(std::memory_order_acquire);
    if (enable && !AttachQ19()) {
        entry->Name() = std::string(q19Name) + " [OFF] (hook refused)";
        return;
    }
    if (enable) {
        if (busy.test_and_set(std::memory_order_acquire)) return;
        ClearRooms();
        enabled.store(true, std::memory_order_release);
        UnlockQ19();
    } else {
        enabled.store(false, std::memory_order_release);
    }
    entry->Name() = std::string(q19Name) + (enable ? " [ON]" : " [OFF]");
    FeatureSettings::Changed(entry, enable);
}
}

void AppendSmallMonsterRetreat(MenuFolder& menu, bool nativePreimages) {
    auto* entry = new MenuEntry(std::string(q19Name) + " [OFF]", nullptr, ToggleQ19,
        "Small monsters retreat from combat. Survivors can return after the last large monster leaves or dies. Packs stay with their own leader. Gargwa keep their normal behavior.");
    FeatureSettings::Track(FeatureSettings::Id::SmallMonsterRetreat, entry, nativePreimages);
    menu.Append(entry);
}
}
}
