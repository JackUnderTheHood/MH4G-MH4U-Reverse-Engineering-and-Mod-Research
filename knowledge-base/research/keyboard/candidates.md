# Native candidate controls and the JPN extension

All three programs contain KIF010. Only the Japanese release installs the extra candidate-strip hook in this method, at `+0xD4`. The controller detour and poll are separate. See [the result path](results.md) and [the extension study](../appearance/text.md). A common native method does not establish a shared dictionary.

Follow the current keyboard to its editor at `+0x518` and its model at `+0x51C`. KIF011 requires the editor byte at `+0x2C` and model byte at `+0x69BCA`. KIF012 rejects negative indices and indices at or above the count. Row zero starts at model offset `+0x69674` and successive addresses differ by 112 bytes. Check the count before interpreting a row. This says nothing about the total model allocation.

The editor tracks a caret, a suffix length and a replacement length. Subtract both lengths from the caret to locate the start of the span. Identical contents need no change. For a different row the test intercepts the individual delete and insert operations, updates the synthetic length and caret during removal and checks the requested units. No real keyboard or operating-system applet participates.

KIF010 compares the current and saved model change values. With both the active conversion byte and the previously cached value clear, a change seeds the timer from the model. Otherwise it seeds ten. A negative count waits. At ten or above the panel requests a refresh, stores minus one and copies the new value. The loop covers twelve cells. The checked empty cell keeps its old state. The selected populated cell takes the second style. A visibility change updates a separate control group.

[The native replay](../../tools/keyboard_probes.py) exercises 200 combinations per image for the panel, 64 for replacement and 28 for row lookup. It measures control writes and intercepted calls. It cannot establish legibility, focus on a device or visible placement. [The linked spelling checks](../../tools/phonetic_policy.py) cover the independent JPN data and plugin logic.
