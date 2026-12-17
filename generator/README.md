# profile_gen

Generates the seven SVGs of the GitHub profile README (five panels, two of them link tiles) into `../assets/`. A scheduled workflow (`.github/workflows/profile.yml`) runs it daily and commits the assets when they change.

## What it draws

A block explorer over the GitHub contribution calendar. One block is one day and one transaction is one contribution. Each block's hash is `sha256(f"{ISO day}:{tx_count}:{prev_hash}")`, chained from a genesis previous hash of 64 zeros. The chain starts at the first day with contributions, and the panel shows the last 8 blocks. The head is the last complete UTC day, so a run at any hour has a full day to draw. Cells per block scale linearly to the busiest of the 8 visible blocks, which fills 24 cells (`ceil(count / busiest * 24)`), while the label keeps the exact count.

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

## Link tiles

An `<img>` SVG cannot hold links, so the email, LinkedIn and website buttons are their own SVGs (`link-mail.svg`, `link-linkedin.svg`, `link-site.svg`), each wrapped in an `<a>` in the README. The four images share one line, so their widths in the README are percentages of the 880px column: the ask card is 268px (`30.4%`) and each tile 204px (`23.1%`). Change a tile width in `panels.py` and the README percentages together; a test compares the committed README row with the drawn widths.

The website link carries `?utm_source=github-readme` and the email link is a prefilled mailto (subject `Found you on GitHub`), both set in `configs/profile.yaml` and repeated in the README, which cannot read the config.

## Recent content

The last row is three tiles (`recent-1.svg` to `recent-3.svg`) for the newest projects, blog posts and talks on benwolfaardt.com. `SitemapPostsAdapter` reads `sitemap.xml` for the pages and their `lastmod`, and `llms.txt` for the titles. `lastmod` is the edit date, because the site publishes no separate publish date. Each tile links to its page with `?utm_source=github-readme`. The links live in the README between `<!-- recent:start -->` and `<!-- recent:end -->`, which `generate` rewrites, so the workflow commits `README.md` as well as `assets/`. If the site cannot be read, the previous tiles and block stay.
