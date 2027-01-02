# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Enhancements

- Add `testwash` (experimental) to the `git` preset, by @Echolonius.
- Add `sarj-standards` (experimental, `manual` stage) to the `common` preset, by @sarj-ai.
- Add `zorilla` (experimental) to the `py` preset, by @mojzis.

### Fixes

- The `mutmut-kill-survivors` workflow no longer writes tests into files which pytest is told to ignore with `--ignore` or `--ignore-glob`; it reports them as configuration problems.
- The `mutmut-kill-survivors` workflow works on projects with thousands of mutants: it no longer asks agents to copy every mutant name, which stopped the run in Discover.
  `scripts/mutmut_state.py` reads `mutmut results` itself, keeps the full lists in `.mutmut-run/` and answers with counts and the names of the current batch.
  A later pass takes the mutants that had no turn yet, so it gets past those whose result is not stored, and a miscopied snapshot request or reply is asked for again without re-running mutmut.
- `mutmut-kill-survivors` saves a pass whose new tests expired an earlier verdict, counts no attempt when Verify fails, and quotes paths which hold spaces.
- `scripts/mutmut_state.py` runs on Python 3.11, keeps verdicts when the Python version changes and stores no home directory name.
  Verdicts stored before this change are analysed once more.
- `max_mutants_per_pass` now defaults to 50 instead of no limit.
- `mutmut-kill-survivors` Preflight runs the tests in a copy of what mutmut puts into `mutants/`, so a test which reads a file missing from `also_copy` fails before mutmut runs (#90).

## [0.9.2]

### Enhancements

- Add `csv-table-structure` (experimental) to the `csv` preset, by @roli-lpci.
  It checks header names and record widths without requiring a company column.
  Keep the explicit `csv-quality-gate` hook for company data.
- Add `packready-offline` (experimental, manual) to the `md` preset, by @Foxy9795.
- Add an `xml` preset with `xmllint-format` and `lemminx-format` (experimental), by @lalten.
- Add `check-gha-pinning` (experimental) to the `yaml` preset, by @lalten.
- Add `sfdb-lint` (experimental) to the `sql` preset, by @Zu67.
- Add `sqlclean-check` (experimental) to the `sql` preset, by @sqlstack-io.
- Add `seeitfail-check` (experimental, `manual` stage) to the `common` preset, by @Marshal-GG.
- Add `docdrift` (experimental) to the `py` preset, by @ArvtekEarn.
- Add `docrot` (experimental) to the `md` preset, by @dager23.

## [0.9.1]

### Enhancements

- The `mutmut-kill-survivors` workflow writes tests that carry their reason: each test gets a docstring with the business rule the mutation breaks (and its ticket or ADR when there is one), and the Write prompt now forbids patching out the function under test, asserting on log or message text, comparing default values and hard-coded ids.
  A survivor whose analysis cannot state a business rule still gets a test, written after the ones that have a rule, and the test's docstring says that no business rule could be found.
- The `mutmut-kill-survivors` workflow remembers what it tried: `scripts/mutmut_state.py` counts attempts per mutant across runs and parks a mutant after `max_attempts_per_mutant` failed tests (default 2, in `[tool.mutmut-workflow]`, with an optional `max_mutants_per_pass`).
  Each mutant gets one outcome (`suspected_bug`, `dead_code`, `test_design`, `equivalent` or `missing_test`), and only a missing test costs an attempt.
  State moves from `.mutmut-equivalents.json` to one file per module in `.mutmut-analysis/`, keyed by function hash, mutmut version, mutation settings and hashed dependencies, so a parked mutant reopens when any of them changes.
- Add `unref` (experimental) to the `py` preset, by @Apakottur.
- Add `biston` (experimental) to the `py` preset, by @mojzis.
- Add `repo-audit` (experimental) to the `common` preset, by @atlasautomaton.

### Changed

- `just test`, `CONTRIBUTING.md`, the pull request checklist and `CLAUDE.md` now name `zuban` next to `ty` and `pyrefly`: CI already ran it as the third type checker, but a local `just test` and the pre-commit hooks did not.

### Bug Fixes

- The `mutmut-kill-survivors` workflow no longer reports stale results or miscounts kills: Verify re-runs the targeted mutants and then one fresh run, mutants with no tests are collected, only mutants mutmut reports as `killed` count as killed, relayed mutant lists carry a checksum, proposed tests outside mutmut's test selection are refused, and a preflight stops the run on an old mutmut, a failing repeated test session or a missing `also_copy` entry.
  The `mutmut` dev dependency now requires 3.8.1 or newer, and `[tool.mutmut]` copies `CHANGELOG.md` into `mutants/`, without which the stats run failed in `test_changelog_section.py`.
- `just release` runs every pre-commit hook on all files before committing, so a bumped hook cannot reformat files after the tag; `just ship` shows the real error when a `gh` or `git` command fails; the preset revision check in `validate-presets` skips `tests/fixtures`, whose pins are asserted by the tests.
- The `skill` preset's `lintlang` hook no longer fails in repositories without an `AGENTS.md`: it checks the staged agent instruction files instead of always being given `AGENTS.md`.

## [0.9.0]

### Enhancements

- Add `auto-walrus` (experimental) to the `py` preset, by @MarcoGorelli.
- Add `just release X.Y.Z` and `just ship X.Y.Z` plus a changelog check and an automatic GitHub Release job: the release is tagged on `develop` first, validated and uploaded to TestPyPI by the tag run, then merged to `main` to publish to PyPI.
  See `RELEASING.md`.
- Add `scripts/check_archived_repos.py`, `just check-archived` and a CI step that fail when a preset references an archived or deleted GitHub hook repository, or any hook repository that is not an `https://` URL (`local` and `meta` are exempt).

### Changed

- Rename the Python package `gpc_init` to `pc_init` so it matches the `pc-init` PyPI name and CLI command.
  The CLI and PyPI package are unchanged; only code importing `gpc_init` directly needs updating.

### Bug Fixes

- The recommendations `Try:` command repeats the whole run (`--profile`, `--format`, `--output`, `--presets`, `--recommended`) and no longer ends in an empty `--framework=`; it is built by the same code as the `--force` hint (#74).

### Removed

- Merge the `ts` language into `js` (`.ts`/`.tsx` detection, `ts` and `typescript` aliases) and delete the `ts` preset, whose only distinct hook was an unconfigured eslint; `oxlint` and `biome-check` already cover TypeScript.
- Drop the archived `absolufy-imports` hook from the `py` preset and the archived `mirrors-prettier` hook from the `js` and `ts` presets.

## [0.8.1]

### New Features

- Add Cython, reStructuredText, and LaTeX language presets with detection metadata.
- Add an Agent Skills framework preset with automatic project detection.
- Expand the curated hook catalog with additional linting, formatting, documentation, security, and code-quality hooks.
- Add experimental hooks for Markdown doctests, Python export checks, and Git hygiene validation.

### Enhancements

- Update existing language and framework presets to newer hook revisions and refine selected hook stages and profiles.
- Improve README quickstart guidance by recommending uvx and document the expanded language, framework, and detection support.
- Add generated repository code-map guidance to the contributor instructions.

## [0.8.0]

Adds a `--profile` flag for opting into legacy/experimental hooks, makes language/framework metadata fully data-driven, and rounds out the preset catalog with reStructuredText and dead-link checking.

### New Features

- Add a `--profile` flag to opt into `legacy` and `experimental` hook categories on top of the always-on default preset baseline.
  `pc-init` now lists the available profiles alongside languages and frameworks, and hooks are annotated by category in the generated `AWESOME.md` (#4, #46).
- Add `rst` (reStructuredText) language preset (`rstcheck`).
- Add `nika` framework preset (`nika-check`) for statically auditing `*.nika.yaml` AI workflow files, auto-detected via any `*.nika.yaml` file in the repo, and added to the generated `AWESOME.md` list with a display name and emoji.

### Enhancements

- Add dead-link checkers (`darnlink`, `md-dead-link-check`) to the `md` preset.
- Reclassify and expand the Python preset's hooks into `preset`, `legacy`, and `experimental` categories (e.g. `mypy`, `flake8`, `isort`, `black`, `pyright` move to `legacy`/`experimental`).
- Split the Jupyter Notebook preset's combined `nbqa-ruff` hook into `nbqa-ruff-check` and `nbqa-ruff-format`, and recategorize `nbqa-check-ast`, `nbqa-isort`, and `nbqa-pyupgrade` as `legacy`.
- Replace the hardcoded extension/filename/alias/display-name/icon/framework-detector dictionaries scattered across `detector.py`, `resolver.py`, and `generate_awesome_list.py` with a `metadata.yaml` file co-located in each `lang/<id>/` and `framework/<id>/` directory, loaded through a new shared catalog module.
  Adding a new language or framework no longer requires touching multiple Python files.

### Documentation

- Document the `metadata.yaml` requirement for new languages/frameworks, and the `--profile` flag / hook-category concept, in `CONTRIBUTING.md` and `README.md`.
- Fix a relative `CONTRIBUTING.md` link in the README that 404s on the PyPI project page (it resolves against pypi.org rather than the repo tree).

### Build

- Add `zuban` as a third strict type checker alongside `ty` and `pyrefly`, enable each tool's strictest preset/rule set, and fix every finding surfaced.

## [0.7.0]

Adds the Behave BDD framework preset with auto-detection, a Python safety-linting hook, and fixes a language-id typo.

### New Features

- Add `behave` framework preset, recommending the `py` language and Behave-specific hooks, auto-detected via a `features/steps/` directory or a `behave.ini`/`.behaverc` file at the repo root, and added to the generated `AWESOME.md` list with a display name and emoji.
- Add `safelint` to the Python preset for safety-critical coding rule checks.

### Bug Fixes

- Rename the Rust language id from `ru` (which collided with the ISO 639-1 code for Russian) to `rs` (matching its `.rs` extension) across the CLI, detector, resolver, scripts, docs, and tests.

### Build

- Bump bundled hook revisions across most presets, including `ruff`, `ty`, `mypy`, `complexipy`, `typos`, `rumdl`, `trufflehog`, `semgrep`, `codespell`, `jscpd`, `vale`, `djlint`, `Biome`, `oxlint`, `eslint`, `stylelint`, `buf`, `squawk`, `terraform`, `tombi`, and others.

### Documentation

- Refresh the README's language/framework tables and auto-detection docs to cover Behave and the `rs` rename, and add a monthly PyPI downloads badge.

## [0.6.0]

Expanded the language catalog further and taught `--detect` to recognize the new languages.

### New Features

- Add `env` (`dotenv-linter`), `groovy` (`npm-groovy-lint`), and `lua` (`luacheck`) language presets.
- Auto-detect the new languages via `.env`/`.env.*` files, `.groovy`/`.gvy`/`.gradle` extensions and `Jenkinsfile`, and the `.lua` extension, respectively.

## [0.5.0]

Expanded the language/framework catalog, made every bundled hook self-documenting, and closed gaps found by cross-referencing MegaLinter's bundled linters.

### New Features

- Add `make` language preset (`checkmake`) for Makefile linting.
- Add `rb` (Ruby), `cpp` (C/C++), `proto` (Protocol Buffers), `swift`, `kt` (Kotlin), and `css` (CSS/SCSS/Sass) language presets.
- Add `ansible` framework preset (`ansible-lint`), detected via an `ansible.cfg` file at the repo root.

### Enhancements

- Cross-reference MegaLinter's bundled linters against every existing preset and add genuine gaps with verified, actively-maintained pre-commit hooks: `shfmt` (sh), `lintr` (R), `mypy` (Python), `stylelint` (react), `rstcheck`/`rstfmt` (Sphinx), Helm lint (k8s), and `jscpd`/`vale`/`lychee` (common).
- Refactor the `react` preset to recommend the new `css` language preset instead of hardcoding a duplicate `stylelint` hook.
- Backfill a `description:` field on every hook across all presets (~250 hooks), harvested from each hook's own upstream `.pre-commit-hooks.yaml` manifest (falling back to the hook's name, then the repo's GitHub description) via a new `scripts/harvest_hook_docs.py` maintainer script.
  Generated `.pre-commit-config.yaml` files are now self-documenting.
- Add roughly three dozen additional hook ids discovered from repos already in use, limited to genuinely distinct capabilities — skipping alternate install-method variants, upstream-deprecated ids, and hooks from "grab-bag" repos that are unrelated to the preset they'd land in.
- Add long-form names and emoji to `AWESOME.md`'s table of contents and section headings (e.g. "🦀 Rust (`ru`)"), with anchors generated to match GitHub's actual heading-slug algorithm.

### CI

- Enable the `vercheck` tag-name/version check on release tag pushes, verifying the git tag matches the version declared in `pyproject.toml`.

### Documentation

- Add an "Alternatives" section to the README pointing to MegaLinter for users who want a single all-in-one linter instead of curated pre-commit hooks.
- Add `CONTEXT.md` documenting the "hook capability" vs. "hook variant" distinction used when deciding which additional hook ids to include.
- Require every hook to declare a `description` in `CONTRIBUTING.md`'s hook quality bar, with a matching pull request checklist item.

### Build

- Add `ruamel.yaml` as a dev dependency, used by the new hook-description harvesting script to edit `preset.yaml` files without disturbing hand-written comments.

## [0.4.0]

Enhanced preset support with detection and recommendations, improved YAML rendering, and code quality improvements.

### New Features

- Add language and framework detection from repository structure: `--detect` flag automatically identifies programming languages and frameworks present in the repository.
- Implement `--recommended` flag to suggest and auto-apply recommended languages/frameworks from preset metadata.
- Support preset recommendations metadata: presets can now declare `recommended` field to suggest compatible language and framework combinations.

### Enhancements

- Improve YAML output rendering to strictly conform with pre-commit conventions and spacing requirements.
- Refactor preset loading and merging logic to support the new `recommended` metadata structure.
- Enhance resolver logic to provide actionable recommendations when user-selected languages or frameworks have suggestions.
- Improve test coverage for detection, recommendations, and YAML output validation.
- Update contributing guidelines with preset validation and installation commands.
- Refactor codebase for improved readability and maintainability with better separation of concerns.

### Tests

- Add comprehensive tests for language and framework detection from common file patterns.
- Add tests for recommendation resolution and suggestion generation.
- Add tests validating YAML output structure and pre-commit compliance.
- Enhance integration tests for CLI flows combining detection and recommendations.

## [0.3.1]

Preset updates and generate_awesome_list improvements.

### Enhancements

- Add `uv-audit` hook to the Python preset (runs on changes to `uv.lock` or `pyproject.toml`).
- Add `deptry` hook to the Python preset for detecting unused, missing, or transitive dependency issues.
- Add `primary_languages` (`docker`, `tf`) to the Kubernetes framework preset.
- Remove `checkov_diff` from the Kubernetes preset.
- Bump bundled hook revisions: `ruff` → v0.15.20, `ty` → v0.0.54, `rumdl` → v0.2.23, `django-upgrade` → 1.31.1.
- Filter `meta` repos from the generated AWESOME.md output.
- Remove the "Applied to every generated configuration" note from the Common section of AWESOME.md.
- Improve type annotations in `generate_awesome_list.py`.

## [0.3.0]

Expanded preset catalog, framework/language UX improvements, and CI refinements.

### New Features

- Add actionable language suggestion on framework mismatch: when none of the selected languages satisfy a framework's `primary_languages`, emit a consolidated `Try:` command that preserves existing `--lang` values so it is safe to re-run with `--force`.

### Enhancements

- Modernise `js` preset to complement `ts`: replace local prettier + typos with biome-check and mirrors-prettier scoped to JS/JSX/JSON/CSS/Markdown types.
- Add `ts` as a primary language for the `react` preset alongside `js`.
- Remove `biome-check` from the `react` preset — it is now inherited from the `js` preset.
- Consolidate `typos` hook into the `common` preset, removing redundant copies from individual language presets (`js`, `md`, `ru`).
- Add `codespell` hook to the `common` preset.
- Add R language preset with pre-commit hooks for the statistical programming language.
- Expand Python preset: add `numpydoc`, `nbstripout`, and `nbQA` hooks and autoupdate pins.
- Expand Jupyter Notebooks preset: add `nbqa` hooks for `check-ast` and `isort`.
- Expand Markdown preset: add `markdownlint-cli2` hook and autoupdate pins.
- Print unique repo count in `generate_awesome_list.py`.

### CI

- Restrict the "fail if hook revisions are outdated" step to tag pushes and the main branch, so it does not block work-in-progress feature branches.

## [0.2.0]

Enhanced CLI, richer preset catalog, and stronger validation and testing around preset loading, merging, and error handling.

### New Features

- Add a `pc-init list` subcommand and comma-delimited argument support for languages and frameworks.
- Introduce a version flag that prints the installed `pc-init` version and exits.
- Support custom preset catalogs from local directories or git URLs via a unified presets option and context-managed resolution.
- Implement diff-only behavior for existing config files, requiring `--force` to overwrite and providing unified diffs and guidance.

### Enhancements

- Refine CLI messages, exit codes, and stderr usage for unsupported languages/frameworks, missing presets, parse failures, and write errors.
- Extend preset discovery and alias resolution, standardizing on `preset.yaml` files and expanding language aliases.
- Add a common preset and expand bundled language and framework presets with curated hooks for Python, JS/TS, Go, Docker, Terraform, Markdown, SQL, notebooks, YAML, images, Git, Django, React, Sphinx, and Kubernetes.
- Introduce an AWESOME.md generator script based on the curated presets and document contribution guidelines for preset changes.
- Update README with detailed usage, preset lists, and examples, and refresh project metadata, licensing, and supported Python versions.
- Adopt `ryl` for YAML linting, configure `mutmut`, and adjust CI to validate and keep all preset hook revisions up to date.

### Build

- Adjust development dependencies to include tools for YAML linting, mutation testing, and broader Python version support, and remove now-unnecessary metadata files.

### CI

- Add a dedicated workflow to validate all preset YAML files and ensure hook revisions are current using `pre-commit` and `prek`, and switch existing workflow YAML linting to `ryl`.

### Documentation

- Rewrite and expand the README with motivation, installation, usage, preset tables, custom catalogs, and maintenance workflows.
- Add CONTRIBUTING guidelines, a pull request template, and YAML linting configuration documentation via `.ryl.toml`.

### Tests

- Greatly expand integration and unit tests to cover CLI flows, diff/force behavior, list/version commands, preset resolution, merging logic, YAML rendering, loader error paths, and exception messages.
- Add fixtures for language and framework presets to validate behavior with both bundled and custom catalogs.
