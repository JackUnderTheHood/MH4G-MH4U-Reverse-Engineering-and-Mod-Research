# Run the START callback while the model is in the menu

[The launch model](admission.md) records state at entry to the menu loop. The matrix also queries published switch and style state after the modeled main returns. To check interactive requests before shutdown, [the session harness](../../tools/session_policy.py) saves the CPU state at the menu call, runs the actual callback on another guest stack, then restores the first stack and checks its exit. This is deterministic and serial. It does not simulate thread races.

## Switches and styles

- Per profile, 23 persistent switches turn off and on one at a time. Retired bits 7 and 13 and the fixed appearance row at bit 21 ignore requests. Bit 4 retains the whetstone alias and bit 6 the tracking alias. This checks the shared journal across components. The 23 are not all QoL entries.
- Six exclusive changes between Valor, Hybrid and ordinary play bring the total to 52 successful writes. Eight additional changes of session options leave both journal contents and the number of hook requests unchanged.
- The test checks both 20-byte records, the revision, known and enabled masks and the checksum. Nineteen load cases include a short second record, a bad checksum, equal revisions, wraparound, half-range ambiguity, unknown bits, both earlier damage settings, old combined switches and invalid style pairs. A twentieth case checks write failure. The in-memory choice can change while the unsaved marker remains set.
- Across four values of the two high layout bits and all 256 slot patterns, 141 are accepted and 883 rejected per profile. A nonzero art cannot appear twice. The fourth slot must be empty in layouts one and two. Layout three fails. Cycling the supported layouts restores each session selection. The invalid slot control returns the all-ones value.

Seven cold refusals were also followed into a suspended menu. Failing the clock, pad or touch path prevents the Valor options from writing the journal. The separate GP window, Guild Quest validation, edit poll and keyboard controller cases retain the tested default style. Look up [the exact missing sets](isolation.md) before inferring which other actions still work.

## Japanese spelling

The Japanese plugin tests check 1,015 armor and 2,783 weapon records against the pinned catalog. Each platform runs 15,190 individual searches and 130 ordered-range checks. It also tests 402 syllables and 6,816 candidate entries, eight accepted phrases, eight rejected edits, three rejected searches and five damaged-index cases. The same character may occur under more than one spelling. For the three-region native path see [keyboard results](../keyboard/results.md) and [the candidate panel](../keyboard/candidates.md).

~~~powershell
& $Python312 -B knowledge-base/tools/session_policy.py --config $cfg --linked $Links
& $Python312 -B knowledge-base/tools/phonetic_policy.py --linked $Links --catalog $Catalog
~~~

Use the generated local input whose SHA-256 is the `catalog` entry in [the spelling rules](../../../equipment/layered-equipment/tools/pinyin-rules.json). Do not substitute the spelling table itself. [The build guide](../../../docs/reproduce-128.md) describes both inputs. These tests stop at state, file operations in memory and requested edits. Device buttons, touch targeting, gameplay timing, the applet and final display remain separate questions.
