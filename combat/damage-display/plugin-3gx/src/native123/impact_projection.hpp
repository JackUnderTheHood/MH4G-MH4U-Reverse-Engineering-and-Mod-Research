#pragma once

#include <stdint.h>

namespace DamageDisplay {

struct ImpactPoint {
    float x, y, z;
    uint32_t valid;
};

enum class PlacementKind : uint32_t { Fixed, Hidden, World };

struct Placement {
    float x, y;
    PlacementKind kind;

    bool SameAs(const Placement &other) const {
        return kind == other.kind && x == other.x && y == other.y;
    }
};

struct ImpactClip {
    float x, y, w;
    uint32_t flags;
};

struct ImpactCamera {
    float view[16], projection[16];
    float origin[3];

    bool OrdinaryPerspective() const {
        for (unsigned i = 0; i < 16; ++i)
            if (!__builtin_isfinite(view[i]) || !__builtin_isfinite(projection[i])) return false;
        for (float offset : origin)
            if (!__builtin_isfinite(offset)) return false;
        return view[3] == 0 && view[7] == 0 && view[11] == 0 && view[15] == 1 &&
               projection[0] > 0 && projection[5] > 0 &&
               projection[1] == 0 && projection[4] == 0 &&
               projection[3] == 0 && projection[7] == 0 &&
               projection[11] < 0 && projection[15] == 0;
    }

    Placement Project(const ImpactPoint &point, ImpactClip *sample = nullptr) const {
        // The hit observer copies world points. The raw camera view consumes that space.
        // Renderer rebasing is measured for diagnostics and is not part of this transform.
        const float dx = point.x;
        const float dy = point.y;
        const float dz = point.z;
        const float x = dx * view[0] + dy * view[4] + dz * view[8] + view[12];
        const float y = dx * view[1] + dy * view[5] + dz * view[9] + view[13];
        const float z = dx * view[2] + dy * view[6] + dz * view[10] + view[14];
        const float w = z * projection[11];
        const float clipX = x * projection[0] + z * projection[8] + projection[12];
        const float clipY = y * projection[5] + z * projection[9] + projection[13];
        const bool invalid = !__builtin_isfinite(w) || !__builtin_isfinite(clipX) || !__builtin_isfinite(clipY);
        const bool behind = w <= 0.0001f;
        const bool outside = clipX < -w || clipX > w || clipY < -w || clipY > w;
        if (sample) {
            const uint32_t flags = invalid ? 1 : behind ? 2 : outside ? 4 : 8;
            *sample = {clipX, clipY, w, flags};
        }
        if (invalid || behind || outside) return {0, 0, PlacementKind::Hidden};
        // The native upper text coordinates are centered, with left and up positive.
        return {-200.0f * (clipX / w), 120.0f * (clipY / w), PlacementKind::World};
    }
};

}
