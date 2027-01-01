# Charge Blade research

Topic ID `kb.topic.charge-blade`. [Functions](../indexes/functions.tsv) · [Moves](../indexes/moves.tsv) · [Events](../indexes/events.tsv) · [Regional aliases](../indexes/regional.tsv)

## What happens during a Guard Point?

Three things can happen in sequence. The move opens a guard window, the shield blocks a hit, then a charged shield may produce a phial burst. Seeing the window open alone tells us nothing about the later steps.

- **A · Fast Morph GP v4.** One hook opens the window and a second handles successful contact. It retains neutral and directional branches and native follow-up behavior. A red shield enables the corresponding phial burst (`EV-CB-GP-003`, `EV-CB-GP-004`).
- **A · Charged Double Slash.** The patch opens a guard window while the hunter charges from a standstill. It handles recoil and the phial burst directly. The Combined v1 package includes Fast Morph GP v4. The patches overwrite some of the same bytes, so use the combined package alone (`EV-CB-GP-005`, `EV-SOL-P0-CAVE-001`).
- **A · Three kinds of phial events in JPN.** Active phials can hit immediately (type 1C). GP counters are defensive (type 3). SAED can trigger a delayed burst ([type 1C to type 3](../research/bursts/identity.md)). Life can heal on the active phial hits. The tested defensive counters do damage without healing (`EV-SOL-P1-PHIAL-001`, `EV-SOL-P1-GP-001`, `EV-SOL-P1-SAED-001`).
- **B · Which move caused a hit?** The observed hit counts suggest ED I, ED II and AED use the immediate phial events. They do not identify each native Action or motion. SAED has a separate delayed effect (`EV-SOL-P1-ACTION-001`).

Stable starting points include `mh4.fn.weapon.cb.fast_morph_gp_hook`, `mh4.fn.weapon.cb.double_charge_slash_gp_hook`, `mh4.fn.weapon.cb.shared_gp_cave`, `mh4.fn.weapon.cb.phial_submit`, `mh4.move.cb.fast_morph_gp`, `mh4.move.cb.double_charge_slash_gp`, and `mh4.de.cb.gp_counter_phial`.

## What remains open and what failed

- **U · Motion values.** A damage number, hit count, possible motion or dispatch case cannot establish a motion value on its own. We still need to identify which mode-0 calls belong to ED I and ED II and how long the SAED emission choices remain valid.
- **X · Earlier failure.** In the August 9 fast-entry experiment, v3 read a zero value where it needed the address of the saved state. The restore routine crashed. Experimental v4 corrected that one literal load. These numbers identify the early four-hook experiment. The public [Fast Morph v3 and v4 releases](../../weapons/charge-blade/research/history-and-failures.md) came later (`EV-CB-GP-006`).
- **Counterexamples.** Guard contact can occur without a burst when shield state gates it. A single move may produce physical damage and several separated phial contacts. A tested defensive counter can damage the target while the final Life classifier declines recovery.

## How to check a move

1. Choose the release and region. Look up the function IDs above and check the regional addresses.
2. Follow the opening of the window, contact, charge start and shared code cave separately. Check which instructions run afterward.
3. For one move, record the action, animation, creation of a damage event, moment of contact and resulting damage in order.
4. Compare a charged and uncharged shield, a hit and a miss, and holding versus releasing the input. Leave any unseen source at U.
5. To assign a motion value, find where the code writes it, where it reads it and how the calculation uses it.

See the independent repository components [Fast Morph GP](../../weapons/charge-blade/fast-morph-gp/README.md), [Charged Double Slash GP](../../weapons/charge-blade/charged-double-slash-gp/README.md) and [Valor Charge Blade](../../weapons/charge-blade/valor/README.md). The Valor implementation has its own timing and state evidence. The GP catalog provides research leads for it.

**Sources**

The older Charge Blade GP research, the Life v6 merged-release study, and the knowledge base's Phase 2 completion summary.
