// Per-entry offsets live outside Entry. Do not change the hit or its
// original world point. Only a newly visible Blast or phial can start
// this search. Once chosen the offset stays fixed until entry expiry.
struct Offset { float x,y; };
Offset shifts[Capacity]{};
unsigned obstacleCount=0;
static bool Obstacle(DamageStyle style) {
    return style==DamageStyle::Blast || style==DamageStyle::Hitzone;
}
struct Footprint {
    float x,y,halfWidth,halfHeight;
    uint32_t stamp;
};
Footprint projected[Capacity]{};

Offset Spread(unsigned lane,float x,float y,float mx,float my,uint32_t stamp) const {
    const bool blast=entries[lane].hit.style==DamageStyle::Blast;
    if (!blast && (!obstacleCount || entries[lane].hit.style!=DamageStyle::ShellOrPhial)) return {};
    float shift=0,lift=0;
    for (unsigned i=0;i<extent;++i) {
        const Entry& e=entries[i];
        if (i==lane || !e.hit.amount || !e.shown || e.gap || !e.hit.point.valid ||
            (blast ? e.hit.style!=DamageStyle::ShellOrPhial : !Obstacle(e.hit.style))) continue;
        const auto& b=projected[i];
        if (stamp-b.stamp>1 || __builtin_fabsf(x-b.x)>=mx+b.halfWidth ||
            __builtin_fabsf(y-b.y)>=my+b.halfHeight) continue;
        shift=mx+b.halfWidth+3.f;
        lift=my+b.halfHeight+9.f;
        break;
    }
    if (!shift) return {};
    // Prefer one column. Try a nearby row before a two-column move,
    // reserving the full remaining rise above the new baseline.
    for (int k:{1,-1,0,2,-2}) {
        const float dx=shift*float(k), target=x+dx, dy=k?0.f:-lift;
        if (target<mx || target>400.f-mx || (!k && y+dy<my+Prototype::Rise)) continue;
        bool clear=true;
        for (unsigned j=0;j<extent;++j) {
            const auto& e=entries[j];
            if (j==lane || !e.hit.amount || !e.shown || e.gap || !e.hit.point.valid) continue;
            const auto& b=projected[j];
            if (stamp-b.stamp<=1 && __builtin_fabsf(target-b.x)<mx+b.halfWidth+1.f &&
                __builtin_fabsf(y+dy-b.y)<my+b.halfHeight+2.f) {clear=false;break;}
        }
        if (clear) return {dx,dy};
    }
    return {};
}
