"""Run short calls in a large offline survey without creating a host timer thread for each row."""
from __future__ import annotations

import time
from native_index import require
from replay_native import Replay, STACK, RETURN, u32


class Batch(Replay):
    """One checked program. Keep the instruction bound and check the deadline from the code hook."""
    budget = 15000
    seconds = 1.5

    def _visit(self,uc,pc,size,user):
        if not (len(self.trace)&1023) and time.monotonic()>self.deadline:
            self.halted = pc
            uc.emu_stop()
            return
        super()._visit(uc,pc,size,user)

    def run(self,name,entry,*args,stubs=None,stack=()):
        require(len(args)<=4 and len(stack)<20 and 0<self.budget<=500000 and
                0<self.seconds<=10,"Invalid bounded test")
        self.events.clear()
        self.trace.clear()
        self.stubs = stubs or {}
        self.halted = None
        uc,a = self.uc,self.a
        uc.reg_write(a.UC_ARM_REG_CPSR,0x13)
        for i,r in enumerate(self.regs):
            uc.reg_write(r,args[i] if i<len(args) else 0)
        uc.reg_write(a.UC_ARM_REG_SP,STACK)
        uc.reg_write(a.UC_ARM_REG_LR,RETURN)
        self.put(STACK-0x2000,bytes(0x2100))
        for i,v in enumerate(stack):
            self.put(STACK+i*4,u32(v))
        self.deadline = time.monotonic()+self.seconds
        try:
            uc.emu_start(entry,RETURN,count=self.budget)
        except self.lib.UcError as ex:
            raise ValueError(f"Call {name} stopped at 0x{uc.reg_read(a.UC_ARM_REG_PC):08X}") from ex
        require(self.halted is None and time.monotonic()<=self.deadline
                and uc.reg_read(a.UC_ARM_REG_PC)==RETURN and uc.reg_read(a.UC_ARM_REG_SP)==STACK
                and self.trace and self.trace[0]==entry and len(self.trace)<=self.budget,
                f"Call {name} did not return within bounds")
        self.summary[name] += 1
        return uc.reg_read(self.regs[0])
