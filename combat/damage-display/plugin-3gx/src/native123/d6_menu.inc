// Install the verified shared hooks in PatchProcess, before resident menu
// features run. Persisting OFF affects admission only. Never install a new
// hook while switching features in a running quest.
enum class Gate : u32 { Ready, Baseline, DamageImage, Upper, Capture, Producer };
Gate startupGate=Gate::Baseline;

Gate InstallOnce() {
    if (!baseline) return Gate::Baseline;
    if (!SharedAdapter::DamagePreimage()) return Gate::DamageImage;
    if (!AttachUpper()) return Gate::Upper;
    const bool source=SharedAdapter::AttachDamage();
    if (!source || !SharedAdapter::AttachNative123Render(reinterpret_cast<u32>(native123_entry))) {
        SharedAdapter::RollbackNative123RenderInstall();
        SharedAdapter::RollbackDamageInstall();
        if (UpperCurrent()) upperHook.Disable();
        return source ? Gate::Producer : Gate::Capture;
    }
    attached=true;
    return Gate::Ready;
}

Gate ReadyToEnable() {
    if (!attached) return startupGate==Gate::Ready ? Gate::Baseline : startupGate;
    if (!UpperCurrent()) return Gate::Upper;
    if (!SharedAdapter::DamageCurrent()) return Gate::Capture;
    if (!SharedAdapter::Native123RenderCurrent()) return Gate::Producer;
    return Gate::Ready;
}

void Toggle(MenuEntry *entry) {
    const bool on = !(epoch.load() & 1);
    if (on) {
        const Gate gate=ReadyToEnable();
        if (gate!=Gate::Ready) {
            static const char* const errors[]={"ready","base","image","upper","capture","HUD"};
            entry->Name()=attached ? "Damage [check " : "Damage [boot ";
            entry->Name()+=errors[unsigned(gate)];
            entry->Name()+="]";
            return;
        }
    }
    Enable(on);
    entry->Name() = on ? "Damage Display [ON]" : "Damage Display [OFF]";
    FeatureSettings::Changed(entry, on);
}
