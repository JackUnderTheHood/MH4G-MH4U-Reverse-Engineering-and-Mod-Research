# Weapon Honing: Life

With **Life** on your weapon, an eligible hit heals you for **7.5% of its damage**, rounded down, with a minimum of 1 HP. For example, a 33-damage hit heals 2 HP. The next heal can occur about 0.2 seconds later. The green glow lasts about two seconds, so you can heal again while it is still visible.

The game checks each hit separately. Several hits inside one cooldown can give you just one heal. Active Charge Blade phial attacks can heal you. A burst from blocking with a Guard Point (GP) does not. See the [tested attacks and sample results](research/validation.md).

## Choose one version

| Version | What to use |
| --- | --- |
| [Stand-alone v6](standalone/README.md) | Use the [corrected patch for your game](research/validation.md). It includes both [Charge Blade GPs](../../weapons/charge-blade/README.md). An earlier build could crash on a 3DS. |
| Integrated 3GX | Use **Weapon Honing: Life** (`極限強化・生命` / `极限强化生命`) in your pack's menu. The [settings file](../../qol/settings/README.md) stores this choice in bit 3. |
| Japanese v6.1 experiment | A change to the way the game recognizes Life on a weapon. Checked offline only. |

Do not use the v6 patch and a 3GX pack together. Both change the same parts of the game's Life and GP code. The hardware reports for corrected v6 cover that patch alone.

[Integrated source](src/) · [Regional changes](variants/) · [Research notes](../../knowledge-base/topics/honing-life.md) · [Build guide](../../docs/rebuilding.md) · [Test results](../../docs/migration-status.md)
