struct ValorEquipmentRows { u8 left, right, clocks; };
constexpr ValorEquipmentRows valorEquipment[0xa4] = {
    {0, 0, 0},
    {63, 64, 3},
    {65, 66, 45},
    {67, 68, 99},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {67, 68, 99},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {69, 70, 3},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {71, 72, 33},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {73, 74, 101},
    {75, 76, 23},
    {0, 0, 0},
    {0, 77, 105},
    {78, 79, 39},
    {0, 80, 105},
    {0, 81, 25},
    {0, 82, 53},
    {0, 0, 0},
    {0, 0, 0},
    {83, 84, 143},
    {85, 86, 117},
    {87, 88, 29},
    {89, 90, 15},
    {0, 0, 0},
    {0, 0, 0},
    {0, 91, 175},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {92, 93, 45},
    {94, 95, 115},
    {0, 96, 63},
    {97, 96, 63},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {98, 99, 41},
    {0, 0, 0},
    {0, 0, 0},
    {100, 101, 91},
    {0, 0, 0},
    {0, 0, 0},
    {102, 103, 19},
    {0, 0, 0},
    {104, 105, 39},
    {0, 0, 0},
    {0, 106, 17},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
    {0, 0, 0},
};
constexpr u8 valorThrustAlternate = 109;
constexpr ValorEquipmentRows stowedNeutral = {110, 111, 3};
constexpr ValorEquipmentRows stowedAdvance = {107, 108, 53};

u32 ValorAttachment(u32 motion, float clock) {
    switch (motion) {
        case 0x0502:
            if (clock < 4.0f) return 2;
            if (clock < 15.0f) return 6;
            if (clock < 44.0f) return 1;
            break;
        case 0x0503:
            if (clock < 33.0f) return 7;
            if (clock < 77.0f) return 6;
            if (clock < 98.0f) return 2;
            break;
        case 0x056d:
            if (clock < 2.0f) return 2;
            if (clock < 21.0f) return 6;
            if (clock < 32.0f) return 1;
            break;
        case 0x0573:
            if (clock < 14.0f) return 1;
            if (clock < 80.0f) return 5;
            if (clock < 100.0f) return 1;
            break;
        case 0x0574:
            if (clock < 12.0f) return 5;
            if (clock < 14.0f) return 1;
            break;
        case 0x0579:
            if (clock < 22.0f) return 10;
            if (clock < 24.0f) return 1;
            break;
        case 0x057a:
            if (clock < 50.0f) return 10;
            if (clock < 52.0f) return 1;
            break;
        case 0x057e:
            if (clock < 98.0f) return 10;
            if (clock < 116.0f) return 1;
            break;
        case 0x0583:
            if (clock < 16.0f) return 10;
            if (clock < 49.0f) return 5;
            if (clock < 58.0f) return 6;
            if (clock < 174.0f) return 9;
            break;
        case 0x0589:
            if (clock < 36.0f) return 2;
            if (clock < 44.0f) return 9;
            break;
        case 0x0592:
            if (clock < 10.0f) return 10;
            if (clock < 40.0f) return 5;
            break;
        case 0x0595:
            if (clock < 50.0f) return 10;
            if (clock < 61.0f) return 6;
            if (clock < 73.0f) return 10;
            if (clock < 90.0f) return 1;
            break;
        case 0x0598:
            if (clock < 5.0f) return 10;
            if (clock < 18.0f) return 1;
            break;
        case 0x059a:
            if (clock < 29.0f) return 1;
            if (clock < 38.0f) return 9;
            break;
        case 0x059c:
            if (clock < 7.0f) return 5;
            if (clock < 16.0f) return 1;
            break;
        case 0x05a1:
            if (clock < 52.0f) return 9;
            break;
        case 0x05e7:
            if (clock < 52.0f) return 2;
            break;
        case 0x05e8:
            if (clock < 8.0f) return 2;
            if (clock < 80.0f) return 1;
            break;
        case 0x05e9:
            if (clock < 2.0f) return 2;
            if (clock < 10.0f) return 1;
            break;
    }
    return 0;
}
