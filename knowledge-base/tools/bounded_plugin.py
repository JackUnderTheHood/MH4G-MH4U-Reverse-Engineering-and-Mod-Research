"""Bounded execution for short 1.2.8 policies that never call host services."""
from __future__ import annotations

from linked_model import Guest
from native_index import require
from replay_native import STACK, RETURN, u32


class Leaf(Guest):
    """Keep the instruction cap and avoid allocating a watchdog per small table row."""

    def run(self,entry,*args,stack=(),limit=2048):
        require(self.text[0]<=entry<self.text[1] and len(args)<=4 and len(stack)<=16
                and not self.stubs and 0<limit<=20000,"Bad leaf call")
        a,c = self.a,self.cpu
        self.events.clear()
        self.put(STACK-0x1000,bytes(0x1100))
        c.reg_write(a.UC_ARM_REG_CPSR,0x13)
        for i,reg in enumerate(self.regs):
            c.reg_write(reg,args[i] if i<len(args) else 0)
        c.reg_write(a.UC_ARM_REG_SP,STACK)
        c.reg_write(a.UC_ARM_REG_LR,RETURN)
        for k,v in enumerate(stack):
            self.put(STACK+4*k,u32(v))
        c.emu_start(entry,RETURN,count=limit)
        require(c.reg_read(a.UC_ARM_REG_PC)==RETURN and c.reg_read(a.UC_ARM_REG_SP)==STACK,
                "Unfinished linked leaf")
        self.calls += 1
        return c.reg_read(self.regs[0])
