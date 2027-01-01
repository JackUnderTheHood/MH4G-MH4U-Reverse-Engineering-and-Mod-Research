/* EV534 offline ordinary-ABI library. NO hook, guest address or synchronization.
 * Caller owns all disjoint extents and serializes every invocation. Observation
 * inputs are already copied scalar records, not pointers to native objects.
 * A live adapter must prove coherence, identity and causality independently.
 */
#ifndef DP534_H
#define DP534_H
#include <stdint.h>
#define DP_OBSERVATIONS 16u
#define DP_EVENTS 8u
#define DP_DIGITS 10u
#define DP_MAGIC 0x34335044u
enum { DP_OK=1, DP_BAD=2, DP_STALE=3, DP_FULL=4, DP_UNKNOWN=5,
       DP_USED=6, DP_NO_LOSS=7, DP_EMPTY=8, DP_SLOT_USED=9 };
enum { DP_CONTRIBUTION=1, DP_HP_COMPLETE=2 };
/* These bits record an upstream proof, not a mechanism that establishes it. */
enum { DP_IDENTITY=1, DP_CAUSAL=2, DP_EXCLUSIVE=4, DP_FINAL_COMMIT=8,
       DP_REQUIRED_PROOF=15 };
typedef struct {
    uint32_t kind, epoch, sequence, victim, generation, source_token;
    uint32_t source_class, contribution, state0, state1, state2;
    uint32_t old_hp, raw_new_hp, final_hp, call_token, thread, complete;
    uint32_t producer_sequence, reserved0, reserved1;
} DpObservation;
typedef struct {
    uint32_t epoch, contribution_sequence, hp_sequence, cause_token, proof;
} DpLink;
typedef struct {
    uint32_t epoch, sequence, victim, generation, source_token, source_class;
    uint32_t amount, contribution, old_hp, final_hp, cause_token;
    uint32_t contribution_sequence, hp_sequence;
} DpEvent;
typedef struct {
    uint32_t state, epoch, event_sequence, victim, generation, source_class;
    uint32_t amount, characters;
    uint16_t text[DP_DIGITS+1];
    uint16_t padding;
} DpJob;
typedef struct {
    uint32_t magic, epoch, last_observation, next_event;
    uint32_t observation_head, observation_count, used_mask;
    uint32_t event_head, event_count, dropped_observations, dropped_events;
    uint32_t invalidated_observations, invalidated_events;
    DpObservation observations[DP_OBSERVATIONS];
    DpEvent events[DP_EVENTS];
} DpPipeline;
uint32_t dp_init(DpPipeline *, uint32_t epoch);
uint32_t dp_observe(DpPipeline *, const DpObservation *);
uint32_t dp_correlate(DpPipeline *, const DpLink *);
uint32_t dp_take_job(DpPipeline *, DpJob *);
uint32_t dp_job_admit(const DpJob *, uint32_t epoch);
uint32_t dp_retire_epoch(DpPipeline *, uint32_t new_epoch);
uint32_t dp_format(uint32_t value, uint16_t text[DP_DIGITS+1]);
/* Detached CPU scene only. Storage is independently owned 4096 bytes, not H.
 * Prepared text8192, scratch40 and capture252 must remain pinned/disjoint. */
uint32_t dp_scene(uint32_t *scene, const uint32_t *text,
                  const uint32_t *scratch, const uint32_t *capture);
typedef struct {
    const uint32_t *text, *scratch, *capture;
    const DpJob *job;
    uint32_t epoch;
} DpSceneInput;
uint32_t dp_job_scene(uint32_t *scene, const DpSceneInput *);
/* One initial CPU batch only; not the recurringEV532 display-window adapter. */
uint32_t dp_submit_scene(uint32_t *scene, const DpJob *, uint32_t epoch,
                         uint32_t *renderer);
#endif
