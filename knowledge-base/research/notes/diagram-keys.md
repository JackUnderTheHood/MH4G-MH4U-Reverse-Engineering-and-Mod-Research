# Match a guide to a layout and a node

An archive path, a layout key, a diagram index and a message selector each identify a different thing. A good test should deliberately vary one while keeping the others fixed.

## Two useful controls

- The 15 selections request 15 distinct archives and use 14 layout keys. Selections 12 and 13, counting from zero, are the two bowgun guides. They share a group key. Both request three diagram nodes but expose only two selectable pages. Their first node is the same. They swap the next two, so their second page activates different diagrams.
- The message lookup also has 14 distinct selectors. Its repeated pair belongs to selections 10 and 11. They use different layout keys. Using that message selector as a layout ID gives the wrong grouping.

The [menu replay](reading.md) records 41 pages. Each region supplies the same sequence of keys and binding requests. The [file check](../../tools/layout_members.py) joins those requests to Japan's one directory and five language directories for each Western title. This gives 165 archives and 451 page instances. Each directory supplies 121 diagram requests of type 1 and 405 text requests of type 3. These are repeated lookups, including all candidate diagrams on each page. Matching a type here does not assign every node of that type in every menu the same purpose (HNTF023–024).

## Read a named node

Start at the little-endian offset at LYT +0x28 after checking the revision and member extent. Types 0 through 5 have observed strides of 108, 56, 40, 124, 48 and 136 bytes. Type 2 starts a group. Type 255 ends the list. For a nonzero name offset at record +0x0C, find the terminator within the same member. Check the word at +8 against the low 32 bits of the complement of the standard CRC-32 over the bytes preceding that terminator. Keep the group key and the node key together (HNTF026). See [the header study](../file-types/text.md) for the separate texture directory and count pitfalls.

## How much can be reused?

The [full count](../../formats/layout-members.json) covers 477 Japanese layouts and 2,268 layouts per Western title. The scan found no repeated named child keys in the same measured group. Of the Western entries, 2,240 share archive path and member label. The system keyboard places another 28 members in regional directories. After accounting for that directory, 2,267 members have matching group keys, ordered named child keys and node type counts. One dictionary-switching layout in the full keyboard archive accounts for the difference in type totals. The European version has eight more type 3 records, four more type 4 records and five more type 5 records (HNTF025).

The comparison leaves images, transformations, language content, glyph metrics and draw order untested. [Small synthetic tests](../../../tests/test_layout_members.py) reject damaged headers, bad keys, invalid names and truncated records without using game data.
