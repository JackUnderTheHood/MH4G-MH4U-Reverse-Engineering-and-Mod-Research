// Local appearance projection. Do not alter inventory, avatar equipment records,
// skill data, the item classifier or any of the native dye channels.
namespace {
static unsigned RelicVisual(Byte* row, bool armor, bool previous) {
    if(!LayerGlowReady || !row || !Wardrobe::Enabled())return 2;
    const unsigned kind=*row;
    if(armor ? (kind<1 || kind>5) : (kind<7 || kind>20))return 2;
    const unsigned part=armor ? (kind==5 ? 0 : kind) : weaponPart;
    const unsigned off=armor ? 0x70+28*(kind-1) : 0x1c0;
    const auto& b=preview.donor && preview.base.part==part && preview.params &&
                  preview.params+off==row ? preview : Fitting::visible(part);
    if(!b.params || b.params+off!=row || !b.avatar ||
       b.base.part!=part || b.base.kind!=kind || Wardrobe::Half(row,2)!=b.base.id ||
       !b.donor || At<Byte*>(b.avatar,avatarParameters)!=b.params ||
       (armor ? !CanWear(part,b.donor,b.params[0x34]&1) : !WeaponModel(kind,b.donor)) ||
       !Wardrobe::Active(b))return 2;
    // During a dirty refresh the active row still names the original piece.
    // Never compare two copies of the new appearance as if it were already
    // attached. This keeps same-model swaps on the material rebuild path.
    if(previous)return 0;
    return Wardrobe::LuminousDefinition(kind,b.donor);
}
extern "C" __attribute__((noinline)) unsigned LayerGlowCheck(Byte* row,unsigned caller) {
    switch(caller) {
        @WEAPON@
            return RelicVisual(row,false,false);
        @ARMOR@
            return RelicVisual(row,true,caller==@OLD@);
        default:return 2; // Real items and non-rendering consumers.
    }
}
extern "C" __attribute__((noinline)) unsigned LayerGlowWeapon(Byte* avatar) {
    if(!LayerGlowReady || !avatar)return 0;
    auto* params=At<Byte*>(avatar,avatarParameters);
    return params && RelicVisual(params+0x1c0,false,false)==1;
}
}
