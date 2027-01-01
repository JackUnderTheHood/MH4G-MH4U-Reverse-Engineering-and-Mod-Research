"""Small offline semantic model of selected authored Valor policies.

This model accepts synthetic inputs and has no native calls, assets or actor memory.
It records expectations for state and timing boundaries, not full game execution.
"""
from dataclasses import dataclass
from enum import Enum, auto


class Stage(Enum):
    NATIVE = auto()
    OPENING = auto()
    SWING = auto()
    RECOVERY = auto()


@dataclass
class Discharge:
    phials: int
    stage: Stage = Stage.NATIVE
    spent: bool = False
    second_window: bool = False
    buffered: bool = False

    def cancel(self) -> str:
        result = "none" if self.stage is Stage.NATIVE else "release"
        self.stage = Stage.NATIVE
        self.spent = self.second_window = self.buffered = False
        return result

    def sample(self, clock: float, plain_a: bool, native_ii_swing: bool = False,
               eligible: bool = True) -> str:
        if not eligible:
            return self.cancel()
        from_ii = self.stage is Stage.NATIVE and native_ii_swing
        start, end = (116, 140) if from_ii else (114, 148)
        if (not from_ii and self.stage is not Stage.SWING) or not start - 20 <= clock <= end:
            self.buffered = False
            return "none"
        self.buffered |= plain_a
        if not self.buffered or clock < start:
            return "none"
        self.buffered = False
        if not from_ii:
            self.cancel()
            return "request_ii"
        self.stage = Stage.OPENING
        self.spent = self.phials > 0
        self.phials -= int(self.spent)
        self.second_window = False
        return "start_iii"

    def motion_end(self) -> str:
        if self.stage is Stage.OPENING:
            self.stage = Stage.SWING
            return "start_swing"
        if self.stage is Stage.SWING:
            self.stage = Stage.RECOVERY
            self.buffered = False
            return "start_recovery"
        if self.stage is Stage.RECOVERY:
            return self.cancel()
        return "none"

    def second_burst(self) -> bool:
        if self.stage is not Stage.SWING or not self.spent or self.second_window:
            return False
        self.second_window = True
        return True


def transfer_buffer(old, new, cache, slots=48):
    """Keep a queued byte at the first exactly matching row in a replacement table."""
    def active(rows):
        for index, row in enumerate(rows[:slots]):
            if row[0] == 0xff:
                return
            yield index, row

    retained = [0] * slots
    for index, row in active(old):
        if not cache[index]:
            continue
        for target, candidate in active(new):
            if candidate == row:
                retained[target] = cache[index]
                break
    return retained


@dataclass
class SwordStep:
    lateral: bool
    hybrid_red: bool
    blocked: bool = False
    alive: bool = True
    roundslash_buffered: bool = False

    def sample_guard(self, clock: float, recoil: int, *, actual_result: bool = True,
                     evasion_timer: float = 0.0) -> bool:
        """Recoil grades 3/4 survive, 5 interrupts. No guard result from an evaded hit."""
        if not self.alive or not 0 <= clock < 20 or evasion_timer > 0 or not actual_result:
            return False
        if recoil == 5:
            self.alive = False
            self.roundslash_buffered = False
            return True
        if recoil not in (3, 4):
            return False
        self.blocked = self.lateral
        self.roundslash_buffered = False
        return True

    def sample_x(self, clock: float, pressed: bool, chord_pending: bool = False) -> str:
        if not self.alive or chord_pending:
            self.roundslash_buffered = False
            return "none"
        if self.hybrid_red and self.lateral and not self.blocked:
            if not 10 <= clock <= 44:
                self.roundslash_buffered = False
                return "none"
            self.roundslash_buffered |= pressed
            if self.roundslash_buffered and clock >= 20:
                self.roundslash_buffered = False
                return "roundslash"
            return "none"
        if pressed and clock >= 26:
            return "rising_slash"
        return "none"


@dataclass
class ValorGauge:
    points: int = 0
    blue: bool = False
    decay_left: float = 60.0

    def gain(self, points: int) -> None:
        if points <= 0:
            return
        if self.blue:
            points = max(1, int(points * 0.2))
        self.points = min(1000, self.points + points)
        self.blue = self.blue or self.points == 1000
        self.decay_left = 60.0

    def tick(self, delta: float) -> None:
        if not self.blue or delta <= 0:
            return
        self.decay_left -= delta * 0.7
        if self.decay_left <= 0:
            self.points = max(0, self.points - 15)
            self.blue = self.points > 0
            self.decay_left = 60.0


def hybrid_load_followup(red_at_commit: bool) -> str:
    """An already committed ED II retains its own route through later red expiry."""
    return "ed_ii" if red_at_commit else "ed_i"


def blue_impact_stun(*, local_blue: bool, subtype: int, tier: int, old: int) -> int:
    return 40 if local_blue and subtype in (1, 3) and tier == 0 and old == 30 else old


def q18_uses_screen_sector(enabled: bool, local: bool, row_admitted: bool,
                           matched_arguments: bool, row_shape_matches: bool) -> bool:
    """Exact native-pointer whitelist is distinct from matching command contents."""
    return enabled and local and row_admitted and matched_arguments and row_shape_matches
