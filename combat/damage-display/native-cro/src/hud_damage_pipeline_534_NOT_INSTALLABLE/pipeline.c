#include "pipeline.h"
_Static_assert(sizeof(DpObservation)==80, "observation ABI");
_Static_assert(sizeof(DpEvent)==52, "event ABI");
_Static_assert(sizeof(DpJob)==56, "job ABI");
_Static_assert(sizeof(DpPipeline)==1748, "pipeline ABI");
static void increment(uint32_t *p) { if (*p != UINT32_MAX) ++*p; }
static uint32_t valid(const DpPipeline *p) {
    return p->magic==DP_MAGIC && p->epoch && p->observation_head<DP_OBSERVATIONS
        && p->observation_count<=DP_OBSERVATIONS && p->event_head<DP_EVENTS
        && p->event_count<=DP_EVENTS && !(p->used_mask>>DP_OBSERVATIONS);
}
uint32_t dp_init(DpPipeline *p, uint32_t epoch) {
    const unsigned char *bytes=(const unsigned char *)p;
    if (!epoch) return DP_BAD;
    for (uint32_t i=0;i<sizeof(*p);++i) if (bytes[i]) return DP_BAD;
    p->epoch=epoch; p->magic=DP_MAGIC;
    return DP_OK;
}
/* Hot-side work: fixed-size scalar copy, no formatting/allocations/native calls.
 * Sequence is this bridge's epoch-local observation serial, NOT a body-part,
 * projectile or native ledger slot. Producer serial is retained separately.
 * Full raw ring drops oldest diagnostic observation, explicitly counted.
 */
uint32_t dp_observe(DpPipeline *p, const DpObservation *o) {
    if (!valid(p) || (o->kind!=DP_CONTRIBUTION && o->kind!=DP_HP_COMPLETE)
        || !o->sequence || o->reserved0 || o->reserved1) return DP_BAD;
    if (o->epoch!=p->epoch || o->sequence<=p->last_observation) return DP_STALE;
    uint32_t index=p->observation_head;
    unsigned char *dst=(unsigned char *)&p->observations[index];
    const unsigned char *src=(const unsigned char *)o;
    for (uint32_t i=0;i<sizeof(*o);++i) dst[i]=src[i];
    p->used_mask &= ~(1u<<index);
    p->last_observation=o->sequence;
    p->observation_head=(index+1u)%DP_OBSERVATIONS;
    if (p->observation_count<DP_OBSERVATIONS) ++p->observation_count;
    else increment(&p->dropped_observations);
    return DP_OK;
}
static uint32_t find(const DpPipeline *p, uint32_t sequence) {
    for (uint32_t i=0;i<DP_OBSERVATIONS;++i)
        if (p->observations[i].epoch==p->epoch && p->observations[i].sequence==sequence)
            return i;
    return DP_OBSERVATIONS;
}
/* Display/update-side correlation. Never select the latest attacker or infer a
 * pairing from equal values/time/FIFO. The external DpLink is mandatory and
 * remains unimplemented for live gameplay until the EV533 evidence exists.
 */
uint32_t dp_correlate(DpPipeline *p, const DpLink *l) {
    if (!valid(p) || !l->cause_token || l->proof!=DP_REQUIRED_PROOF) return DP_UNKNOWN;
    if (l->epoch!=p->epoch) return DP_STALE;
    uint32_t a=find(p,l->contribution_sequence), b=find(p,l->hp_sequence);
    if (a==DP_OBSERVATIONS || b==DP_OBSERVATIONS || a==b) return DP_UNKNOWN;
    if (p->used_mask & ((1u<<a)|(1u<<b))) return DP_USED;
    const DpObservation *c=&p->observations[a], *h=&p->observations[b];
    if (c->kind!=DP_CONTRIBUTION || h->kind!=DP_HP_COMPLETE || !c->victim
        || !c->generation || c->victim!=h->victim || c->generation!=h->generation
        || !c->thread || c->thread!=h->thread || !c->call_token || !h->call_token
        || c->source_class!=1 || !c->source_token || !c->contribution
        || c->contribution>INT32_MAX || !h->state0 || c->state0!=h->state0
        || h->state0!=h->state1 || h->state0!=h->state2 || h->complete!=1
        || h->old_hp>INT32_MAX || h->final_hp>INT32_MAX) return DP_UNKNOWN;
    if (h->final_hp>=h->old_hp) return DP_NO_LOSS;
    if (p->next_event==UINT32_MAX) return DP_BAD; /* no serial wrap */
    p->used_mask |= (1u<<a)|(1u<<b);
    if (p->event_count==DP_EVENTS) { increment(&p->dropped_events); return DP_FULL; }
    uint32_t index=(p->event_head+p->event_count)%DP_EVENTS;
    DpEvent *e=&p->events[index];
    e->epoch=p->epoch; e->sequence=++p->next_event;
    e->victim=c->victim; e->generation=c->generation;
    e->source_token=c->source_token; e->source_class=c->source_class;
    e->amount=h->old_hp-h->final_hp; /* raw_new_hp deliberately not used */
    e->contribution=c->contribution; e->old_hp=h->old_hp; e->final_hp=h->final_hp;
    e->cause_token=l->cause_token;
    e->contribution_sequence=c->sequence; e->hp_sequence=h->sequence;
    ++p->event_count;
    return DP_OK;
}
/* Full uint32 formatting. Zero is representable for diagnostics, but a zero
 * actual loss is never enqueued as a damage event. No clipping or saturation.
 */
