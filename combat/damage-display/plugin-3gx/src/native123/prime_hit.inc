// Runs once with private, aligned inputs. All addresses used by the shared
// readers are scratch. No policy entry, queue mutation, generation or hook.
if (part==2) {
    static uint32_t stack[0x100/4]{};
    object[0]=0xe4cd68;
    object[0xfc/4]=0x3f020401;
    src[0x30/4]=1;
    src[0x4c/4]=2;
    src[0x64/4]=0x00010000;
    src[0x90/4]=ptr(victim);
    src[0x94/4]=1;
    state[0]=0x32323232;
    stack[0xd0/4]=srcAddr;
    stack[0xd4/4]=ptr(victim);
    stack[0xfc/4]=ContactCaller;
    stack[0x64/4]=ptr(state);
    const auto input=P7Latch(srcAddr,ptr(victim),ptr(state),stack);
    if (!input.weaponContact || input.catMode || input.objectMode) return 0;
    const auto point=ReadPoint(srcAddr);
    const auto origin=P7ReadOrigin(ptr(state),srcAddr,true);
    if (!point.valid || point.z!=-100.f || origin.sourceIdentity!=object[0xfc/4]) return 0;
    DamageContactTrace row{};
    row.victim=ptr(victim);
    row.state=ptr(state);
    const ContactKey key{0,srcAddr,1,point,0,0,{}};
    if (!P7Matches(key,row,srcAddr,ptr(victim),ptr(state)+0x4b0,{},{})) return 0;
    uint32_t hitzone=SharedAdapter::UnknownHitzone,style=0,appearance=0;
    auto kind=P7Label(ptr(stack),srcAddr,hitzone,style,appearance);
    if (kind.kind!=ExplosionKind::Other || style || appearance!=(readCritical?6u:0u) ||
        hitzone!=(readHitzone?50u:SharedAdapter::UnknownHitzone)) return 0;
    PendingDamage packed{11u|(hitzone<<15)|DirectHunterSource|(appearance<<29),1,point};
    SharedAdapter::DamageEvent hit{};
    P7Decode(packed,hit);
    return hit.amount==11 && hit.directHunter && hit.point.valid && hit.hitzone==hitzone &&
        hit.style==(readCritical?SharedAdapter::DamageStyle::PositiveCritical:SharedAdapter::DamageStyle::Hitzone);
}
