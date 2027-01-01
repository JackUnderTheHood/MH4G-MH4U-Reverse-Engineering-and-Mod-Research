"""Q9 offline reference policy, not installed code or native-field semantics.

Adapters must produce validated, copied semantic events. IDs below are opaque
identity tokens including generation, never reusable guest addresses. This
model cannot infer completion, reward, or eligibility from an animation cursor.
"""
from dataclasses import dataclass

FAMILIES = frozenset(('gather', 'mine', 'catch', 'carve'))


@dataclass(frozen=True)
class Event:
    abi: int
    epoch: int
    sequence: int
    player: int
    area: int
    target: int
    family: str
    cycle: int
    kind: str  # started / completed / offer / interrupted
    held_a: bool
    validated: bool = True
    healthy: bool = True
    reentrant: bool = False
    transition: bool = False
    active: bool = True
    available: bool = True
    native_eligible: bool = True


@dataclass(frozen=True)
class Request:
    epoch: int
    sequence: int
    player: int
    area: int
    target: int
    family: str
    completed_cycle: int
    operation: str = 'offer_native_repeat'


class RepeatPolicy:
    """One request per proven completion; release never cancels a transaction."""
    def __init__(self, enabled=FAMILIES):
        self.enabled = frozenset(enabled) & FAMILIES
        self.epoch = 0
        self.sequence = 0
        self.owner = None
        self.cycle = 0
        self.completed = False
        self.requested = False

    def clear(self):
        self.owner = None
        self.cycle = 0
        self.completed = False
        self.requested = False

    def update(self, e: Event, active_epoch: int):
        # Caller owns the current epoch; delayed packets must not switch it back.
        if self.epoch != active_epoch:
            self.epoch = active_epoch
            self.sequence = 0
            self.clear()
        if (e.abi != 1 or active_epoch <= 0 or e.epoch != active_epoch
                or not e.validated or not e.healthy or e.reentrant
                or e.transition or not e.active or not e.available
                or e.player <= 0 or e.target <= 0 or e.area < 0
                or e.family not in self.enabled or not e.held_a):
            self.clear()
            return None
        if e.sequence <= self.sequence:
            return None
        self.sequence = e.sequence
        owner = (e.player, e.area, e.target, e.family)
        if e.kind == 'started':
            # Native start, not a policy request, creates a new cycle.
            if e.cycle <= 0 or (owner == self.owner and e.cycle <= self.cycle):
                return None
            self.owner, self.cycle = owner, e.cycle
            self.completed = self.requested = False
            return None
        if owner != self.owner or e.cycle != self.cycle or e.kind == 'interrupted':
            self.clear()
            return None
        if e.kind == 'completed':
            self.completed = True
            return None
        if (e.kind == 'offer' and self.completed and not self.requested
                and e.native_eligible):
            self.requested = True
            return Request(e.epoch, e.sequence, e.player, e.area, e.target,
                           e.family, e.cycle)
        return None


def revalidate(request: Request, now: Event, active_epoch: int):
    """Central adapter must reject stale requests immediately before use."""
    return (request.operation == 'offer_native_repeat' and now.kind == 'offer'
            and now.abi == 1 and active_epoch > 0
            and request.epoch == now.epoch == active_epoch
            and request.sequence == now.sequence
            and (request.player, request.area, request.target, request.family,
                 request.completed_cycle) ==
                (now.player, now.area, now.target, now.family, now.cycle)
            and now.family in FAMILIES and now.validated and now.healthy
            and now.held_a and now.active and now.available and now.native_eligible
            and not now.reentrant and not now.transition)
