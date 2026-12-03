# Development

## Set up

Requirements: Ubuntu 26.04 (or another GNOME 48+ desktop), Python 3.12+, `python3-gi`,
`python3-venv`, `ffmpeg`, `pipewire-bin`, and Node.js 22 for linting the extension.

```bash
git clone https://github.com/UbuntuTools/dictado.git
cd dictado
make venv          # .venv with the dev tools; reuses the system's PyGObject
npm ci             # ESLint for the extension
```

## Everyday commands

| Command | What it does |
| --- | --- |
| `make check` | Lint, type checks and tests — what CI runs for Python |
| `make format` | Format and auto-fix |
| `make lint-extension` | ESLint on the extension |
| `make smoke` | Loads the extension in a headless GNOME Shell with a fake service |
| `./install.sh --dev` | Installs from this checkout; code changes apply after `systemctl --user restart dictado` |
| `journalctl --user -u dictado -f` | Service log |

## Standards

- Python is fully typed and checked with `mypy --strict`; style and common bugs with Ruff
  (including its security rules).
- New logic goes into `core/` with unit tests. Code that touches the system goes into an
  adapter (`audio/`, `engine/`, `desktop/`) and is kept thin.
- The D-Bus interface `dev.dictado.Dictado1` must stay compatible: add, never change or remove.
- Commits and pull requests follow the
  [organization's contributing guide](https://github.com/UbuntuTools/.github/blob/main/CONTRIBUTING.md).

## Releases

1. Update `__version__` in `src/dictado/__init__.py`, `version-name` in the extension's
   `metadata.json` and `CHANGELOG.md`, in a pull request.
2. After it is merged, tag `main`: `git tag -a vX.Y.Z -m "Dictado X.Y.Z" && git push origin vX.Y.Z`.
3. The release workflow publishes the GitHub release with, each next to its SHA-256:
   - `dictado-X.Y.Z.tar.gz` — the source, used by the one-line installer;
   - `dictado_X.Y.Z_all.deb` — Ubuntu package (`packaging/debian/build.sh`);
   - `DictadoSetup.exe` — Windows installer (`packaging/windows/build.ps1`).
