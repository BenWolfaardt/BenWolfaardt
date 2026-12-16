# profile_gen

Generates the five SVG panels of the GitHub profile README into `../assets/`. A scheduled workflow (`.github/workflows/profile.yml`) runs it daily and commits the assets when they change.

## What it draws

A block explorer over the GitHub contribution calendar. One block is one day and one transaction is one contribution. Each block's hash is `sha256(f"{ISO day}:{tx_count}:{prev_hash}")`, chained from a genesis previous hash of 64 zeros. The chain starts at the first day with contributions, and the panel shows the last 8 blocks. The head is the last complete UTC day, so a run at any hour has a full day to draw.

Public commit labels come from the public events feed (one compare call per push to a repo owned by the login). Most work is private, so labels are sparse and the panel degrades to unlabelled cells.

## Layout

- `profile_gen/core/` is the inside: `models` (frozen dataclasses), `ports` (one `Protocol` per file), `interactors` (pure functions, including the SVG and README checks), `exceptions.py`
- `profile_gen/services/` is orchestration: `BuildProfileService` takes ports and calls interactors
- `profile_gen/adapters/` are the driven adapters: `github` (GraphQL calendar and stats, public events), `render` (Jinja SVG templates and the asset writer), `config` (YAML content and the `PROFILE_TOKEN` setting), `clock`
- `profile_gen/controllers/cli.py` is the composition root
- `configs/profile.yaml` holds the non-secret content: identity, stack, career, next block

`import-linter` enforces the dependency rule from the contracts in `pyproject.toml`.

## Run

```bash
export PROFILE_TOKEN=<a PAT with read:user>   # or put it in generator/.env, which is gitignored
uv sync
uv run python -m profile_gen            # same as `generate`: writes ../assets/*.svg
uv run python -m profile_gen check      # size, forbidden content, well-formed XML, README images resolve
```

The token is read as a `SecretStr` and never appears in the SVGs or the logs.

## Develop

```bash
uv run pytest
uv run ruff check . && uv run ruff format .
uv run mypy profile_gen
uv run lint-imports
```
