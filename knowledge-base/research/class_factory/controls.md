# What the allocation controls prove

The [replay](../../tools/class_runtime.py) reconstructs the descriptor links before testing factories. Each of 64 heap indices gets a distinct synthetic handle. A small service table exposes the expected allocation slot. An unexpected method, request size, heap, alignment or applicable type key fails the test.

## Refuse first

Return zero without allocating. Require a zero return from the factory and no write in the grant range. This run must return normally with its stack restored. A two-instruction null method must behave the same with either service setting.

## Grant a synthetic address

Return the start of an isolated guest buffer and intercept the first attempted write to it. Record the instruction, byte offset and access width. Require the same allocation call site as the refusal run. The attempted range must fit inside the requested size. An offset greater than zero is valid. The first access can address a member before the object header is set.

Across all three programs the survey observed 2,792 grant paths with a write. Of these, 2,403 first touched four bytes and 389 first touched one byte. The remaining 145 method rows took the direct null path. Counts refer to regional registrations. These are controlled tests, not independent gameplay samples.

An intercepted write does not establish a completed store, initialized object, final virtual table, safe lifetime or matching loader. A separate [resource experiment](../file-types/dispatch.md) follows selected constructors to return and checks class and suffix methods. Use those stronger findings where they exist.
