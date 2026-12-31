# Repository guide for agents

## Commits
- Write every commit message in **English**, following **Conventional Commits**:
  `type(scope): subject` — types: `feat`, `fix`, `chore`, `docs`, `style`, `refactor`,
  `perf`, `test`, `build`, `ci`, `revert`. Subject in imperative mood, lower case,
  no trailing period, ≤ 72 chars.
- Author identity must be **juju35** (`juju35 <julienstephan29@gmail.com>`), never an assistant identity.
- Messages are checked by **commitlint** (Conventional Commits) via the pre-commit
  `commit-msg` hook; run `pre-commit install` once so the hook is active locally.
- **External contributions**: add the contributor as a commit **co-author** (their GitHub
  noreply address) **only** when they supplied a patch/PR or a translation — never for a
  mere idea or feature issue.
- Keep history clean and linear: small, focused commits, one logical change each.
- `main` is protected by a ruleset: **squash-merge only**, the commit message is the PR
  **title + description** (not the commit list, so the screenshots bot's commits never
  reach `main`); tags follow a `v*` ruleset.

## Before opening a PR — run the checks locally
CI mirrors these; running them first avoids round-trips:
```sh
npm install --no-save --no-package-lock acorn@8.19.0 && node scripts/build-frontend.mjs
pre-commit run -a
vulture custom_components .vulture_whitelist.py --min-confidence 60
npx --yes jscpd@5.4.2 .
pytest
node --test test/*.test.mjs
```

## Releasing — how it works here
**No merge publishes a release**, a `feat` or a `fix` included: a release is started by hand only, with the Release
workflow (`gh workflow run release.yml`), when the maintainer asks for it. It publishes the version of `main` if it
has no tag yet. The notes
gather the CHANGELOG sections of every version since the previous tag.
`release-notes.sh` opens them with a call for support (Buy Me a Coffee, a star): never write these in the CHANGELOG.
**Never create a tag by hand.**

The `Version consistency` check (validate.yml) requires the **same version in every place**,
or the release fails.

Note: a version constant in the **panel JS is checked by the Release job too** — a PR can go green while the release fails silently if that constant is out of sync.

## Bumping the version
This is an **INTEGRATION** repo. A bump is complete only when **every** file below
carries the new version, updated together in one commit:
1. `CHANGELOG.md` → add a "## X.Y.Z - YYYY-MM-DD" section at the top (`### Features` | `Fixes` | `Performance` | `Maintenance`).
2. `custom_components/system_hub/manifest.json` → `"version": "X.Y.Z"`.
3. `custom_components/system_hub/const.py` → `VERSION: Final = "X.Y.Z"`.
4. `src/system-hub-panel/core.js` → `SYSTEM_HUB_PANEL_VERSION = 'X.Y.Z'`.
- The cards (`src/*-card/core.js`) carry **no version of their own**: their `*_VERSION` constant is the `"__VERSION__"`
  placeholder, replaced by the manifest's version when the release is built (`scripts/split-frontend.mjs`); the
  `Version consistency` check fails on a card that hardcodes one.
- Bump rule: `fix` → patch, `feat` → minor, breaking change → major.
- **Bump only when what users install changes** (shipped code, translations, assets of the
  release). CI, workflows, tests, screenshots, README, lint config, CLAUDE.md: no bump, no
  CHANGELOG entry, no version in the title (e.g. `ci: …`, `docs: …`, `test: …`, `chore: …`).
- A change that waits for the next version goes under `## Unreleased` at the top of the changelog, without a
  bump; the next bump turns that heading into its own `## X.Y.Z - YYYY-MM-DD` section.
- A bumping PR/commit title carries the version in parentheses, e.g. `feat: new option (X.Y.Z)`.

## README layout
- Header order: H1, then the badge row, then the repo's **own logo** centered under the badges —
  `<p align="center"><img src=".../custom_components/system_hub/brand/icon.png" width="120"></p>`.
- Keep the call for support under the logo (the Buy Me a Coffee button and a star, short): the Marketplace hides the badge row.
- **Brand logos**: right after the own logo, a centered `<p align="center">` row of the
  vendor logo(s) this integration targets
  (`images/*.png|svg`), each linking to the brand site where relevant.
