// The private request namespace is only present in the expanded W14 SREQ.
constexpr u32 valorLoopSound = 0x109, valorBurstSound = 0x10a;
constexpr u32 valorStartSound = 0x10b, valorStopSound = 0x10c, valorLoopEnd = 0x10d;
constexpr u32 valorWeaponSound = 0x111, chargeStartSound = 0x112, chargePreSound = 0x113;
constexpr u32 chargeFlashSound = 0x114, chargeStopSound = 0x115;

bool ValorEventBank(const Actor& actor) {
    if (!actor.player || Field(localPlayer) != actor.player) return false;
    const auto req = Field(actor.player + 0xe08);
    if (!Heap(req) || Field(req) != 0x00e4170c || Field(req + 0x5c) != 0x2618de3f) return false;
    const u32 rows = Field(req + 0x68);
    return (rows == 73 || rows == 76 || rows == 78) &&
        Field<u16>(req + 0x88) == 0x102u + rows - 32u;
}

bool PlayValorEvent(const Actor& actor, u32 request) {
    const u32 sound = Field(0x00fad88c);
    if (!Heap(sound) || !ValorEventBank(actor)) return false;
    Native<0x002f7f48>(sound, 5u, request, actor.player, 0u, 0xffu);
    return true;
}

void PlayActivationVoice(const Actor& actor) {
    const auto voice = Field(actor.player + 0xdf8);
    if (!Heap(voice) || Field(voice) != 0x00e4170c || Field(voice + 0x5c) != 0x2618de3f) return;
    constexpr char path[] = "sound\\se\\pl\\vo\\m01\\snd_pl_vo_m01";
    constexpr unsigned first = sizeof("sound\\se\\pl\\vo\\") - 1;
    constexpr unsigned last = sizeof(path) - 4;
    const auto name = voice + 8;
    for (unsigned i = 0; i < sizeof(path); ++i) {
        if (i >= first && i < first + 3) continue;
        const auto expected = i >= last && i < last + 3 ? Field<u8>(name + first + i - last) : u8(path[i]);
        if (Field<u8>(name + i) != expected) return;
    }
    const auto gender = Field<u8>(name + first);
    const unsigned tens = Field<u8>(name + first + 1) - '0', ones = Field<u8>(name + first + 2) - '0';
    if ((gender != 'm' && gender != 'f') || tens > 3 || ones > 9) return;
    const unsigned id = (gender == 'm' ? 0u : 100u) + tens * 10u + ones;
    if (id == 23) return; // XX m54 has the sample but omits request 20.
    constexpr u8 matches[] = {1, 2, 9, 18, 21, 31, 101, 104, 107, 110, 111, 112, 116, 118, 121, 123, 131};
    for (unsigned i = 0; i < sizeof(matches); ++i) {
        if (matches[i] == id) {
            PlayValorEvent(actor, 0x11au + i);
            return;
        }
    }
    // A different actor's reverberant take would change the selected voice. Keep the actor's own 05.
    const auto sound = Field(0x00fad88c);
    if (Heap(sound)) Native<0x002f7f48>(sound, 1u, 2u, actor.player, 0u, 0xffu);
}
