# What explains the earlier GP color measurements

The [earlier observation](../ring/materials.md) saved a live five-row chain, including the base and two endpoint words per particle. Its digest-pinned 13,760-byte list differs from the 13,840-byte list in [v1.2.8](release.md). The earlier one requests five models and no extra fourth-row animation. Both use the same transform sequence, with a repeated transform for rows two and five.

The earlier test keeps the measured active chain and uses successful typed model stand-ins. It does not substitute a different chain merely because a stricter historical decoder rejected the original. The [replay](../../tools/gp_envelope.py) checks the request names and types against the allowed preceding entries, initial member sizes, the full store order, selected banks, return of all members and release of all references.

| Earlier row | Authored | First stored base and first bank | Second bank after one update |
| ---: | --- | --- | --- |
| 1 | `80FFFFFF` | `80FDFDFD` | `80FDFDFD` |
| 2 | `80E5E5E5` | `80E4E4E4` | `67E4E4E4` |
| 3 | `80FFFFFF` | `80FDFDFD` | `73FDFDFD` |
| 4 | `80FFFFFF` | `80FDFDFD` | `5EFDFDFD` |
| 5 | `80FFFFFF` | `80FDFDFD` | `80FDFDFD` |

**All 18 tested lighting choices** reproduce all 15 earlier output words on the first update. Each uses a different strength and integer addition from zero through 17. Disabling the environment leaves channels at 255 and 229. A neighboring amount of 2/250 with zero additions gives 252 and 227. This confirms a concrete path for the two changes. A universal 255/256 multiplier still fails the pair.

On the current third row the source is 188. The same 18 choices split into outputs 187, 188, 189, 190 and 191, with frequencies 4, 5, 4, 4 and 1. This independently checks the [ambiguity calculation](../lighting/ambiguity.md). The values do not recover the actual earlier owner environment. The two lists also differ beyond their colors.

To decide the historical cause, a matching observation would need the owner multiplier at `+0x23C`, additive bytes at `+0x260`, the selected generator source and the first base store from the same birth. A late sample cannot identify those inputs. Material, texture, blend, ordering and final brightness still require separate evidence.

## Local reproduction

Use private stock images and the dependencies in [the development environment](../../../docs/development-environment.md). Supply the six individual archives by path, in any order. The optional earlier input must match the pinned digest. Without it, only the six current profiles run.

```text
python -B knowledge-base/tools/gp_envelope.py --config PRIVATE_CONFIG --packages JP_A US_A EU_A JP_L US_L EU_L
python -B knowledge-base/tools/gp_envelope.py --config PRIVATE_CONFIG --history EARLIER_EFL --packages JP_A US_A EU_A JP_L US_L EU_L
python -B -m unittest discover -s tests -p test_gp_envelope.py
```

The standalone tests require no image. They check the gain sequence, neighboring and matching inputs, aggregate totals and rejections of bad identities. They cannot substitute for the private CPU replay.
