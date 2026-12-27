# pc-init

[![Tests](https://github.com/cleder/gpc-init/actions/workflows/test-build-publish.yml/badge.svg?branch=main)](https://github.com/cleder/gpc-init/actions/workflows/test-build-publish.yml) [![codecov](https://codecov.io/gh/cleder/gpc-init/graph/badge.svg?token=3enkN1Q8JM)](https://codecov.io/gh/cleder/gpc-init) [![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit)](https://github.com/pre-commit/pre-commit) [![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff) [![pyrefly](https://img.shields.io/badge/type_checker-pyrefly-blue)](https://github.com/facebook/pyrefly) [![ty](https://img.shields.io/badge/type_checker-ty-blue)](https://github.com/astral-sh/ty) [![zuban](https://img.shields.io/badge/type_checker-zuban-blue)](https://github.com/zubanls/zubanls-python) [![GPLv3 License](https://img.shields.io/pypi/l/pc-init)](https://opensource.org/license/gpl-3-0/) [![Python Version](https://img.shields.io/pypi/pyversions/pc-init)](https://www.python.org/) [![PyPI - Version](https://img.shields.io/pypi/v/pc-init)](https://pypi.org/project/pc-init/) [![Status](https://img.shields.io/pypi/status/pc-init)](https://pypi.org/project/pc-init/) [![PyPI Downloads](https://static.pepy.tech/personalized-badge/pc-init?period=monthly&units=INTERNATIONAL_SYSTEM&left_color=BLACK&right_color=GREEN&left_text=downloads%2Fmonth)](https://pepy.tech/projects/pc-init)

Generate a [pre-commit](https://pre-commit.com/) or [prek](https://github.com/j178/prek/) `.pre-commit-config.yaml` (or a prek-only `prek.toml`) for your project from curated language and framework presets — so you get the right linters, formatters, and quality tools wired up with a single command instead of copying configs between repos.
Works with [prek](https://github.com/j178/prek/) and [pre-commit](https://pre-commit.com/)

## Motivation

Every new repository needs a `.pre-commit-config.yaml`.
Each language and framework has its own recommended linters, formatters, and quality tools, each with its own hook URL and revision.
`pc-init` encodes those choices in version-controlled presets so you run one command instead of copying configs and looking up hook URLs.
The bundled presets pin specific hook revisions — run `pre-commit autoupdate` or `prek autoupdate` after generation to pull in the latest versions.

## Alternatives

If you'd rather run one all-in-one Docker-based linter instead of wiring up individual pre-commit hooks, see [MegaLinter](https://github.com/oxsecurity/megalinter).
`pc-init` takes the opposite approach: it generates a `.pre-commit-config.yaml` of individually-pinned, curated hooks that run natively via `pre-commit`/`prek`, so you can see, version, and update each tool independently.

## Awesome Pre-commit Hooks

The curated hooks bundled with `pc-init` are also published as a standalone reference at [awesome-pre-commit-hooks](https://github.com/cleder/awesome-pre-commit-hooks) — a browsable list of every hook organised by language and framework.

## Quickstart

In an existing repository, let `pc-init` detect what's there and generate a config in one command (no install required):

```bash
cd my-project
uvx pc-init --detect
```

Or specify languages and frameworks explicitly:

```bash
uvx pc-init --lang py --framework django
```

Then install the hooks:

```bash
pre-commit install
# or
prek install
```

## Installation

It is recommended that you use `pc-init` with `uvx` to get the latest version of the tool and the hooks, but you can install it permanently with:

```bash
uv tool install pc-init
```

## Usage

```text
Usage: pc-init [OPTIONS] COMMAND [ARGS]...

  Generate a .pre-commit-config.yaml for your project.

Options:
  --lang       TEXT  Language preset to include (repeatable, or
                     comma-delimited: --lang=py,js). Run `pc-init list` to
                     see supported values from the active catalog.
  --framework  TEXT  Framework preset to layer on top of language baselines
                     (repeatable, or comma-delimited: --framework=react,django).
                     Run `pc-init list` to see supported values from the
                     active catalog.
  --force            Overwrite an existing output file without prompting.
  --recommended      Automatically include all languages and frameworks
                     recommended by the selected presets.
  --detect           Auto-detect languages and frameworks from the current
                     directory and merge them with any explicitly supplied
                     --lang/--framework values.
  --profile    TEXT  Hook profile to include on top of the default preset
                     baseline (repeatable, or comma-delimited:
                     --profile=legacy,experimental). preset hooks are always
                     included. Supported: legacy, experimental.
  --output     TEXT  Output file path. Defaults to .pre-commit-config.yaml,
                     or prek.toml with --format toml. A .toml/.yaml/.yml
                     extension that contradicts --format is an error.
  --format     [yaml|toml]
                     Output format: yaml (.pre-commit-config.yaml) or toml
                     (prek.toml). The toml format is read by prek only; plain
                     pre-commit cannot read it.  [default: yaml]
  --presets    TEXT  Preset catalog to use. Accepts a local directory path or
                     a git repository URL (https://, git@, git://, ssh://).
                     The directory / repo root must contain lang/ and
                     framework/ subdirectories. Defaults to the bundled
                     presets.
  --version          Show version and exit.
  --help             Show this message and exit.

Commands:
  list  List available language and framework presets in the active catalog.
```

### List available presets

Run `pc-init list` to discover all supported languages and frameworks in the active catalog (bundled or custom):

```bash
pc-init list
```

```text
Languages:
  cpp, css, csv, docker, env, go, groovy, img, js, kt, lua, make, md, nb, proto, py, pyx, r, rb, rs, rst, sh, sql, swift, tex, tf, toml, xml, yaml

Frameworks:
  ansible, behave, django, git, k8s, nika, react, skill, sphinx

Profiles (opt in with --profile; preset is always included):
  experimental, legacy
```

Use `--presets` to list what a custom catalog provides:

```bash
pc-init list --presets /path/to/my-presets
pc-init list --presets https://github.com/org/my-presets
```

## Supported presets

**Languages** — pass as `--lang`:

| ID | Language |
|----|----------|
| `py` | Python |
| `js` | JavaScript / TypeScript |
| `go` | Go |
| `rs` | Rust |
| `sh` | Shell / Bash |
| `nb` | Jupyter Notebooks |
| `md` | Markdown |
| `img` | Images |
| `docker` | Docker |
| `sql` | SQL |
| `csv` | CSV |
| `tf` | Terraform |
| `toml` | TOML |
| `yaml` | YAML |
| `make` | Makefiles |
| `rb` | Ruby |
| `cpp` | C / C++ |
| `proto` | Protocol Buffers |
| `swift` | Swift |
| `kt` | Kotlin |
| `css` | CSS / SCSS / Sass |
| `r` | R |
| `env` | Env / Dotenv Files |
| `groovy` | Groovy |
| `lua` | Lua |
| `pyx` | Cython |
| `rst` | reStructuredText |
| `tex` | LaTeX |
| `xml` | XML |

Language aliases `python`, `javascript`, `typescript`, `ts`, `rust`, `ruby`, `golang`, `shell`, `bash`, `image`, `notebook`, `jupyter`, `dockerfile`, `makefile`, `terraform`, `c`, `c++`, `kotlin`, and `cython` are also accepted.

**Frameworks** — pass as `--framework`:

| ID | Framework |
|----|-----------|
| `react` | React |
| `django` | Django |
| `sphinx` | Sphinx documentation |
| `git` | Commit message linting |
| `k8s` | Kubernetes |
| `ansible` | Ansible |
| `behave` | Behave BDD for Python |
| `nika` | Nika AI workflow auditing |
| `skill` | Agent skill & plugin linting |

## Auto-detecting languages and frameworks

`--detect` scans the current directory, infers languages from file extensions and frameworks from indicator files, and uses the results exactly as if you had passed them with `--lang` and `--framework`.

```bash
pc-init --detect
```

```text
Detected languages: md, py, yaml, sh, js
Detected frameworks: git
Generated .pre-commit-config.yaml with languages: md, py, yaml, sh, js and frameworks: git
```

Detected values are merged with any explicitly supplied flags — duplicates are dropped:

```bash
pc-init --detect --lang sql   # adds sql on top of whatever is detected
```

If the file already exists and differs, the suggested overwrite command uses explicit `--lang` and `--framework` values so the re-run is fully deterministic:

```text
Run with --force to overwrite '.pre-commit-config.yaml'.
  Try: pc-init --lang=md,py,yaml,sh,js --framework=git --force
```

**Language detection** is based on file extensions (common vendored directories such as `.git`, `node_modules`, `.venv`, `__pycache__`, and `dist` are skipped):

| Extension(s) | Language |
|---|---|
| `.py`, `.pyi` | `py` |
| `.js`, `.mjs`, `.cjs`, `.jsx`, `.ts`, `.tsx` | `js` |
| `.go` | `go` |
| `.rs` | `rs` |
| `.rb` | `rb` |
| `.c`, `.h`, `.cpp`, `.cc`, `.cxx`, `.hpp`, `.hh`, `.hxx` | `cpp` |
| `.proto` | `proto` |
| `.swift` | `swift` |
| `.kt`, `.kts` | `kt` |
| `.css`, `.scss`, `.sass` | `css` |
| `.sh`, `.bash` | `sh` |
| `.sql` | `sql` |
| `.csv` | `csv` |
| `.tf`, `.tfvars` | `tf` |
| `.md`, `.markdown` | `md` |
| `.ipynb` | `nb` |
| `.yaml`, `.yml` | `yaml` |
| `.r` | `r` |
| `.png`, `.jpg`, `.jpeg`, `.gif`, `.webp`, `.svg` | `img` |
| `.lua` | `lua` |
| `.groovy`, `.gvy`, `.gradle` | `groovy` |
| `.pyx` | `pyx` |
| `.rst`, `.rest` | `rst` |
| `.tex`, `.sty`, `.cls` | `tex` |
| `.xml`, `.xsd`, `.xsl`, `.xslt` | `xml` |
| `.env`, `.env.*` (filename) | `env` |
| `Dockerfile` (filename) | `docker` |
| `Makefile` (filename) | `make` |
| `Jenkinsfile` (filename) | `groovy` |

**Framework detection** is based on indicator files:

| Indicator | Framework |
|---|---|
| `manage.py` at the repo root | `django` |
| `package.json` with `react` in `dependencies` or `devDependencies` | `react` |
| `conf.py` (root or `docs/`) containing `sphinx` | `sphinx` |
| Any `.yaml`/`.yml` file outside `.github/` containing `apiVersion:` and `kind:` | `k8s` |
| `.github/workflows/` directory with at least one `.yml` file | `git` |
| `ansible.cfg` at the repo root | `ansible` |
| `features/steps/` directory, or `behave.ini`/`.behaverc` at the repo root | `behave` |
| Any `*.nika.yaml` file | `nika` |
| Any `SKILL.md` file, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, or a `.claude/agents`/`.claude/commands` directory | `skill` |

## Language suggestions for frameworks

Some framework presets declare the languages they are typically used with.
If none of your `--lang` selections match, `pc-init` prints an informational note and a ready-to-run command that adds the missing languages:

```text
Note: preset 'react' recommends adding: --lang=js,css
      Try: pc-init --lang=go,js,css --framework=react --force
```

The suggested command repeats your whole run (`--framework`, `--profile`, `--format`, `--presets`, `--output`, `--recommended`) and adds the missing languages, so no hooks you already selected are removed.
It ends in `--force` because it overwrites the file that was just generated, with no diff.
Credentials in a `--presets` URL are hidden in the hint; add them back before running it.

Pass `--recommended` to apply all suggestions automatically in a single run:

```bash
pc-init --lang go --framework react --recommended
```

You can also omit `--lang` entirely when using `--recommended` with at least one framework — the recommended languages are used as the starting set:

```bash
pc-init --framework django --recommended
```

## Hook profiles

Every hook belongs to a category: `preset` (the curated default, always included), `legacy` (superseded by a newer hook already in the same preset, but still usable — e.g. Python's `mypy`/`flake8`/`isort`/`black`/`pyright`, superseded by `ty`/`ruff`), or `experimental` (brand-new, not-yet-proven hooks).
By default only `preset` hooks are included.
Use `--profile` to add `legacy` and/or `experimental` hooks on top of the default baseline:

```bash
pc-init --lang py --profile legacy
pc-init --lang py --profile legacy,experimental
```

`--profile` is repeatable/comma-delimited, just like `--lang`/`--framework`.

## Examples

Auto-detect everything:

```bash
pc-init --detect
```

Auto-detect and add an extra language:

```bash
pc-init --detect --lang sql
```

Python project:

```bash
pc-init --lang py
```

JavaScript project with React:

```bash
pc-init --lang js --framework react
```

Python + Django, overwriting an existing config:

```bash
pc-init --lang py --framework django --force
```

Multiple languages (two equivalent forms):

```bash
pc-init --lang py --lang js
pc-init --lang=py,js
```

Django project, letting `pc-init` pick the language automatically:

```bash
pc-init --framework django --recommended
```

## Custom presets

Point `--presets` at a local directory or a git repository that contains `lang/` and `framework/` subdirectories in the same layout as the bundled presets.

Local directory:

```bash
pc-init --lang py --presets /path/to/my-presets
```

Git repository:

```bash
pc-init --lang py --presets https://github.com/org/my-presets
```
