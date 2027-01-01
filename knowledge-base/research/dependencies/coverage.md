# Counting effect resources across regions

The [full read results](../../formats/effect-lists.json) count every effective archive occurrence. The [population comparison](../../formats/effect-populations.json) groups by exact member name and the SHA-256 of the decompressed content. The update shadows an entire base archive of the same path.

| Measurement | JPN | USA | EUR |
| --- | ---: | ---: | ---: |
| EFL occurrences | 3,217 | 5,017 | 5,017 |
| Distinct names | 2,295 | 2,295 | 2,295 |
| Distinct contents | 2,167 | 2,167 | 2,167 |
| Redundant occurrences of a name and body | 922 | 2,722 | 2,722 |
| Source rows | 21,155 | 30,667 | 30,667 |
| Declared transforms | 16,189 | 22,941 | 22,941 |
| Lists sharing at least one transform across rows | 1,606 | 2,490 | 2,490 |
| Rows with an empty mask word | 11 | 19 | 19 |
| Requests with first-attempt service success | 35,740 | 52,252 | 52,252 |
| Requests when every lookup misses | 108,975 | 160,347 | 160,347 |

Every name has one body within a region. Each pairwise comparison shares all 2,295 name and body pairs. Repeated packing explains the occurrence difference. Entire ARC files and other resource classes need their own checks.

All source rows used one of ten observed generator kinds. Every declared transform was referenced at least once by the source directory in this census. Later filtering can reduce that number. Each successful service reference was released in the checked order. A missing reference does not require a release.

## Check the storage direction

The [directory join](../../tools/effect_population.py) checks the typed key, then compares its ordinal to the consumer's ordinal. If the key is in the same archive, an earlier copy exists for all observed requests. Some requests have a matching key only in another effective archive. This is a location result. It cannot establish availability when the EFL is read.

Run `python -B knowledge-base/tools/effect_population.py --titles TITLES` for the directory comparison. Run `python -B knowledge-base/tools/effect_lists.py --config LOCAL --titles TITLES` for the full CPU check, or add `--region jpn` for one region. The latter follows the resource reader and deletion slots with controlled resource lookups. It can take several minutes per title. Run `python -B -m unittest discover -s tests -p test_effect_lists.py` for the small examples.
