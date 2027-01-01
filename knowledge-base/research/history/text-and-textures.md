# Default textures and native text paths

The older damage display studies explored both game UI and plugin drawing. The functions below are in the game program. A project label identifies the research source. It does not imply that a shipping mod invokes every routine on this page.

A request to the system texture manager, a text formatter call, glyph traversal and replay-list compaction answer four different questions. Start with the symptom. Missing glyphs call for checking the owner and selected font. Wrong digits call for checking the numeric buffer and presentation. An absent display after submission needs queue, lifetime and image evidence. A successful formatter call proves none of the later stages.

The default management pointers 0x01037C58 and 0x01037C5C are adjacent but hold different objects. Swapping them changes which virtual table is used.

## HRF001 · Construct and publish the default graphics resource owner

J12-14092 at 0x006AA704. After the initial helper, save the object in r4. Publish it via 0x01037C5C, store a setup result at +0x380 and pass the object to 0x006A9654. The path clears four words starting at +0x370 before further setup.

Publication precedes completion of initialization. A non-null global does not prove resource readiness or a safe call from plugin code.

## HRF002 · Initialize system textures and related fallback resources

J12-14080 at 0x006A9654. Clear the word range +0x338 through +0x360. The manager behind 0x01037C58 supplies slot +0x38. Three calls request the system font, default cube and icon textures. Store their results at +0x364, +0x368 and +0x36C. Read +0xD0 of the first result when present and update +0x344.

The stock loader route provides neither a new resource lifetime guarantee nor a successful render.

## HRF003 · Walk paired HUD glyph records and call the per-glyph consumer

J12-18933 at 0x00ACEDE4. The caller retains the descriptor and state separately. A gate through descriptor +0x14 then +0x20 can exit. The active path reaches 0x00ACFEF8 with descriptor +0x10 and the work record. It increments a word at work +0x20 and a halfword at controller +0x40 before following child +0x14.

Child traversal and the consumer call are CPU evidence. The consumer output, GPU ownership and final pixels remain separate.

## HRF004 · Three numeric formatting sites in a shared UI path

Inside J12-13793 at 0x00688EB8. Three calls target the formatter at 0x00100054. A conditional route also reaches the pool append at 0x00ACFA2C. The historical one-digit and two-digit cases motivate testing both widths.

The enclosing range contains other UI operations. The formatting calls do not make it a safe global draw hook.

## HRF005 · Keep the second numeric text path separate

Inside J12-20177 at 0x00B79A04. Calls at 0x00B79A04 and 0x00B79AC8 also reach 0x00100054. The conditional append at 0x00B79BA8 and subsequent updates belong to a different controller from HRF004.

Shared helpers do not imply shared update cadence, independent capacity or identical pane ownership.

## HRF006 · Dirty replay selection copies entries in index order

Inside J12-12294 at 0x00616180. The dirty-bit path clears the upper count field at +0x1A4. For base index i, it reads one selector word at +0x1A8 through a pointer and tests bit i modulo 32. A selected pair of words is copied from the base array at +0x1C into the replay array at +0x20. The destination index advances only on selection.

A replay record is not a displayed number. This operation is in the game program even though the research came through the 3GX project.
