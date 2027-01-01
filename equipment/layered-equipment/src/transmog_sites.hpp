#pragma once

#include <CTRPluginFramework.hpp>

extern "C" {
void HallPaletteHook();
void BindAppearanceHook();
void RegisterHallHook();
void CountAppearanceHook();
void SelectAppearanceHook();
void ReleaseAppearanceHook();
void EquipmentInputHook();
void CatalogInputHook();
void ReleaseEquipmentHook();
void AvatarModelHook();
void AppearanceHelpHook();
void EquipmentClockHook();
void EquipmentStatusHook();
void EquipmentHeaderHook();
void EquipmentBoxIconHook();
void EquipmentBoxNameHook();
void HallBoxLayoutHook();
void SlotPreviewHook();
void HunterEditSelectHook();
void HunterEditPreviewHook();
void HunterEditFinishHook();
void LocalAvatarHook();
void PresetRestoreHook();
void PigmentModelHook();
void PigmentDefaultHook();
void PigmentSwatchHook();
void FieldArmorHook();
void AppearanceGuardHook();
void WeaponModelHook();
void EquipmentDetailsHook();
extern bool transmogEnabled;
}

namespace CTRPluginFramework {
namespace {
constexpr u64 titleId = 0x000400000011d700ULL;

struct HookSite {
    u32 address;
    u32 original[2];
    void (*target)();
};

extern "C" void LobbyCapacityHook();
extern "C" void PresetRowsHook();
const HookSite sites[] = {
    {0x00bf5f88, {0xec900a0a, 0xe28d0008}, LobbyCapacityHook},
    {0x00a67640, {0xe28ddfdd, 0xe8bd8ff0}, PresetRowsHook},
    {0x00583910, {0xe5c40826, 0xe59f1190}, HallPaletteHook},
    {0x00bf6430, {0xe6ff0076, 0xe1c704b2}, RegisterHallHook},
    {0x00a2f8ec, {0xe3a03001, 0xe3a01000}, BindAppearanceHook},
    {0x00a2fa58, {0xe3a00001, 0xe5c40009}, CountAppearanceHook},
    {0x009b36dc, {0xe3500001, 0xe320f000}, SelectAppearanceHook},
    {0x00a3ebfc, {0xe2810b05, 0xe2800f79}, ReleaseAppearanceHook},
    {0x00a08a28, {0xe59d000c, 0xe3a02001}, CatalogInputHook},
    {0x00a08a9c, {0xe59d000c, 0xe3a01010}, EquipmentInputHook},
    {0x00573dc4, {0xe92d5ff0, 0xe1a05000}, ReleaseEquipmentHook},
    {0x00af39cc, {0xe2012001, 0xe1a01007}, AvatarModelHook},
    {0x002ec1d4, {0xe1a02001, 0xe52de004}, WeaponModelHook},
    {0x005d0ef8, {0xe1d500b2, 0xe3500000}, EquipmentDetailsHook},
    {0x005d0c14, {0xe5d40000, 0xe3500000}, EquipmentClockHook},
    {0x00580480, {0xe3540000, 0xe320f000}, EquipmentStatusHook},
    {0x00274984, {0xe2410001, 0xe3500005}, EquipmentHeaderHook},
    {0x005734a4, {0xe59a000c, 0xe59d2050}, EquipmentBoxIconHook},
    {0x005737fc, {0xe1d61bb4, 0xe3110006}, EquipmentBoxNameHook},
    {0x005745e4, {0xe92d41f0, 0xe3510008}, HallBoxLayoutHook},
    {0x00bc7648, {0xe5d001d0, 0xe3500000}, HunterEditSelectHook},
    {0x00b641d8, {0xe92d4fff, 0xe24dd014}, HunterEditPreviewHook},
    {0x00b62774, {0xe92d4ff8, 0xe1a08000}, HunterEditFinishHook},
    {0x00bc699c, {0xe5d40000, 0xe3a0201a}, SlotPreviewHook},
    {0x00af2760, {0xe92d41f0, 0xe1a05001}, LocalAvatarHook},
    {0x00c030b8, {0xe5d41018, 0xe1a00007}, PresetRestoreHook},
    {0x002ee230, {0xe3540000, 0x01d000b0}, PigmentModelHook},
    {0x002f3948, {0xe5d00013, 0xe59f1098}, PigmentDefaultHook},
    {0x002ec994, {0xe1d300b4, 0xe1c200b0}, PigmentSwatchHook},
    {0x002ef458, {0xe92d40f0, 0xe1a05001}, FieldArmorHook},
    {0x00a2fc60, {0xe1d400d9, 0xe7d00007}, AppearanceGuardHook},
    {0x00a7b180, {0xe3540004, 0xe320f000}, AppearanceHelpHook},
};

constexpr struct {
    u32 address;
    u32 original;
} native[] = {
    {0x00bf5bf8, 0xe59f809c},
    {0x00bf5bfc, 0xe1c763be},
    {0x00bf6438, 0xe1d743be},
    {0x00bf6474, 0x00f98bac},
    {0x00f98bb4, 0x00ede3f4},
    {0x00f98bb8, 0x00ede408},
    {0x00ede3f4, 0x00e8a5c9},
    {0x00ede3f8, 0x00e8b74e},
    {0x00ede3fc, 0x00e8b75e},
    {0x00ede400, 0x00e8b73e},
    {0x00ede404, 0x00000000},
    {0x00f98c0c, 0x00ede3f4},
    {0x00f98c10, 0x00ede408},
    {0x00f98c1c, 0x00ede48c},
    {0x00f98c20, 0x00ede4a4},
    {0x00ede48c, 0x00e8b74e},
    {0x00ede490, 0x00e8b75e},
    {0x00ede494, 0x00e8b73e},
    {0x00ede498, 0x00e8b7d6},
    {0x00ede49c, 0x00e8b826},
    {0x00ede4a0, 0x00000000},
    {0x00f98c24, 0x00ede480},
    {0x00f98c28, 0x00ede488},
    {0x00ede480, 0x00e8b73e},
    {0x00ede484, 0x00000000},
    {0x00bf5ff4, 0x00de7d5c},
    {0x00bf5f90, 0xec800a0a},
    {0x00a66b24, 0xe280b058},
    {0x00a66b30, 0xeb066631},
    {0x00a66b34, 0xe1a06000},
    {0x00a66b98, 0x00a66be8},
    {0x00a66cac, 0xe281103e},
    {0x00a67654, 0x01068f1c},
    {0x00c00420, 0x00012602},
    {0x00de7d5c, 0x00000600},
    {0x00de7d60, 0x00001c20},
    {0x00de7d64, 0x00004650},
    {0x00de7d68, 0x00000000},
    {0x00de7d6c, 0x00001388},
    {0x00de7d70, 0x000004b0},
    {0x00de7d74, 0x00000800},
    {0x00de7d78, 0x000002bc},
    {0x00de7d7c, 0x00000010},
    {0x00de7d80, 0x00000010},
    {0x005803d8, 0xe596032c},
    {0x005803ec, 0xe2869fca},
    {0x00580420, 0x1b2113fe},
    {0x00dc5420, 0xe3510000},
    {0x00dc5424, 0x012fff1e},
    {0x00dc5428, 0xe92d4030},
    {0x00dc542c, 0xe1a05000},
    {0x00dc5430, 0xe1a04001},
    {0x00dc5434, 0xe595001c},
    {0x00dc5438, 0xe3500007},
    {0x00dc543c, 0x2a000009},
    {0x00dc5440, 0xe2801001},
    {0x00dc5444, 0xe585101c},
    {0x00dc5448, 0xe7854100},
    {0x00dc544c, 0xe5941020},
    {0x00dc5450, 0xe3510000},
    {0x00dc5454, 0x11a00005},
    {0x00dc5458, 0x1bfffff0},
    {0x00dc545c, 0xe5944014},
    {0x00dc5460, 0xe3540000},
    {0x00dc5464, 0x1afffff2},
    {0x00dc5468, 0xe8bd8030},
    {0x00af39d8, 0xe5941e30},
    {0x00af39d4, 0xebdfee9f},
    {0x00a3ec04, 0xeaecd879},
    {0x00a2fa60, 0xe1a01000},
    {0x00a2fa48, 0x00a2fa54},
    {0x00a2fa20, 0xe3a01005},
    {0x00a2fa1c, 0xe3590007},
    {0x00a2f8f4, 0xe5c03000},
    {0x00a2f8e8, 0xe2800f59},
    {0x00a2f8e4, 0xe2840b07},
    {0x009b36f8, 0xe1a00005},
    {0x009b36f4, 0xe1a01004},
    {0x009b36e4, 0x0a000002},
    {0x00574df4, 0xe1a04000},
    {0x00574df0, 0xe92d4070},
    {0xbf5bd0, 0xebfffdc0},
    {0xbf5be0, 0x1bff4b18},
    {0xbf5bec, 0xe79a0104},
    {0xbf5bf0, 0xe3500000},
    {0xbf5bf4, 0x1affffe7},
    {0xbf5c00, 0xe3a04000},
    {0xbf5c8c, 0xede2f8},
    {0xbf5c94, 0xede3b4},
    {0xbf5c9c, 0xede0f8},
    {0xbf5c98, 0x10c7fe8},
    {0xbf5c90, 0x1037c58},
    {0xbf52d8, 0xe92d5fff},
    {0xbc8848, 0xe1a01000},
    {0xede3b0, 0x0},
    {0x002ee22c, 0xeb00055b},  // Definition, sex and saved caller for the material test.
    {0x002ee238, 0x11d000b2},
    {0x00af16cc, 0xebdff2cc},
    {0x00af3770, 0xebdfeaa3},
    {0x002f3944, 0xebfff44c},  // Armor definition and native default RGB table.
    {0x002f39ec, 0x00f38098},
    {0x00af17d4, 0xebe0083a},
    {0x00af382c, 0xebe00024},
    {0x00b2ed70, 0xebdf12d3},
    {0x00b2ef10, 0xebdf126b},
    {0x00b2efb0, 0xebdf1243},
    {0x0022b234, 0xeb0305ca},  // Five swatches and the single/group editor.
    {0x00a8ef48, 0xebe17685},
    {0x00a8f018, 0xebe17651},
    {0x00a8f104, 0xebe17616},
    {0x00a75898, 0xeb063590},  // Preset recall calls the local actor rebuild.
    {0x00c030b4, 0xebfff561},  // Native equipment copy precedes the rebind.
    {0x00c030c0, 0xebfbba55},
    {0x002ec0d8, 0x00000122},  // Exclusive upper bound for jewel IDs.
    {0x00bc7650, 0x13a00007},  // Title selection enters the native edit state.
    {0x00bc7afc, 0xe51f01e0},
    {0x00bc7b54, 0xebe7d1a5},
    {0x00b648a8, 0xe5d89018},  // Read the existing hunter.
    {0x00b64f30, 0xebfffca8},
    {0x00b641e0, 0xe3a07000},
    {0x00b653b8, 0xe5c4009b},
    {0x005c6604, 0xebed21f6},  // Load the original slot before applying changes.
    {0x005c66a8, 0xe5830050},
    {0x00b60938, 0xeb00078d},
    {0x00b6277c, 0xe59f06d8},
    {0x00b6279c, 0xe5d33034},
    {0x00b62924, 0xeb00062b},
    {0x00b62de8, 0xe5840038},
    {0x0029176c, 0x0107bfb8},  // The native help box owner.
    {0x00aceb94, 0xe92d4070},
    {0x00ace98c, 0xe92d4070},
    {0x00ace944, 0xe92d4070},
    {0x00acdd50, 0xe92d47f0},
    {0x00acfa2c, 0xe52d4004},
    {0x00a83238, 0xe5d12000},
    {0x00a08954, 0xe92d4070},
    {0x00a2f8bc, 0xe92d4070},
    {0x00a2fa24, 0xe3a00004},
    {0x00a2fc68, 0xe3500004},  // Stock dye availability check.
    {0x00a2fa54, 0xe5c4100b},
    {0x009b36fc, 0xeb033ecd},
    {0x009b396c, 0xe1a01004},
    {0x009b3834, 0xeb015446},  // Stock equipment page caller.
    {0x009b3be0, 0xeb033d94},  // Stock B return to the appearance menu.
    {0x009b3bec, 0xeb01ef32},
    {0x00574df8, 0xe5d00104},
    {0x00a08a30, 0xe1a01006},
    {0x00a08a34, 0xeb01b085},
    {0x00a090c0, 0x00fad88c},
    {0x00a7c0e8, 0xe92d4070},
    {0x00a08aa4, 0xebfe33d0},
    {0x00a08ab4, 0xe5d41002},  // Stock cursor and box record calculation.
    {0x00a08ae4, 0xe280003e},
    {0x00a08c88, 0xe59d000c},
    {0x00a08cf4, 0xebfe333c},
#ifdef TRANSMOG_UNIFIED
    {0x00a08d04, 0xe3a00002},  // Native Back result for a suspended visit.
    {0x00a08d0c, 0xe58d0000},
#endif
    {0x00a090b0, 0xe59d0000},
    {0x00a090bc, 0x00fb02a8},
    {0x009959ec, 0xe2800b25},
    {0x002ae01c, 0xe92d5ff0},  // Native software keyboard configuration.
    {0x002ae274, 0xe1a01002},  // Open with the caller's initial UTF-16 text.
    {0x002ae17c, 0xe92d4070},  // Tick and poll.
    {0x002ae694, 0xe59f1028},  // Close.
    {0x002a8a68, 0xe2800b0b},  // Game-owned output buffer.
    {0x003a0860, 0xe92d4ff0},
    {0x003a1ed4, 0xe92d4010},
    {0x002ae26c, 0x0102e8dc},  // Shared sSoftwareKeyboard owner.
    {0x002ae2d8, 0x00002f18},  // Game's keyboard field.
    {0x0099ce78, 0xe2800b25},
    {0x00c03adc, 0xe2811a0f},
    {0x00aed374, 0xe52d4004},
    {0x00aed6bc, 0xe5902160},
    {0x00ace240, 0xe92d0070},
    {0x00bf40cc, 0xe352000a},  // Native equipment rarity color.
    {0x00bf410c, 0x00de7bae},
    {0x00bf6c7c, 0xe59fc078},  // Native equipment icon UV and four vertex colors.
    {0x00bf6d00, 0x3b800000},
    {0x00bf6d04, 0x3b000000},
    {0x00570df8, 0xe59fa154},  // Original layout manager literal load.
    {0x002ec1dc, 0xe5d11000},
    {0x002d1fe8, 0xeb006879},
    {0x00648044, 0xebf29062},
    {0x006495b4, 0xebf28b06},
    {0x0064965c, 0xebf28adc},
    {0x006496c0, 0xebfffa4b},
    {0x005d0ef4, 0xebf26d2e},
    {0x005d0f00, 0x0a00000f},
    {0x0026c6ec, 0x01037bbc},  // ui033 animation clock source.
    {0x0026c428, 0xed900a17},
    {0x0026a868, 0xeb0c56ad},  // Active status vector.
    {0x0058047c, 0xebf3abe1},
    {0x002748c0, 0xeb2608a6},  // Large icon and both header name writers.
    {0x00274994, 0xeb0c821d},
    {0x002749a8, 0x9b0c83d4},
    {0x00572718, 0xe58d0114},  // Selected box record and current cell record.
    {0x00572870, 0xe58d0004},
    {0x00572928, 0xeb1a10d3},
    {0x00572bc0, 0x3ec80000},  // Stock dim factor 100/256.
    {0x00572f60, 0xe1cd02d0},
    {0x0057382c, 0xeb008677},
    {0x0057384c, 0xeb00882b},
    {0x0026c3b4, 0xe92d4ff0},
    {0x00595210, 0xe28fc058},
    {0x00595900, 0xe28f3058},
    {0x00af3d38, 0xe92d4070},
    {0x00af3944, 0xe92d47f0},
    {0x00af39dc, 0xe3a02f7e},
    {0x00bc6994, 0xebdce6f1},  // Final title equipment copy before slot staging.
    {0x00bc6b38, 0x00005481},
    {0x005c6744, 0xe5c1c0a4},  // Selected save index to game and character owners.
    {0x005c674c, 0xe5821050},
    {0x009d5cc8, 0x03a01004},
    {0x009d5ccc, 0x13a01007},
    // Full box initialization, ui445 lookup tables and both stock exits.
    {0x009d5d04, 0x0beed2c5},
    {0x009d5d2c, 0xeb084efd},
    {0x009d5d6c, 0x01037c1c},
    {0x00575e40, 0xe5c45006},
    {0x00a2f934, 0xe5d40002},
    {0x00a74c60, 0xe5d10002},
    {0x0058a820, 0xe92d4038},
    {0x0058a8a8, 0x00de2298},
    {0x0058a8ac, 0x00de22c8},
    {0x0058a8b0, 0x00de22f0},
    {0x00acec80, 0xe92d4070},
    {0x009b39c0, 0xeb08d146},
    {0x009b39cc, 0xebef5fbf},
    {0x009b3644, 0xeb08d225},
    {0x009b3650, 0xebef609e},
    {0x0058b8d0, 0xe92d4070},
    // Camera bridge reproduces the frame, substituting only the actor lookup.
    {0x00be9928, 0xe92d4070},
    {0x00be992c, 0xe1a05000},
    {0x00be9934, 0xed2d8b0a},
    {0x00be993c, 0xebf82562},
    {0x00be9940, 0xe1a01000},
    {0x00be9a9c, 0xecbd8b0a},
    {0x00be9aa0, 0xe8bd8070},
    {0x009d6050, 0xe1d002df},  // Local player index and lobby actor table.
    {0x009d6064, 0xe5905000},
#ifdef TRANSMOG_UNIFIED
    {0x005d6024, 0xe3500002},  // START mode and lobby owner.
    {0x005d6524, 0x00ebc240},
#endif
    {0x009e4ff8, 0xe1a09001},  // Card owner carried in r9 through actor initialization.
    {0x009e5068, 0xebfef943},
    {0x009e50b4, 0xeb0435a9},
    {0x00a2b500, 0x00085a5c},
    {0x00b1309c, 0xebff7daf},  // Actor construction.
    {0x00647854, 0xeb12abc1},
    {0x00ae25cc, 0xebe033a1},  // Local field model queries and resource paths.
    {0x00ae26e0, 0xebe0335c},
    {0x00baa598, 0xebdd13ae},
    {0x00baa42c, 0xebdd1409},
    {0x00baaad0, 0xebdd1260},
    {0x00baab98, 0xebdd122e},
    {0x00baac14, 0xebdd120f},
    {0x00baac94, 0xebdd11ef},
    {0x00ae2604, 0xebe026f2},
    {0x00ae2718, 0xebe026ad},
    {0x00baa7f0, 0xebdd0677},
    {0x00baa448, 0xebdd0761},
    {0x00a4eff4, 0xe2800b25},
    {0x00573dcc, 0xed2d8b02},
    {0x00a7b17c, 0xebebe3c2},
    {0x00a7b188, 0x1a000004},
    {0x00a7afac, 0xe8bd81f0},
};

}  // namespace
}  // namespace CTRPluginFramework
