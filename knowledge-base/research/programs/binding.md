# From a monster key to a command cursor

Follow the resource that reaches the actor. Three numbers can differ even when the actor renders correctly. The [lookup table](../../formats/enemy-keys.tsv) records the archive number, parameter key and command key in decimal. In these programs, keys 40, 41 and 115 select three different parameter names but the same command content. A selector with no name remains usable as a numeric key.

## Determine which resource won

| Step | Native entry | Inputs, result and guard |
| --- | --- | --- |
| Retain parameters | J12-13497 | R0 manager, R1 species, R2 cell member. The lookup requests rEnemyData through the resource service at virtual +0x38. A missing handle returns zero. A handle with an empty payload can publish null and return one. |
| Read a default | J12-13480 | R1 indexes the global table. Member zero points eight bytes into a loaded parameter file. In the 110 measured EMD members the word at file +0x18 starts at zero. The corresponding live record +0x10 must be checked again. |
| Look for a slot | J12-13428 | Start at manager +0x9C. Inspect six rows with stride 0x68. Check a nonzero byte at row +1 and a signed halfword at +2. The first match returns its address. |
| Reserve a slot | J12-13583 | An existing key returns one without another request. A miss takes the first available slot, calls the requester and issues a separate notification. A full table can still serve a hit. |
| Request commands | J12-13398 | Follow the bundle at the selected index, then the pointer at +0x20 and its +0x0C key. The rEnemyCmd lookup result goes to slot +0x5C. A zero bundle or destination fails. |
| Publish an override | J12-16112 | The species byte is state +0x1C0. A nonzero handle in the matched slot goes to state +0x584. With a null source, an old override survived the isolated copy. Verify initialization separately. |
| Resolve a root | J12-15847 | A present override takes priority. The 23 group slots start at handle +0x68. With no override the tested path reads record +0x10 from the parameter path. |
| Initialize | J12-16182 | The preparation entry falls through to the initializer at +0x70. State +0xB04 receives the resolved root. Program 0 entry 0 starts the main cursor when available. The optional path uses program 15 entry 0. |
| Change cursor | J12-16292 | R0 actor, R1 program, R2 entry and R3 alternate flag. An absent root or group returns zero. A present group causes the store. The directory sentinel can therefore yield a successful return with a null cursor. |

Read state through actor +0xE28. Reacquire all pointers when the owning actor, override, quest or resource changes. The retained parameter handles at manager +0x13B4 and the six published slots have separate lifetimes. A retained handle does not show which cursor the interpreter currently uses.

## Check the two cursor paths

| Path | Pointer | Program / entry | Byte cleared on commit |
| --- | --- | --- | --- |
| Normal | +0xB08 | +0xB0C / +0xB0D | +0xB14 |
| Alternate | +0xBC0 | +0xBC4 / +0xBC5 | +0xBC7 |

The [command directory](commands.md) supplies the count. Verify both indices before the call and the resulting pointer after it. Treat pointers to a terminated entry differently from a null directory sentinel. The former names a one-byte entry. The latter supplies no command bytes.

## Check action admission separately

J12-16515 takes the owner, requested group and requested ID. If the current group at +0x1CA is 11, the tested path exits without forwarding either request. Otherwise mode +0x1D9 equal to one invokes the acceptance routine J12-15799 with reason five and a signed fifth argument from the session. After the call it sets +0x1D8. Other tested modes write a one at +0x1CF and record the requested pair at +0x1D0 and +0x1D1. These bytes are distinct from the accepted group and ID at +0x1CA and +0x1CB. Continue with [action admission and notification](../monsters/scripts-actions.md) and [attack and reaction evidence](../monsters/combat-hp.md).

## Repeat the CPU cases

```text
python -B knowledge-base/tools/entry_checks.py --config PRIVATE_CONFIG.json
```

The [monster suite](../../tools/monster_probes.py) finds independent control-flow stretches and checks the helper calls before execution. The [experiment ledger](../../regional/experiments.tsv) records 1,989 invocations per region. These cover all nonzero resource selectors, occupied and missing slots, the signed comparison, empty handles, a stale override, all 23 group indices, each cursor, request guards and the length decoder. Asset fetches, notifications, other setup services and final action acceptance are replaced with test functions. No actor enters a real quest. The [field comparisons](../../fields/views.tsv) connect the earlier Japanese records to these cases.

[File checks](commands.md) · [Capture comparison](capture.md) · [Findings](findings.tsv) · [Inputs](sources.tsv)

The [motion effect binding](../effects/binding.md) uses two other handles in the same slot. The three names can differ.
