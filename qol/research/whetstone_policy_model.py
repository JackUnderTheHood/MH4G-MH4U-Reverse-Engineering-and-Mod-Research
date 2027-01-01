"""Offline policy reference, NOT an installed CRO or native adapter.

Item kinds are framework-normalized values, not native item IDs.
None means preserve the original native call arguments.
The framework must validate object identity and epoch again at writeback.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Snapshot:
    version: int
    epoch: int
    current: int
    limit: int
    native_delta: int
    item_kind: str
    successful_recovery: bool
    adapter_validated: bool
    module_healthy: bool
    reentrant: bool


def recovery_delta(s: Snapshot, active_epoch: int):
    if (s.version != 1 or s.epoch <= 0 or s.epoch != active_epoch
            or not s.successful_recovery or not s.adapter_validated
            or not s.module_healthy or s.reentrant
            or s.item_kind not in ('whetstone', 'supply_whetstone')):
        return None
    if not (0 <= s.current <= s.limit <= 32767 and s.limit > 0
            and 0 < s.native_delta <= 32767):
        return None
    gap = s.limit - s.current
    # If native recovery already suffices, retain native argument/side effects.
    # In particular do not change a full-gauge call into a zero-delta call.
    return gap if gap > s.native_delta else None
