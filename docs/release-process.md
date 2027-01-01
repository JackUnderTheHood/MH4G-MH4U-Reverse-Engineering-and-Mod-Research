# Release checklist

This version has been checked locally. The existing publications remain in place. The steps below describe a future release.

## Decisions for the maintainer

- [x] Publish the source repository at [JackUnderTheHood/MH4G-MH4U-Reverse-Engineering-and-Mod-Research](https://github.com/JackUnderTheHood/MH4G-MH4U-Reverse-Engineering-and-Mod-Research).
- [x] Adopt the [MH4G / MH4U Mod Research License 1.0](../LICENSE.txt) for covered original code, tools and research. Keep third-party terms separate.
- [ ] Decide what to publish. A source release can leave local inputs and built packages private. Review binaries and assets separately before including them.

Keep the earlier releases available. Redirecting, archiving or changing an existing release needs a separate decision.

## Check the files locally

- [ ] Read [what we recovered](migration-status.md), [what each component includes](clearance.md) and the [credits](../CREDITS.md). List the game, region, update shown to players, languages, platform and format.
- [ ] Compare the original projects with this tree using the private source map. Record both sides of each conflict. Keep the chosen source hashes, dependency versions and build selections.
- [ ] Check [which builds a change affects](updates.md). Look for duplicate hooks, changes to the instructions they replace, conflicting IPS or 3GX files, menu changes and settings that need conversion.
- [ ] Inspect the proposed files and Git history for private paths, generated data, translations, scripts and patch contents. Use [the export command](rebuilding.md) to make a clean copy in a new folder outside the repository.
- [ ] Run the public checks from that copy. Then run the relevant private builds with the required local files. Record separate hashes for programs, ZIP contents and archives. List skipped tests.
- [ ] Keep original releases, rejected builds, accepted fixes and experiments separate. For each playtest, record the title, build hash if known, platform and what the tester actually checked. Track online play, visuals and performance separately.
- [ ] For each distribution of covered material, include the [license](../LICENSE.txt), copyright and attribution notices, author credits, repository link and a description of changes. Check that access is free, including early releases, updates and bundled features. For binaries, use an accompanying file or credits screen.
- [ ] Before sharing an installable package, review [linked libraries and assets](../THIRD_PARTY_NOTICES.md). Restore the notices that apply. If you change a historical layout, give the new archive its own version and checksum.
- [ ] Write the changelog. Name any conflicting files, explain how to restore the previous version and say whether existing settings and appearances carry over. Include checksums.

## Version names

Possible future tags include `component/qol/v1.2.0`, `component/terrain-editor/v0.12.5` and `bundle/valor-flattened-terrain/v1.2.8`. Record the exact component revisions in each bundle. Give feedback builds their own full prerelease names. Keep `v3.0.0` and `v4.0.0` in the original repository.

Confirm the destination, licenses, contents and specific remote action with the maintainer before publishing.