uint32_t dp_format(uint32_t value, uint16_t text[DP_DIGITS+1]) {
    uint16_t reverse[DP_DIGITS]; uint32_t n=0;
    do { reverse[n++]=(uint16_t)('0'+value%10u); value/=10u; } while(value);
    for (uint32_t i=0;i<n;++i) text[i]=reverse[n-i-1];
    for (uint32_t i=n;i<=DP_DIGITS;++i) text[i]=0;
    return n;
}
/* Each job is caller-owned fresh storage. A job can be claimed only once;
 * changing epoch invalidates admission, never resets/rearms its renderer.
 */
uint32_t dp_take_job(DpPipeline *p, DpJob *job) {
    if (!valid(p)) return DP_BAD;
    const unsigned char *bytes=(const unsigned char *)job;
    for (uint32_t i=0;i<sizeof(*job);++i) if (bytes[i]) return DP_SLOT_USED;
    if (!p->event_count) return DP_EMPTY;
    const DpEvent *e=&p->events[p->event_head];
    if (e->epoch!=p->epoch || !e->amount) return DP_BAD;
    job->epoch=e->epoch; job->event_sequence=e->sequence; job->victim=e->victim;
    job->generation=e->generation; job->source_class=e->source_class;
    job->amount=e->amount; job->characters=dp_format(e->amount,job->text);
    job->state=1;
    p->event_head=(p->event_head+1u)%DP_EVENTS; --p->event_count;
    return DP_OK;
}
uint32_t dp_job_admit(const DpJob *job, uint32_t epoch) {
    if (job->state!=1 || !epoch || job->epoch!=epoch || !job->event_sequence
        || !job->victim || !job->generation || job->source_class!=1 || !job->amount
        || job->characters<1 || job->characters>DP_DIGITS || job->padding) return DP_BAD;
    uint16_t expected[DP_DIGITS+1];
    if (dp_format(job->amount,expected)!=job->characters) return DP_BAD;
    for (uint32_t i=0;i<=DP_DIGITS;++i) if (job->text[i]!=expected[i]) return DP_BAD;
    return DP_OK;
}
uint32_t dp_retire_epoch(DpPipeline *p, uint32_t epoch) {
    if (!valid(p) || !epoch || epoch<=p->epoch) return DP_BAD;
    /* Caller supplies a monotonically increasing generation and excludes all
     * concurrent observers. No native resources are released by this function. */
    for (uint32_t i=0;i<p->observation_count;++i) increment(&p->invalidated_observations);
    for (uint32_t i=0;i<p->event_count;++i) increment(&p->invalidated_events);
    p->epoch=epoch; p->last_observation=0; p->next_event=0;
    p->observation_head=p->observation_count=p->used_mask=0;
    p->event_head=p->event_count=0;
    return DP_OK;
}
uint32_t dp_scene(uint32_t *scene, const uint32_t *text,
                  const uint32_t *scratch, const uint32_t *capture) {
    uint32_t n=text[0x2d8/4];
    if (text[0]!=2 || text[1]!=1 || text[2]!=(uint32_t)(text+0x600/4)
        || n<1 || n>DP_DIGITS || text[0xc98/4]!=n || scratch[7] || scratch[8]
        || capture[0]!=1 || !capture[1] || capture[1]!=capture[224/4]) return DP_BAD;
    for (uint32_t i=0;i<1024;++i) if (scene[i]) return DP_BAD;
    for (uint32_t i=0;i<n;++i) {
        const uint32_t *g=text+0x600/4+32*i;
        if (g[1]!=0x80000000u || g[2]!=0x80000000u) return DP_BAD;
    }
    uint32_t *owner=scene+0x100/4, *s=scene+0x180/4, *table=scene+0x1c0/4;
    uint32_t *binding=scene+0x200/4, *glyphs=scene+0x400/4, *nodes=scene+0x900/4;
    for (uint32_t i=0;i<10;++i) s[i]=scratch[i];
    s[1]=(uint32_t)table; s[2]=1; table[0]=(uint32_t)binding;
    binding[0xd0/4]=capture[1];
    for (uint32_t i=0;i<n;++i) {
        uint32_t *g=glyphs+32*i, *node=nodes+9*i;
        for (uint32_t j=0;j<32;++j) g[j]=text[0x600/4+32*i+j];
        g[1]=g[2]=0; g[0x58/4]=(g[0x58/4]&255u)|(i<<8);
        node[2]=(uint32_t)g; node[4]=0x100;
        node[5]=(i+1u<n)?(uint32_t)(node+9):0;
    }
    owner[2]=(uint32_t)nodes;
    uint32_t *snapshot=scene+0x80/4;
    snapshot[0]=(uint32_t)owner; snapshot[1]=(uint32_t)s;
    snapshot[2]=(uint32_t)table; snapshot[3]=(uint32_t)binding;
    snapshot[4]=capture[1]; snapshot[5]=(uint32_t)glyphs; snapshot[6]=(uint32_t)nodes;
    scene[1]=n; scene[0]=0x34335344u;
    return DP_OK;
}
uint32_t dp_job_scene(uint32_t *scene, const DpSceneInput *i) {
    if (dp_job_admit(i->job,i->epoch)!=DP_OK) return DP_BAD;
    if (i->text[0x2d8/4]!=i->job->characters) return DP_BAD;
    const uint16_t *text=(const uint16_t *)((const unsigned char *)i->text+0xca0);
    for (uint32_t j=0;j<=DP_DIGITS;++j) if (text[j]!=i->job->text[j]) return DP_BAD;
    if (dp_scene(scene,i->text,i->scratch,i->capture)!=DP_OK) return DP_BAD;
    scene[2]=i->epoch; scene[3]=i->job->event_sequence;
    scene[4]=i->job->victim; scene[5]=i->job->generation; scene[6]=i->job->amount;
    scene[7]=1; /* identity bound, independent of CPU batch state at+20 */
    return DP_OK;
}
extern uint32_t dp_private_texture_gate(uint32_t *,uint32_t *,uint32_t *,
                                       uint32_t *,uint32_t *,uint32_t);
