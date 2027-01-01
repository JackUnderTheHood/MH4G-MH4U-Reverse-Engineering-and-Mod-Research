"""Executable host reference, NOT guest code or an Azahar loader.

Backend owns mapping, allocation, descriptor validation and native object checks.
Calls are serialized on the framework scheduler; this is not a lock-free protocol.
Never free resources after an unconfirmed unload/shutdown.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Identity:
    epoch: int
    player: int
    state: int


class Lifecycle:
    def __init__(self, backend):
        self.backend = backend
        self.ready = False
        self.identity = None
        self.inflight = 0
        self.allocated = False
        self.mapped = False
        self.init_attempted = False
        self.shutdown_done = False
        self.fault = None

    def start(self, identity):
        if self.ready or self.allocated or self.mapped or self.fault:
            return False
        if not self.backend.identity_valid(identity):
            return False
        try:
            # Backend must return failure without leaving hidden owned resources.
            self.allocated = bool(self.backend.allocate())
            if not self.allocated:
                raise RuntimeError('allocate')
            self.mapped = bool(self.backend.map())
            if not self.mapped:
                raise RuntimeError('map')
            if not self.backend.validate():
                raise RuntimeError('validate')
            self.init_attempted = True
            # Return zero is ambiguous for module v1; inspect RW postconditions.
            self.backend.init(identity)
            if not self.backend.init_confirmed(identity):
                raise RuntimeError('init_postcondition')
            if not self.backend.identity_valid(identity):
                raise RuntimeError('identity_changed')
            self.identity = identity
            self.ready = True  # publication last
            return True
        except RuntimeError as exc:
            self.fault = str(exc)
            self.revoke()
            self.cleanup()
            return False

    def acquire(self, identity):
        if (not self.ready or self.inflight or identity != self.identity
                or not self.backend.identity_valid(identity)):
            return False
        self.inflight = 1
        return True

    def release(self):
        if self.inflight != 1:
            raise RuntimeError('unbalanced_release')
        self.inflight = 0

    def revoke(self):
        self.ready = False
        self.identity = None

    def cleanup(self):
        self.revoke()
        if self.inflight:
            return False
        try:
            if self.mapped:
                if self.init_attempted and not self.shutdown_done:
                    if not self.backend.shutdown():
                        raise RuntimeError('shutdown_unconfirmed')
                    self.shutdown_done = True
                if not self.backend.unmap():
                    raise RuntimeError('unload_unconfirmed')
                self.mapped = False
            if self.allocated:
                if not self.backend.free():
                    raise RuntimeError('free_unconfirmed')
                self.allocated = False
            self.init_attempted = False
            self.shutdown_done = False
            return True
        except RuntimeError as exc:
            self.fault = str(exc)
            return False

    def clear_fault(self):
        if self.ready or self.inflight or self.mapped or self.allocated:
            return False
        self.fault = None
        return True
