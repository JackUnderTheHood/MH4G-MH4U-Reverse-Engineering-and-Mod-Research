# Replacing one entry in a layout

First identify the manager and read its active directory. `J12-19185` compares the first word in each occupied owner and returns a **position**, or all ones on a miss. The service wrapper can then use `J12-19188` to retrieve a pointer. The owner's open lifetime matters even if that address has not changed.

`J12-19179` has four inputs in R0 through R3. They are the manager, destination position, resource object and source group position. A null resource or an invalid destination preserves the old object. For an in-range destination and a non-null resource the order changes the result.

1. Walk the old links, detach the old owner and return its slot.
2. Resolve the source through `J12-24292` and the [relocated final directory](../hudpool/tree.md).
3. Expand the selected tag 2 group until another owner or the end marker.

In a one-group resource, requesting position one at step two leaves an empty destination. Validate the source *before* invoking replacement when preserving old content matters. The [probe](../../tools/panel_probes.py) also removes two owners, repeats removal on each empty position and replaces retained resources with identical, different and null pointers. No file or installed object is modified.