uint32_t dp_submit_scene(uint32_t *scene, const DpJob *job, uint32_t epoch,
                         uint32_t *renderer) {
    if (dp_job_admit(job,epoch)!=DP_OK || scene[0]!=0x34335344u || scene[7]!=1
        || scene[1]!=job->characters || scene[2]!=epoch || scene[3]!=job->event_sequence
        || scene[4]!=job->victim || scene[5]!=job->generation || scene[6]!=job->amount)
        return DP_BAD;
    if (scene[8]) return DP_SLOT_USED;
    uint32_t *snapshot=scene+0x80/4;
    /* Exact independently owned layout, not a numeric-pointer lifetime proof. */
    if (snapshot[0]!=(uint32_t)(scene+0x100/4) || snapshot[1]!=(uint32_t)(scene+0x180/4)
        || snapshot[2]!=(uint32_t)(scene+0x1c0/4) || snapshot[3]!=(uint32_t)(scene+0x200/4)
        || snapshot[5]!=(uint32_t)(scene+0x400/4) || snapshot[6]!=(uint32_t)(scene+0x900/4))
        return DP_BAD;
    uint32_t *owner=scene+0x100/4,*scratch=scene+0x180/4;
    if (owner[16] || scratch[7] || scratch[8]) return DP_BAD;
    if (!scratch[0] || (scratch[0]&3u) || scratch[9]>1) return DP_BAD;
    const uint32_t *backing=(const uint32_t *)scratch[0];
    if (backing[9]!=DP_DIGITS || backing[12]!=80 || !backing[scratch[9]]
        || (backing[scratch[9]]&3u)) return DP_BAD;
    const uint32_t *reference=(const uint32_t *)backing[scratch[9]];
    if (reference[5]!=DP_DIGITS*80 || ((reference[4]>>8)&255u)!=0
        || !backing[6] || (backing[6]&15u) || backing[6]!=reference[6]
        || backing[6]!=reference[9]) return DP_BAD;
    scene[8]=1; /* Never retry if native traversal faults or does not return. */
    scene[9]=dp_private_texture_gate(owner,renderer,scratch,scene+0x900/4,
                                    snapshot,job->characters);
    if (owner[16]!=job->characters || scratch[7]!=job->characters || scratch[8])
        return DP_BAD;
    scene[8]=2; /* CPU returned/count check only, no GPU/cache completion claim. */
    return DP_OK;
}
