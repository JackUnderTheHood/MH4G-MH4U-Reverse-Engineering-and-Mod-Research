# Hunter storage and linked appearances

These v1.3.0 component sources extend the hunter's boxes and equipment sets. They belong to the Valor and Flattened Terrain integration. The older Modernized 1.3 package has its own history. The last complete package reconstruction here remains [v1.2.8](../../docs/reproduce-128.md).

| Page 3 row | Display ID | What changes | Code and evidence |
| --- | ---: | --- | --- |
| Q23 | 57 | 30 item pages, 3,000 stacks | [Storage](items/storage.template.inc) · [Merchant and rewards](../../knowledge-base/research/qol/08-item-storage.md) |
| Q24 | 58 | 30 hunter equipment pages, 3,000 pieces | [Bank](gear/gear.inc) · [Workshop](gear/smith.inc) · [Talismans](gear/talisman.inc) · [Selection rules](../../knowledge-base/research/qol/09-gear-storage.md) |
| Q25 | 59 | 120 hunter equipment sets, 15 pages of eight | [Routes](sets/set_routes.inc) · [Row selectors](sets/slot_access.inc) · [Set boundaries](../../knowledge-base/research/qol/10-equipment-sets.md) |

These rows always show ON. The existing fixed Q22 entry remains at ID 56. None of the four consumes a toggle bit. See [the first two additions](items/menu7.py), [the third](sets/menu25.py) and [the feature register](features.json). The Palico box retains its native capacity.

[Layered Equipment](../../equipment/layered-equipment/linked-sets/README.md) owns the appearance selector, dye binding and relic material decisions. The 40 layered outfits have their own numbering. Q25 owns the 120 hunter equipment records and their validation.

## Save compatibility

Preserve the character save, extra data and the entire matching plugin folder together. Keep both **box120-N.bin** and **gear30-N.bin** with the same character slot N and title prefix, MH4G in Japan or MH4U in the West. The original 40 sets stay in the native save. A game save by itself cannot recover the reserve. Stop without saving if the pages or sets disappear. Restore a matched backup.

| Page | Tag | Bytes per copy | Contents and checks |
| --- | --- | ---: | --- |
| box120 | VBX2 | 18,216 | 40-byte header, four words, 80 rows of 86 bytes, 120 looks of 14 bytes, five 32-bit dyes per look and 1,800 four-byte item stacks |
| gear30 | VEQ1 | 59,248 | 40-byte header, two words, 3,000 16-bit physical indices and 1,900 reserve pieces of 28 bytes |

These sizes describe individual pages. Both formats can use alternate copies. Confirm the slot, name, integrity, revision and matching state before joining them. The legacy VBX1 match has separate controls in the shared template. Never repair a mismatch by renumbering the files.

## Reproduce the component comparison

From the repository root, use CPython 3.12 with assertions enabled. The first commands use only text from this checkout.

```powershell
python -B tests/test_storage_update.py
python -B qol/storage/prepare.py --region jpn
python -B knowledge-base/query.py --trace --stage Q24 --links none
python -B knowledge-base/query.py --stage Q25 --type hook --limit 5
python -B knowledge-base/query.py --id AF317 --details
```

For a source comparison, prepare the [private build configuration](../../docs/reproduce-128.md) and the original regional images. Choose a new external folder under an existing private directory on D for each region. The Japanese source also requires the matching Pinyin generation inputs. Use jpn, usa or eur.

```powershell
python -B qol/storage/prepare.py --region jpn --config $cfg --out $freshDirectory
```

The [preparation script](prepare.py) resolves the earlier sources in memory. It composes the [owner fragments](sets/assemble.py), checks the common digest, joins the 111 storage and four material hooks, and checks for collisions with the historical hooks. The [call-site table](calls.tsv) supplies internal calls and return sites. These are distinct from the hook positions in the research register. Numeric switch labels are Japanese dispatcher keys even in Western source.

The result contains changed comparison units only. It omits a complete loader, SDK changes, hook capacity changes and package assembly. **Do not install or link these files as a replacement for any release.** With 115 additional sites the original hook capacity cannot serve as proof of compatibility. A full build needs its own hook storage, startup, memory budget, replay and archive checks. The earlier package hashes certify their own revision only.

See [the ARM fixture and compilation procedure](../../docs/storage-update.md#reproduce) for the additional checks.
