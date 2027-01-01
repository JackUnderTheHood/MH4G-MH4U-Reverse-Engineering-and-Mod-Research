# Follow a guide from the menu to the selected page

The list cursor and the paper on screen have separate identities. A fixed list of layouts was enough to find the paper in the original Japanese investigation. It missed a guide registered later. The [earlier study](../display/menus.md) records how this affected wide display. The new three-region test follows the same path to the dynamic requests.

## Make one change at a time

1. Watch the menu row at +0x18 and tab at +0x1F6. Row changes wrap within eight entries on the first tab and seven entries on the other. Switching from the last row of the longer tab clamps the row to six. Only the low four bits at +0x56C join the direct command at +0x558. The shared stepping helper checks backward first if both masks match (HNTF001–004, HNTF008–011).
2. Follow the separate guide state. Opening a different selection writes its index at +0x5C and zeroes page +0x2C. The request handle goes at +0x60. While +0x58 is one, input alone does not complete the request. Handle +0x50 equal to 2 stays in that stage. A value of 3 allows binding. The next stage is two, followed by zero when the page is refreshed (HNTF012–017).
3. Move the focus after the page appears. A shoulder command still changes the old guide until a new request succeeds. Reopening the loaded entry returns to its first page. The separate cursor receives a row displacement of −18 times the row. The tested return path clears the active byte and skips that update (HNTF018).
4. Follow the marker and diagram requests. Only one resolved diagram gets the selected bit. Labels take a separate route and set bit 28 on the resolved node. In the test a missing node consumes no descriptor. A resolved one with a nonempty return pool uses a count at manager +0x21C in Japan and +0x218 in either Western program. Its array follows one word later (HNTF019–022).

## Check the regional branches

| Operation | Japan | USA | Europe |
| --- | --- | --- | --- |
| Menu handler | 0x005FA840 | 0x00611688 | 0x006116B0 |
| Page producer | 0x006025F8 | 0x006193B4 | 0x006193DC |
| Diagram and label activation | 0x00608F04 | 0x0061FA48 | 0x0061FA70 |

The Japanese request passes the archive name directly. The two other programs first call a language helper. With a synthetic result they pass its string at +8, and without one they pass the fallback literal. The trailing cursor updates also differ. Japan requests two motion updates and the others request one. Each receives the [current main step](../timing/frame-step.md) in S0 (HNTF027).

[The controlled test](../../tools/notes_probes.py) runs 732 outer calls per program, including separate binder, selector, menu, producer and activation checks. It uses actual dispatch and page copying. The test supplies name lookup, resource handles, localized strings, node objects and time. It intercepts services such as text binding, sounds and motion. Invalid identities can touch the common header before they return. A later diagram check does not validate every earlier page lookup. Check the selectable count first (HNTF005–007).

See [the directory comparison](diagram-keys.md) to validate the requests against the actual resources.
