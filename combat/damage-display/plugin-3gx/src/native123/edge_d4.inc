// Inside IndependentOverlay. Only the producer touches this per-contact state.
// PlacementKind::Hidden is never enough to create a label.
struct Projection {
    Placement placement;
    unsigned camera;
    unsigned side; // finite, positive W, outside only: left, right, top, bottom
};

class Layer {
    struct Entry {
        DamageEvent hit;
        uint32_t born, lastStamp;
        float anchorX, anchorY, biasY;
        unsigned edge;
        bool detached, shown, gap;
    };
    static constexpr unsigned Capacity=64;
    Entry entries[Capacity]{};
    unsigned active=0, extent=0;

    #include "d5_spread.inc"
    void Expire(uint32_t now) {
        if (!active) return;
        for (unsigned i=0;i<extent;++i) {
            auto& e=entries[i];
            if (e.hit.amount && now-e.born>=Prototype::LifeMs) {
                if (Obstacle(e.hit.style)) --obstacleCount;
                e.hit.amount=0;
                --active;
            }
        }
        while (extent && !entries[extent-1].hit.amount) --extent;
    }
    static float Bound(float value,float low,float high) {
        return value<low ? low : value>high ? high : value;
    }
public:
    bool Active() const { return active!=0; }
    bool HasRoom(uint32_t now) { Expire(now); return active<Capacity; }
    void Clear() { for (unsigned i=0;i<extent;++i) entries[i].hit.amount=0; extent=active=obstacleCount=0; }
    __attribute__((noinline,noclone)) bool Admit(const DamageEvent& hit,uint32_t now) {
        if (!hit.amount || hit.amount>32767 || active>=Capacity) return false;
        unsigned i=0;
        while (i<extent && entries[i].hit.amount) ++i;
        if (i==extent) ++extent;
        auto& e=entries[i];
        shifts[i]={};
        if (Obstacle(hit.style)) ++obstacleCount;
        e.hit=hit; e.born=now; e.lastStamp=0; e.edge=0; e.biasY=0;
        e.detached=e.shown=e.gap=false;
        ++active;
        return true;
    }

    template<class Project,class Emit,class Observe>
    void Present(uint32_t now,uint32_t stamp,float scale,Project project,Emit emit,Observe observe) {
        // The caller just drained the source with HasRoom(now), which expires
        // even when it finds no new input. No second full-capacity scan.
        for (unsigned i=0;i<extent;++i) {
            auto& e=entries[i];
            const auto& hit=e.hit;
            if (!hit.amount) continue;
            const uint32_t age=now-e.born;
            if (!hit.point.valid) {
                emit(Layout(hit,i,age,{0,0,PlacementKind::Fixed}));
                continue;
            }
            const auto q=project(hit);
            const bool world=q.placement.kind==PlacementKind::World;
            const bool adjacent=e.shown && e.lastStamp+1==stamp;
            // Only finish an existing animation that crossed *its own* edge
            // in front of a valid camera. No synthetic position for a hit
            // born outside. No carry over a cut, invalid W or camera failure.
            if (!world && !(adjacent && (e.edge&q.side))) {
                e.gap=true; e.edge=0; e.detached=false;
                observe(hit,q,0,0,0,0,age);
                continue;
            }
            if (e.gap && age>=Prototype::FadeMs) {
                // A long-invisible hit must not make a late debut in the fade.
                observe(hit,q,4,0,0,0,age);
                continue;
            }
            if (!adjacent) e.detached=false;
            const unsigned resume=e.gap ? 5 : 0;
            e.gap=false;
            Number n=Layout(hit,i,age,world?q.placement:Placement{0,0,PlacementKind::World});
            const float rise=age<Prototype::FadeMs ? 0.f :
                float(age-Prototype::FadeMs)*(float(Prototype::Rise)/float(Prototype::OutMs));
            const float rawX=world?n.x:0.f,rawY=world?n.y:0.f;
            const float em=8.f*(n.scaleX*scale);
            const unsigned digits=DigitCount(hit.amount);
            const float mx=1.f+0.5f*em*(1.f+0.574f*(digits-1));
            const float my=1.f+em*(64.f/72.f);
            const float ceiling=my+Prototype::Rise;
            if (!world) e.detached=true;
            if (e.detached) {
                // Complete the original animation once, even on re-entry.
                n.x=Bound(e.anchorX,mx,400.f-mx);
                n.y=Bound(e.anchorY-rise,my,240.f-my);
                observe(hit,q,world?3:2,e.edge,rawX,rawY,age);
            } else {
                // Give only a threatened debut a full rise margin. A moving
                // number reaches the real edge before it runs out of room.
                if (!e.shown && rawY<my) e.biasY=ceiling-rawY;
                if (!e.shown) shifts[i]=Spread(i,Bound(rawX,mx,400.f-mx),Bound(rawY+e.biasY,my,240.f-my),mx,my,stamp);
                const float x=Bound(rawX+shifts[i].x,mx,400.f-mx);
                const float y=Bound(rawY+e.biasY+shifts[i].y,my,240.f-my);
                e.anchorX=x; e.anchorY=y+rise;
                const float px=200.f-q.placement.x, py=120.f-q.placement.y;
                e.edge=(px<=24.f?1u:px>=376.f?2u:0u)|(py<=24.f?4u:py>=216.f?8u:0u);
                // A completely displaced debut near its own edge gets one
                // stable anchor immediately. Avoid the first-frame side jump.
                if (!e.shown && ((rawY<=-my && (e.edge&4)) || (rawY>=240.f+my && (e.edge&8)) ||
                                 (rawX<=-mx && (e.edge&1)) || (rawX>=400.f+mx && (e.edge&2))))
                    e.detached=true;
                if (x!=n.x || y!=n.y) {
                    n.x=x; n.y=y;
                    observe(hit,q,(shifts[i].x!=0 || shifts[i].y!=0)?6:1,e.edge,rawX,rawY,age);
                } else if (resume) observe(hit,q,resume,e.edge,rawX,rawY,age);
            }
            projected[i]={n.x,n.y,mx,my,stamp};
            e.lastStamp=stamp; e.shown=true;
            emit(n);
        }
    }
};
}
