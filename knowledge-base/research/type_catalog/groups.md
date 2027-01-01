# What a registration entry tells you

The [directory](../../objects/type-descriptors.tsv) is sorted by program, zero-based startup slot and zero-based position within the slot. The same initializer can register several types. The largest group registered 15. Its function name describes this part of its work. A label is a native type identifier, never a recovered C++ function name.

1. Choose the exact class name including its namespace. Keep the type key alongside it.
2. Locate its slot and compare the complete ordered group in each build. Check the parent relationship, packed flags and method route independently.
3. Inspect the [startup targets](../../objects/startup-slots.tsv) for the actual entry and mode. Locate the recorded call within the initializer. Keep the registration call separate from the start.
4. Use the [factory entry](../class_factory/methods.md) to check allocation. To identify a consumer, follow the returned instance separately.

The joined list contains 675 matching initializer groups and one Japanese-only group. Some executed starts have no exact Japanese index row. The type directory keeps them at their own addresses. It does not assign the enclosing listing a name. The [function cross-reference](../../regional/cross-reference/README.md) applies its own reference checks to the exact indexed starts.

The [bindings](findings.tsv) record newly established roles. Where a resource-specific study already named an initializer, retain that evidence and use the type directory for the other members of its group. The registration walk cannot prove that any specific quest loads that class or uses all its methods.
