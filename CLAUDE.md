# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Local, machine-specific settings

Anything specific to one machine or one person (local checkout paths, virtualenv location,
device or host names, Adobe Developer Console project/client IDs, cert file locations, ports
you actually use, personal workflow notes) belongs in **`CLAUDE.local.md`**, not in this file.

- `CLAUDE.local.md` is git-ignored and is loaded by Claude Code automatically next to this file.
- Start one by copying the template: `cp CLAUDE.local.md.example CLAUDE.local.md`.
- Never write real paths, IDs, hostnames, secrets or tokens into `CLAUDE.md`, the README, code
  comments or commit messages. Secrets go in `.env` (also git-ignored); see `.env.example`.

## What this is

A Flask web app that signs in to a user's Adobe Lightroom account with OAuth2 and lets them
browse their Lightroom (cloud) albums and photos.

## Layout

| File | Role |
|------|------|
| `app.py` | Flask app: routes, auth decorator, token refresh, error handlers, startup (HTTPS, bind host) |
| `oauth_handler.py` | Adobe IMS OAuth2: authorize URL, code exchange, refresh. Holds no per-user state |
| `lightroom_client.py` | Lightroom API client (`https://lr.adobe.io/v2`): paging, catalog/cover caches, redirect and 429 handling, ID validation |
| `token_store.py` | In-memory, per-process server-side token store keyed by a random session id |
| `templates/`, `static/` | Jinja templates and CSS |
| `tests/` | pytest suite, mocks only |

## Commands

```bash
python3 -m venv venv && source venv/bin/activate   # or ./setup.sh / setup.bat
pip install -r requirements-dev.txt                # app + test deps
python -m pytest tests                             # run the tests (no network, no Adobe account)
ruff check . && ruff format --check .              # lint and formatting (ruff format . fixes)
python app.py                                      # serves https://localhost:8443
```

Always use `python -m pytest`, so the active venv's pytest runs. Importing `app` creates
`lightroom_gallery.log` in the current directory; it is git-ignored.

## Configuration

All configuration comes from environment variables, loaded from `.env` by `python-dotenv`.
`.env.example` lists them: `ADOBE_CLIENT_ID`, `ADOBE_CLIENT_SECRET`, `ADOBE_REDIRECT_URI`,
`FLASK_SECRET_KEY`, `FLASK_DEBUG`, `PORT`, `HOST`, `ALBUMS_PER_PAGE`, `PHOTOS_PER_PAGE`, plus
`LOG_LEVEL`, `SSL_CERT_FILE`, `SSL_KEY_FILE` and the optional `REQUESTS_CA_BUNDLE` (read by
`requests` itself, not by the app). When adding a new setting, read it with
`os.getenv` with a safe default and add it to `.env.example` with a placeholder value.

## Conventions and invariants

- **Tokens stay server-side.** The session cookie holds only a random `sid`; Adobe access and
  refresh tokens live in `token_store`. Don't put tokens in the cookie, templates or logs.
- **Token refresh is serialized** per session with `SessionEntry.lock`, so a page full of
  thumbnails triggers one refresh. Keep that when changing the refresh path.
- **Validate IDs and URLs** from requests with `_check_id` / `_validate_api_url` before they go
  into an Adobe API URL. Redirects are followed by hand, and only to `lr.adobe.io`.
- **Always verify Adobe's TLS certificates.** Never pass `verify=False`. A network with its own
  CA is handled by pointing `REQUESTS_CA_BUNDLE` at a PEM bundle.
- **Logging:** pass user-controlled values through `log_safe`, and never log codes, tokens or
  client secrets.
- **Debug mode is loopback-only:** `resolve_bind_host` refuses `FLASK_DEBUG=true` on a
  non-loopback `HOST`. Don't weaken this.
- The app is HTTPS-only (session cookies are `Secure`); it uses `cert.pem`/`key.pem` if present,
  otherwise an ad hoc self-signed cert.
- Pin runtime dependencies in `requirements.txt`; test-only ones go in `requirements-dev.txt`.

## Tests

- Tests must never reach the network: `tests/conftest.py` makes any real HTTP call fail.
  Mock `requests` (or the client/handler methods) instead.
- `conftest.py` sets dummy Adobe credentials before `app` is imported, so a real `.env` never
  leaks into tests. Use the `make_browser`, `app_module` and `lr_client` fixtures.
- Add or update tests with every behaviour change, and keep the README's test table current
  when adding a test file.

## Git

- Never commit or push to `main` directly. Work on a branch and open a pull request to `main`
  (GitHub: `mattgalvin/lightroom-browser`).
- CI (`.github/workflows/ci.yml`) must pass before merging. It checks lint, formatting and tests.
  Run the same checks before pushing.
- Matt merges pull requests. Ask before pushing, unless Matt asked for the pull request.
- This repo is public. Commit with a GitHub no-reply email address.
- End commit messages with the `Co-Authored-By` line your session gives you.

More than one Claude chat may work in this folder, and they cannot see each other:

- Before starting, run `git fetch` and `git status`, and read the recent commits.
- Leave changes you did not make alone, and tell Matt about them.
- Commit your finished work before handing back to Matt.
