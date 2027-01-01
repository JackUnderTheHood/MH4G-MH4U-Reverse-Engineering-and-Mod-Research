"""Address-free diagnostic cycle tracking; never authorizes game writes.

The native adapter must separately prove fresh selection, normal exit, current
held input and eligibility. A matched diagnostic pair is insufficient.
"""
from dataclasses import dataclass

FAMILIES={0:'gather',2:'mine',3:'catch',4:'carve'}

@dataclass(frozen=True)
class Sample:
    epoch: int
    sequence: int
    player: int
    event: int
    selector: int
    payload: int
    type_raw: int
    phase_bytes: int
    input_word: int
    completion: int

@dataclass(frozen=True)
class Pair:
    epoch: int
    player: int
    start_sequence: int
    completion_sequence: int
    family: str
    payload: int
    entry_type: int
    completion_type: int
    # No stable-target identity, area or permission token can be inferred here.

class CycleTracker:
    def __init__(self):
        self.epoch=0
        self.sequence=0
        self.start=None
        self.superseded=0
        self.gaps=0

    def reset(self, epoch):
        self.epoch=epoch
        self.sequence=0
        self.start=None

    def ingest(self, sample: Sample, active_epoch: int):
        if self.epoch!=active_epoch: self.reset(active_epoch)
        if active_epoch<=0 or sample.epoch!=active_epoch:
            self.start=None
            return None
        if sample.sequence<=self.sequence: return None
        if sample.sequence!=self.sequence+1:
            self.gaps+=1
            self.start=None
        self.sequence=sample.sequence
        if (sample.player<=0 or sample.selector not in FAMILIES
                or not (sample.input_word & 0x20)):
            self.start=None
            return None
        phase=(sample.phase_bytes>>8)&255
        special=(sample.phase_bytes>>24)&255
        if sample.event==1 and phase==0:
            if self.start is not None: self.superseded+=1
            self.start=sample
            return None
        start=self.start
        self.start=None  # consume or discard, including malformed completion
        if (sample.event!=2 or not sample.completion or phase!=2 or special
                or start is None or sample.epoch!=start.epoch
                or sample.player!=start.player or sample.selector!=start.selector
                or sample.payload!=start.payload):
            return None
        return Pair(sample.epoch,sample.player,start.sequence,sample.sequence,
                    FAMILIES[sample.selector],sample.payload,start.type_raw,sample.type_raw)
