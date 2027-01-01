# Contributing

Read the [project license](LICENSE.txt) before submitting code, tools or research. Only contribute material you have permission to share. Identify third-party content and its terms in your pull request, preserve the original notices and flag any separate licensing requirements for review.

1. **Find the right source.** Look up the [component](catalog/modules.json) and the [version](catalog/releases.json) you want to change. Read the [update guide](docs/updates.md) before editing a file copied from an older project.
2. **Make the change in one place.** Edit the component that implements the feature. If a region or pack needs different behavior, keep just that difference in a separate file. Preserve existing controls, translations, saved settings and credits.
3. **Explain how to check it.** Give the game version, region, platform, language, build and exact steps. Describe what you expected and what happened. Distinguish code inspection, offline tests, user reports, emulator runs and console tests. Keep examples that show where an explanation fails.
4. **Use shareable test data.** Make a small example from scratch when possible. Keep original game files, raw captures, personal paths, SDKs, installers, caches and build outputs outside the repository. Follow the [distribution checklist](docs/clearance.md).
5. **Run the [checks](docs/rebuilding.md) on a clean copy.** Say which other builds use the changed code, which tests ran and how to restore the previous version. Keep private settings and logs out of the change.

Use English for new comments, technical reports, project documentation and verification records. Keep the standing instructions in `AGENTS.md` in Chinese. Keep in-game text and historical release material in their original languages. Refer to components and evidence by their stable IDs so readers can find them on any machine.
