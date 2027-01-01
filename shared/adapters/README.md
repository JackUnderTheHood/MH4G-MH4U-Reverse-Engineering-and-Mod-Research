# Shared Adapter

A hook sends control from one game instruction to mod code. When several features need that instruction, the **Shared Adapter** installs one callback and calls those features in order. A feature that alone uses an instruction can handle its own hook.

Before enabling a hook, check the original instruction, the callback owner and the conditions for running it. If they disagree with the build, leave that hook disabled.

| Source | Responsibility |
| --- | --- |
| [main.cpp](src/main.cpp), [shared_adapter.hpp](src/shared_adapter.hpp) | Check the game, register features in order and route calls to the right title |
| [replay_frame.hpp](src/replay_frame.hpp), [hook_flags.S](src/hook_flags.S) | Preserved machine state and flags across native replay |
| [shared_action_setter.cpp](src/shared_action_setter.cpp) | Coordinate requests to change an action during combat or item use |
| [shared_gp_window.cpp](src/shared_gp_window.cpp) | Native guard-mask handoff for Charge Blade policies |
| [shared_player_clock.inc](src/shared_player_clock.inc) | Owner and timing observations shared by timing-sensitive features |
| [Variants](variants/) | Exact differences in older profiles and regional addresses |

Start with the [regional list](../regions/README.md) and the [final hook table](../../catalog/hooks.json). For the Japanese Feedback build, run this command from the repository root.

```sh
python -B tools/impact.py --hooks feedback7 --region jpn
```

The output identifies each callback, when it runs, the component responsible and the compiled object. An observer should run only at its assigned step. If you need an existing hook, register with its owner. After a change, verify the expected instruction and where execution returns to the game.

The native CRO R3/Q9 research uses a different adapter and storage model. The later R4 appearance trial covered 35 of 165 tracked sites in its RAM-only slice. The remaining 130 are outside that trial. Current releases retain their original integration. See [native CRO](../../combat/damage-display/native-cro/README.md) and [development history](../../docs/development-history.md).
