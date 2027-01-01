#include "animation.h"
#include "gui_curves.h"
#define SA_MAGIC 0x35334153u
#define POSE_MAGIC 0x35335053u
static float real(uint32_t w) { union { uint32_t w; float f; } v={.w=w}; return v.f; }
static uint32_t bits(float f) { union { uint32_t w; float f; } v={.f=f}; return v.w; }
static int finite(float x) { return (bits(x)&0x7f800000u)!=0x7f800000u; }
static int bounded(float x) { return finite(x) && x>=-1000000.0f && x<=1000000.0f; }
static void copy(void *out,const void *in,uint32_t words) {
    uint32_t *o=out; const uint32_t *s=in;
    for (uint32_t i=0;i<words;++i) o[i]=s[i];
}
static int zero(const void *p,uint32_t words) {
    const uint32_t *s=p;
    for (uint32_t i=0;i<words;++i) if (s[i]) return 0;
    return 1;
}
static int same_job(const DpJob *a,const DpJob *b) {
    const uint32_t *x=(const uint32_t *)a,*y=(const uint32_t *)b;
    for (uint32_t i=0;i<sizeof(*a)/4;++i) if (x[i]!=y[i]) return 0;
    return 1;
}
static int config_ok(const SaConfig *c) {
    return c->in_us<=10000000u && c->hold_us<=10000000u && c->out_us<=10000000u
        && c->in_us+c->hold_us+c->out_us>0 && c->snapshot_limit>=1 && c->snapshot_limit<=256
        && bounded(c->rise_units) && c->rise_units>=0 && bounded(c->pivot_x) && bounded(c->pivot_y)
        && finite(c->base_alpha) && c->base_alpha>=0 && c->base_alpha<=1;
}
static uint32_t phase(const SaSlot *s) {
    if (s->age_us<s->config.in_us) return SA_IN;
    if (s->age_us<s->config.in_us+s->config.hold_us) return SA_HOLD;
    if (s->age_us<s->config.in_us+s->config.hold_us+s->config.out_us) return SA_OUT;
    return SA_DONE;
}
static int slot_ok(const SaSlot *s) {
    return s->magic==SA_MAGIC && s->state>=SA_IN && s->state<=SA_RETIRED
        && s->epoch && s->slot_generation && s->last_update && config_ok(&s->config);
}
/* LINEAR_0 keys from the pinned GUI. Endpoint hold is our declared policy. */
static float curve(float f,const float *frames,const float *values,uint32_t n) {
    if (f<=frames[0]) return values[0];
    for (uint32_t i=1;i<n;++i) if (f<frames[i])
        return values[i-1]+(values[i]-values[i-1])*(f-frames[i-1])/(frames[i]-frames[i-1]);
    return values[n-1];
}
uint32_t sa_start(SaSlot *s,const SaStart *i) {
    if (!zero(s,sizeof(*s)/4)) return SA_USED;
    if (!i->epoch || !i->slot_generation || !i->update_id || !config_ok(i->config)
        || dp_job_admit(i->job,i->epoch)!=DP_OK) return SA_BAD;
    if (i->evidence_kind!=SA_SYNTHETIC_EVENT && i->evidence_kind!=SA_VERIFIED_BOUNDARY_EVENT)
        return SA_UNKNOWN; /* helper_final is not automatically outer_final */
    const SaAnchor *a=i->anchor;
    if (a->epoch!=i->epoch || a->victim!=i->job->victim || a->generation!=i->job->generation
        || !a->viewport || (a->kind!=SA_FIXED_HUD && a->kind!=SA_PROJECTED_HUD)
        || !bounded(a->x) || !bounded(a->y)) return SA_BAD;
    copy(&s->job,i->job,sizeof(s->job)/4);
    copy(&s->config,i->config,sizeof(s->config)/4);
    copy(&s->anchor,a,sizeof(s->anchor)/4);
    s->epoch=i->epoch; s->slot_generation=i->slot_generation; s->last_update=i->update_id;
    s->state=phase(s); s->magic=SA_MAGIC;
    return SA_OK;
}
uint32_t sa_update(SaSlot *s,const SaUpdate *u) {
    if (!slot_ok(s)) return SA_BAD;
    if (u->epoch!=s->epoch || u->slot_generation!=s->slot_generation || !u->update_id
        || u->update_id<s->last_update || u->viewport!=s->anchor.viewport) return SA_STALE;
    if (s->state==SA_RETIRED || s->state==SA_DONE) return SA_HIDDEN;
    if (u->update_id==s->last_update) return SA_UNCHANGED;
    if (u->delta_us>1000000u) return SA_BAD; /* no guessed catch-up */
    uint32_t total=s->config.in_us+s->config.hold_us+s->config.out_us;
    s->age_us+=u->delta_us<total-s->age_us ? u->delta_us : total-s->age_us;
    s->last_update=u->update_id; s->state=phase(s);
    return SA_OK;
}
uint32_t sa_pose(const SaSlot *s,SaPose *p) {
    if (!slot_ok(s)) return SA_BAD;
    SaPose v={0};
    v.magic=POSE_MAGIC; v.epoch=s->epoch; v.slot_generation=s->slot_generation;
    v.event_sequence=s->job.event_sequence; v.update_id=s->last_update; v.age_us=s->age_us;
    v.phase=s->state; v.visible=s->state<SA_DONE;
    v.scale_x=v.scale_y=v.text_alpha=v.all_alpha=1;
    if (s->state==SA_IN) {
        float f=22.0f*(float)s->age_us/(float)s->config.in_us;
        v.scale_x=curve(f,p0_frames,p0_values,3);
        v.scale_y=curve(f,p1_frames,p1_values,3);
        v.text_alpha=curve(f,p49_frames,p49_values,2);
    } else if (s->state==SA_OUT) {
        float f=20.0f*(float)(s->age_us-s->config.in_us-s->config.hold_us)/(float)s->config.out_us;
        v.offset_y=curve(f,p2_frames,p2_values,2)*(s->config.rise_units/40.0f);
        v.all_alpha=curve(f,p15_frames,p15_values,2);
    } else if (!v.visible) {
        v.offset_y=-s->config.rise_units; v.all_alpha=0;
    }
    /* Product is an explicit design choice. The GUI's initial .95 is retained
     * in evidence, but is NOT silently multiplied into this candidate. */
    v.alpha=v.text_alpha*v.all_alpha*s->config.base_alpha;
    v.x=s->anchor.x; v.y=s->anchor.y+v.offset_y;
    copy(p,&v,sizeof(v)/4);
    return SA_OK;
}
uint32_t sa_retire(SaSlot *s,uint32_t epoch) {
    if (!slot_ok(s) || epoch<=s->epoch) return SA_BAD;
    s->state=SA_RETIRED; /* stops new output; never clears/frees old backing */
    return SA_OK;
}
uint32_t sa_copy_contact(SaContact *out,const SaContact *in) {
    if (!zero(out,sizeof(*out)/4)) return SA_USED;
    if (!in->epoch || !in->event_sequence || !in->victim || !in->generation
        || in->space>SA_DECLARED_WORLD || in->position_valid>1 || in->part_valid>1) return SA_BAD;
    copy(out,in,sizeof(*out)/4); /* no pointed-to native event is retained */
    return SA_OK;
}
uint32_t sa_project(const SaContact *c,const SaProjection *p,const DpJob *j,SaAnchor *out) {
    if (!zero(out,sizeof(*out)/4)) return SA_USED;
    if (dp_job_admit(j,p->epoch)!=DP_OK || c->epoch!=p->epoch || c->event_sequence!=j->event_sequence
        || c->victim!=j->victim || c->generation!=j->generation) return SA_STALE;
    if (!c->position_valid || c->space!=SA_DECLARED_WORLD || p->space!=c->space
        || p->convention!=1 || !p->viewport) return SA_UNKNOWN;
    if (!bounded(p->left) || !bounded(p->top) || !finite(p->width) || p->width<=0 || p->width>65536
        || !finite(p->height) || p->height<=0 || p->height>65536
        || !finite(p->min_w) || p->min_w<0.000001f || p->min_w>1) return SA_BAD;
    float v[4]={real(c->raw_xyz[0]),real(c->raw_xyz[1]),real(c->raw_xyz[2]),1};
    float clip[4]={0};
    for (uint32_t i=0;i<3;++i) if (!bounded(v[i])) return SA_BAD;
    for (uint32_t r=0;r<4;++r) {
        for (uint32_t k=0;k<4;++k) {
            if (!finite(p->matrix[4*r+k])) return SA_BAD;
            clip[r]+=p->matrix[4*r+k]*v[k];
        }
        if (!finite(clip[r])) return SA_BAD;
    }
    if (clip[3]<=p->min_w) return SA_OUTSIDE;
    for (uint32_t i=0;i<3;++i) if (clip[i]<-clip[3] || clip[i]>clip[3]) return SA_OUTSIDE;
    float x=p->left+(clip[0]/clip[3]+1)*0.5f*p->width;
    float y=p->top+(1-clip[1]/clip[3])*0.5f*p->height;
    if (!bounded(x) || !bounded(y)) return SA_BAD;
    out->epoch=c->epoch; out->victim=c->victim; out->generation=c->generation;
    out->viewport=p->viewport; out->kind=SA_PROJECTED_HUD; out->x=x; out->y=y;
    return SA_OK; /* screen-freeze at birth: no unproved victim/camera follow */
}
uint32_t sa_snapshot(SaSlot *s,const SaSnapshot *i) {
    if (!slot_ok(s)) return SA_BAD;
    if (s->state>=SA_DONE) return SA_HIDDEN;
    if (s->last_snapshot_update==s->last_update) return SA_USED;
    if (s->snapshots>=s->config.snapshot_limit) return SA_FULL;
    if (!same_job(&s->job,i->input->job) || i->input->epoch!=s->epoch || i->color_policy>1
        || i->viewport!=s->anchor.viewport) return SA_STALE;
    if (!zero(i->scene,1024)) return SA_USED;
    uint32_t n=s->job.characters;
    SaPose p; if (sa_pose(s,&p)!=SA_OK) return SA_BAD;
    /* Validate before any destination write; preserve native flags. Reject
     * unsupported shapes rather than force bit80 to turn on a guessed path. */
    for (uint32_t k=0;k<n;++k) {
        const uint32_t *g=i->input->text+0x600/4+32*k;
        if ((g[0x58/4]&0x8fu)!=0x80u) return SA_UNKNOWN;
        for (uint32_t q=4;q<=11;++q) if (!bounded(real(g[q]))) return SA_BAD;
        float x=p.x+(real(g[4])-s->config.pivot_x)*p.scale_x;
        float y=p.y+(real(g[5])-s->config.pivot_y)*p.scale_y;
        if (!bounded(x) || !bounded(y) || !bounded(real(g[10])*p.scale_x)
            || !bounded(real(g[11])*p.scale_y)) return SA_BAD;
    }
    if (dp_job_scene(i->scene,i->input)!=DP_OK) return SA_BAD;
    for (uint32_t k=0;k<n;++k) {
        uint32_t *g=i->scene+0x400/4+32*k;
        g[4]=bits(p.x+(real(g[4])-s->config.pivot_x)*p.scale_x);
        g[5]=bits(p.y+(real(g[5])-s->config.pivot_y)*p.scale_y);
        g[10]=bits(real(g[10])*p.scale_x); g[11]=bits(real(g[11])*p.scale_y);
        if (i->color_policy==SA_CANDIDATE_ALPHA_BYTE3) for (uint32_t c=16;c<20;++c) {
            uint32_t a=(uint32_t)((float)(g[c]>>24)*p.alpha+0.5f);
            g[c]=(g[c]&0x00ffffffu)|(a<<24);
        }
    }
    s->last_snapshot_update=s->last_update; ++s->snapshots;
    /* Reserved detached scene metadata, outside EV534 owner/snapshot fields. */
    i->scene[10]=s->slot_generation; i->scene[11]=s->last_update;
    i->scene[12]=s->snapshots; i->scene[13]=i->color_policy;
    return SA_OK;
}