- Keep image `width`/`height` bounded so it doesn't render oversized (HACS/Marketplace).
- The README is consumed by the **homeassistant-projects** showcase site at build — keep its
  structure intact. Keep the **Marketplace** install section (badge/button, "Settings →
  Marketplace → Add from link", `/local/community/` resources) and the **Buy Me a Coffee**
  link; the public description must not mention the author's city.

## User guide (`docs/`) — keep it up to date in the same PR
`docs/content/*.md` is the user guide, read on the showcase site at https://juju35.github.io/homeassistant-projects/projects/ha-system-hub/manual/, linked from the
top of the README. The README is the full reference; the guide is the short path for a new user.
- **Every PR that changes what a user sees or does updates the guide too**, in the same PR: a module, tab, setting,
  default value, button, card or card option added, renamed, removed or changed; a new requirement (Home Assistant
  version, integration); a changed install step. Check each page: modules (group, default), panel, everyday tasks,
  cards, migrating, words used, troubleshooting. A change with nothing to say there (internal refactor, fix of a bug
  the guide never described, CI) leaves it alone.
- Same facts as the README and the code: names of the current UI (Sentinel, Updates, Versioning, Cleanup), defaults
  read from the code, never invented.
- Built with Astro (`cd docs && npm ci && npm run build`, into `docs/dist/`, not committed), with the layout shared by
  every ha-* user guide (`docs/src/`, shared: change only `docs/guide.config.mjs` and `docs/content/` here; see
  `docs/README.md` for the front matter and the Markdown it understands).
- Each page opens with `> [!SUMMARY]` (in short), each feature gets a `> [!EXAMPLE]`; callouts `> [!TIP]` /
  `> [!NOTE]` / `> [!WARNING]`; captures `![alt](shot:<name>|<width>)` (the `-dark` twin switched with the theme),
  never a capture that `screenshots/` doesn't have (a capture shown in the guide must still be shown in the README).
- English only, short steps, no option reference tables (link to the README section instead).
- Check it renders (`npm run dev`: desktop and a 390 px phone, light and dark) before pushing; a guide-only change is
  `docs:`, no bump.
- **Deployment is automatic**: `pages.yml` deploys the guide at each merge on `main` that touches `docs/`, and the
  `guide` job of `release.yml` calls it after each published release. Run `gh workflow run pages.yml` to deploy by hand.

## Supported integrations
This builds on other Home Assistant integrations, so keep the `## Supported integrations` section (title verbatim) listing the HA integrations it works on top of, with a link to each.

## Source layout
- The panel and the cards are ES modules in `src/system-hub-panel/` and `src/<card>/` (entry `src/<stem>/index.js`), assembled by `scripts/build-frontend.mjs` (`scripts/bundle.mjs`) into `custom_components/system_hub/frontend/system-hub-panel.js` and `frontend/cards/<card>.js` (a stem ending in `-card`), the classic scripts the integration serves: modules concatenated in the order of the entry file, import lines removed, `export` dropped. The assembled files are **not committed** (gitignored); build them before `pytest`, the node tests and the screenshots (CI and the release do).
- The drawings of Devices → House (`src/system-hub-houses/`) are a module of their own, `frontend/system-hub-houses.js`, imported by the panel when the house or the settings of its rooms is first shown (`src/system-hub-panel/houses.js`); its entry lists what it exports.
- After a read of the state, the panel writes only what shows something else (`_render(true)`, `keep-drawn.js`): it compares the HTML drawn before with the new one, never with the page. What changes the page outside `_render` (a mount, `_hsFit`) sets `_drawnHtml` to null when it replaces a part of that HTML. A background read ends with `_idleRender()` or `_readRender(force)`, never `_render()`.
- Modules share one scope, so top-level names stay unique across modules; a new module must be listed in its `index.js`.
- The release adds a `.gz` next to each frontend file: Home Assistant serves it in the file's place. Replacing a file of an installed release by hand means removing its `.gz` too.
- Translations: one file per language in `src/<card>/i18n/<lang>.js` (`export default { … };`), gathered by the table file next to them and rebuilt into a single object literal at build for `scripts/i18n-split.mjs`.
- `system-hub-icons.js` (under 40 KB) stays committed as it is.
- The release minifies the frontend with `scripts/minify.mjs` (esbuild) before the zip; sources, tests and screenshots keep the readable files.

## Translations
- English is the source. Keep every language in sync when a user-facing string changes.
- Languages to keep in sync: en, fr, de, es, it, nl, pt, pl, sr, sr-Latn, ro, da, sv, bg, ru, uk, hu, sk, cs, sl, lv, el (no Irish or Maltese).
- Integration strings: `custom_components/system_hub/translations/*.json` (all languages).
- Card UI strings are split per language by `scripts/i18n-split.mjs`; the non-English outputs are generated — **do not hand-edit them**; a CI check fails if the split is stale.

## Screenshots — do not edit or commit them by hand
The Screenshots workflow regenerates them on the PR branch and commits them as the
`juju35-screenshots[bot]` GitHub App, so the PR checks re-run on that commit by themselves.
Comparison is exact. They are English, with light/dark twins, neutral/mock data, and never
real family names. **One GIF per distinct animation/state/variant** (not one per repo).
No capture that serves no purpose: every file in `screenshots/` is shown in the README, and the README shows only captures the scripts render — `scripts/check_screenshots.py` (pre-commit hook `screenshots-used`, run in CI) fails otherwise. A capture no longer shown is removed from the screenshot list and deleted; a new one is added to the README with its twin. Tests on `screenshots/` flag only orphan files, never a capture just listed and not rendered yet (the workflow commits it after the first push).

## Cards — UX & rendering
- Check rendering under **WebKit/Safari** (a `subgrid`-at-`:hover` bug has bitten before).
- New card or visual rework: **propose design options to choose from** before implementing.
- Visual editor: a mini-card's editor also exposes the **full-card options its expanded view
  uses** (README marks them "both"); complex options (lists/objects) stay **YAML-only**,
  flagged in the README.

## Conventions
- Prefer YAML over UI configuration; keep configurations minimal; test iteratively.
- Keep `ha-*` repos **independent**: no shared/factored code across repos — duplication is fine.
- English-only README and screenshots; mock/neutral data in any published screenshot.
- Call it the **Marketplace** (Home Assistant 2026.11), not HACS, in docs, issue comments
  and user replies.
- Reply to GitHub issues in the **language of the issue / reporter**, not French by default.
