# Shared Adapter, hook ownership and ARM replay

## Why ownership matters

A hook replaces a specific original game instruction with a transfer to mod code. Its contract identifies that instruction, the feature or adapter that owns the transfer, any expected state and the eventual native continuation. Two patches writing different branches to the same address cannot independently own that instruction. Two users of the same code cave can conflict even when they use separate game hook sites.

The framework's August 2026 manifest validation found four deliberately exposed ownership conflicts. Three involved the shared executable cave used by AED recovery, Life/GP or large-monster AI. The fourth involved the AED and Life contact hook at JPN `0x00B05538`. The IPS merger accepted a duplicate identical Life v6 patch, producing the same 896 patched bytes and original output hash. Combining that patch with standalone Double Charge Slash GP was refused over 309 differing overlapping bytes, with no merged output. This established byte-level conflict detection. Exclusive address claims, state ownership and ABI conflicts need their own checks. ([SS011], [SS012])

## Shared native instruction, ordered policies

The CTRPF implementation checks the original word through a process read before attaching a new replay or subroutine hook. Resident preimages can be checked together. An exclusive feature can install its own guarded hook through the common helpers. When multiple features need one instruction, the adapter installs the callback and decides order and native replay once. ([SS006])

The JPN action setter at `0x00B05488` illustrates the ordering. It chooses the native prologue replay and continuation by default, then invokes the gathering observer and the item action observer, followed by Valor replacement and Charge Blade GP. A successful Valor replacement terminates the remaining policy chain. The gathering predecessor can invalidate a previous action grant before any replacement. Observer function pointers use atomic publication and acquire reads; this does not establish general game-object thread safety. ([SS008])

The JPN guard-window path at `0x00B56160` passes the native request to GP policy, observes a qualifying opening and produces the displaced native address calculation before continuing at `0x00B56164`. One context determines both policy admission and the native result. ([SS009])

The shared player clock at `0x00B01330` replays the original player-related read once, before either Q15's timer work or Valor's player update can change effect state. It then dispatches the two consumers in that order. This specifically resolves an overlapping instruction claim. The related effect-path owner uses the same owned-hook check. When an owner is already installed, it accepts only its recorded branch readback, rather than indiscriminately accepting a branch at the site. Installation validates the readback against the pinned CTRPF wrapper allocation shape and disables the hook on a readback failure. ([SS010])

## ARM agreement and preservation

Native game code is not necessarily at a C function boundary. A replay must account for condition flags, the condition under which the displaced operation would have executed, input and output registers, applicable VFP state, LR, stack alignment and both taken and fallthrough continuations. Ordinary AAPCS caller-save permissions apply to the policy call; the adapter still needs to restore live game registers expected by the interrupted instruction.

The current shared replay frame stores CPSR, FPSCR, r0–r12, LR and the chosen next address. The saved continuation lies 64 bytes into the frame. The stub additionally preserves d0–d15, aligns the policy-call stack to eight bytes, restores the saved floating-point and condition state, then restores the general registers and enters the selected continuation. Policies can intentionally alter an output field in the saved frame. Frame ordering and the continuation offset are coupled to the assembly layout. ([SS007])

The historic CRO adapter used a different ABI. Its proposed A32 module call has context, event ID, module-owned mutable state and read-only API table as the first four arguments. It returns action flags. Module callbacks preserve the callee-saved register set, SP and the return contract. VFP modification requires an explicit opt-in and adapter preservation. Module-facing descriptors carry offsets and sizes, leaving game addresses in target adapters. ([SS014])

## Executed counterexamples

The R2 CRO relocation test executed 1,248 pairs of original versus relocated veneers (2,496 ARM executions), across 13 routes, 16 condition-flag combinations and six readiness states. The cases compared registers, CPSR, live stack and exit PC, allowing only the intended relocation of a climate routing token. This covered the gate boundaries. Full policies, cache coherence and actual allocation were outside that test. A separate Q4 cold static-gate test used 96 combinations of flags and readiness and checked GPR, stack, LR and APSR preservation at the selected exit. Its dispatcher was still a proposal. ([SS019], [SS036])

The regional 3GX hook-manager replay installed 222 callbacks on each game's stock image using the actual linked hook-manager code. It exercised suspend and resume, released and reused a slot, then restored all original code in the modeled system. The pinned hook-page capacity was 341 entries. Allocation, mutexes, cache and address-query services were modeled. ([SS003])

Fault isolation is tested at more than one layer. The regional R2 western fixture had 234 fault cases per region, including 45 Q9 original-word failures, 41 Q9 admission refusals and 116 Valor mismatch or refusal cases. Feature-specific failures and shared dependencies were handled through explicit owner checks. Unmodeled concurrent hook installation and arbitrary third-party executable writes remain outside this evidence.
