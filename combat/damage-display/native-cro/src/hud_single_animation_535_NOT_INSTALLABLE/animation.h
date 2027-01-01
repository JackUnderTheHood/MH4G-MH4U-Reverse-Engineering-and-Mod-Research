/* EV535 detached single-event presentation. No live hook or native clock.
 * All extents must be readable, independently owned, disjoint and serialized.
 * Fresh storage means never previously published; zeroing old GPU storage is
 * not an admissible way to obtain fresh storage. No function releases it.
 */
#ifndef SA535_H
#define SA535_H
#include "../hud_damage_pipeline_534_NOT_INSTALLABLE/pipeline.h"
enum { SA_OK=1, SA_BAD=2, SA_STALE=3, SA_FULL=4, SA_UNKNOWN=5,
       SA_USED=6, SA_HIDDEN=7, SA_UNCHANGED=8, SA_OUTSIDE=9 };
enum { SA_IN=1, SA_HOLD=2, SA_OUT=3, SA_DONE=4, SA_RETIRED=5 };
enum { SA_FIXED_HUD=1, SA_PROJECTED_HUD=2 };
enum { SA_SYNTHETIC_EVENT=1, SA_VERIFIED_BOUNDARY_EVENT=2,
       SA_HELPER_ONLY_EVENT=3 };
enum { SA_SPACE_UNKNOWN=0, SA_DECLARED_WORLD=1 };
/* Explicit CPU experiment, NOT a proved native alpha-channel contract. */
enum { SA_KEEP_PACKED_COLORS=0, SA_CANDIDATE_ALPHA_BYTE3=1 };
typedef struct {
    uint32_t in_us, hold_us, out_us, snapshot_limit;
    float rise_units, pivot_x, pivot_y, base_alpha;
} SaConfig;
typedef struct {
    uint32_t epoch, victim, generation, viewport, kind;
    float x, y;
} SaAnchor;
typedef struct {
    uint32_t magic, state, epoch, slot_generation, last_update, age_us;
    uint32_t snapshots, last_snapshot_update;
    DpJob job;
    SaConfig config;
    SaAnchor anchor;
} SaSlot;
typedef struct {
    const DpJob *job;
    const SaConfig *config;
    const SaAnchor *anchor;
    uint32_t epoch, slot_generation, update_id, evidence_kind;
} SaStart;
typedef struct {
    uint32_t epoch, slot_generation, update_id, delta_us, viewport;
} SaUpdate;
typedef struct {
    uint32_t magic, epoch, slot_generation, event_sequence, update_id, age_us;
    uint32_t phase, visible;
    float scale_x, scale_y, offset_y, text_alpha, all_alpha, alpha, x, y;
} SaPose;
typedef struct {
    uint32_t epoch, event_sequence, victim, generation, space, position_valid;
    uint32_t raw_xyz[3];
    uint32_t part_token, part_valid;
} SaContact;
/* Caller-declared row-major clip=M*[x,y,z,1], NDC z in [-1,1], screen y down.
 * This convention is a synthetic adapter contract, not an MH4G discovery. */
typedef struct {
    uint32_t epoch, viewport, space, convention;
    float matrix[16];
    float left, top, width, height, min_w;
} SaProjection;
typedef struct {
    uint32_t *scene;
    const DpSceneInput *input;
    uint32_t color_policy, viewport;
} SaSnapshot;
uint32_t sa_start(SaSlot *, const SaStart *);
uint32_t sa_update(SaSlot *, const SaUpdate *);
uint32_t sa_pose(const SaSlot *, SaPose *);
uint32_t sa_retire(SaSlot *, uint32_t new_epoch);
uint32_t sa_copy_contact(SaContact *, const SaContact *);
uint32_t sa_project(const SaContact *, const SaProjection *,
                    const DpJob *, SaAnchor *);
/* Creates one NEW unpublished scene from immutable prepared text. Same update
 * cannot emit twice, even if native submission later fails. Does not submit. */
uint32_t sa_snapshot(SaSlot *, const SaSnapshot *);
#endif
