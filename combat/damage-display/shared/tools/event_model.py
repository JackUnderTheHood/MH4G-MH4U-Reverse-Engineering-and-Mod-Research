"""Portable scalar helpers for synthetic damage-attribution experiments.

The confirmation rule is based on the authored EV534 prototype. These types
describe analytical evidence and do not define the CRO or 3GX wire format.
"""

from dataclasses import dataclass
from enum import IntEnum, IntFlag


class EvidenceKind(IntEnum):
    CONTRIBUTION = 1
    HP_COMPLETE = 2


class Proof(IntFlag):
    IDENTITY = 1
    CAUSALITY = 2
    EXCLUSIVE = 4
    FINAL_COMMIT = 8


REQUIRED_PROOF = Proof.IDENTITY | Proof.CAUSALITY | Proof.EXCLUSIVE | Proof.FINAL_COMMIT
MAX_HP = 0x7FFFFFFF
MAX_U32 = 0xFFFFFFFF


@dataclass(frozen=True)
class Observation:
    kind: EvidenceKind
    epoch: int
    sequence: int
    victim: int
    generation: int
    thread: int
    call_token: int
    state: int
    source_class: int = 0
    source_token: int = 0
    contribution: int = 0
    old_hp: int = 0
    raw_new_hp: int = 0
    final_hp: int = 0
    state_after: int = 0
    state_final: int = 0
    complete: bool = False


@dataclass(frozen=True)
class Link:
    epoch: int
    contribution_sequence: int
    hp_sequence: int
    cause_token: int
    proof: Proof


@dataclass(frozen=True)
class ConfirmedLoss:
    epoch: int
    victim: int
    generation: int
    source_token: int
    contribution_sequence: int
    hp_sequence: int
    cause_token: int
    contribution: int
    actual_hp_loss: int


def _positive_u32(value: int) -> bool:
    return isinstance(value, int) and 0 < value <= MAX_U32


def confirm_loss(contribution: Observation, hp: Observation, link: Link) -> ConfirmedLoss | None:
    """Apply the detached EV534 hunter correlation to externally qualified scalars.

    A proof flag describes a separately established causal relation. This
    function cannot establish identity or final commit by observing flags alone.
    A consumer must track used observations in its own serialized epoch state.
    """
    if (contribution.kind != EvidenceKind.CONTRIBUTION or hp.kind != EvidenceKind.HP_COMPLETE
            or not _positive_u32(link.epoch) or contribution.epoch != link.epoch or hp.epoch != link.epoch
            or not _positive_u32(link.cause_token) or link.proof != REQUIRED_PROOF
            or not _positive_u32(contribution.sequence) or not _positive_u32(hp.sequence)
            or contribution.sequence == hp.sequence
            or contribution.sequence != link.contribution_sequence or hp.sequence != link.hp_sequence
            or not _positive_u32(contribution.victim) or contribution.victim != hp.victim
            or not _positive_u32(contribution.generation) or contribution.generation != hp.generation
            or not _positive_u32(contribution.thread) or contribution.thread != hp.thread
            or not _positive_u32(contribution.call_token) or not _positive_u32(hp.call_token)
            or contribution.source_class != 1 or not _positive_u32(contribution.source_token)
            or not 0 < contribution.contribution <= MAX_HP or not _positive_u32(hp.state)
            or not contribution.state == hp.state == hp.state_after == hp.state_final
            or not hp.complete or not 0 <= hp.final_hp < hp.old_hp <= MAX_HP):
        return None
    return ConfirmedLoss(link.epoch, contribution.victim, contribution.generation, contribution.source_token,
                         contribution.sequence, hp.sequence, link.cause_token,
                         contribution.contribution, hp.old_hp - hp.final_hp)


def format_uint32(value: int) -> str:
    """Format all unsigned 32-bit values without a three-digit or HP-range cap."""
    if not isinstance(value, int) or not 0 <= value <= MAX_U32:
        raise ValueError("value is outside uint32")
    return str(value)
