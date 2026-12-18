# Project files: what each one is for

Short and basic. Grouped by purpose. Keep it updated when a file is added or removed.

## Repository hygiene

| File | Why it exists |
|---|---|
| `.gitignore` | Keeps secrets, the database, caches and virtual environments out of Git. |
| `.editorconfig` | Gives every editor the same indentation, line endings and final newline. |
| `LICENSE` | States the terms under which others may use the code. |

## Dependencies

| File | Why it exists |
|---|---|
| `requirements.txt` | Packages needed to run the app (Django, django-countries, gunicorn, whitenoise). |
| `requirements-dev.txt` | Adds tools for development only (pytest, ruff, debugpy). Not installed in production. |

## Docker and Compose

| File | Why it exists |
|---|---|
| `Dockerfile` | Builds the image in three stages: `base` (runtime), `dev` (adds test and lint tools) and `prod` (code baked in, runs gunicorn). |
| `docker/entrypoint.sh` | Runs before the main command: applies migrations and, in production, collects static files. Skips both if `manage.py` is missing. |
| `.dockerignore` | Keeps `.git`, `.env`, caches and the database out of the build context and the image. |
| `compose.yaml` | Production-like setup: one service, the `dados` volume for the SQLite file, port bound by `APP_BIND` and `APP_PORT`. |
| `compose.override.yaml` | Loaded automatically in development: mounts the code, runs `runserver` with debug on, forces the port to `127.0.0.1`. |
| `.env.example` | Template for the environment variables. Copy it to `.env` (`make init`) and fill it in. `.env` is never committed. |

## Commands

| File | Why it exists |
|---|---|
| `Makefile` | One entry point for common tasks (`make up`, `make migrate`, `make shell`). Run `make help` for the list. |
| `scripts/backup.sh` | Copies the SQLite database with the backup API, checks it and keeps the latest copies in `$HOME/Documents`. It accepts `COMPOSE`, `BACKUP_DIR` and `BACKUP_KEEP`; refuses a destination inside the project and requires the `app` service to be running. |
| `scripts/backup_from_debian.sh` | Run on the development PC: starts `scripts/backup.sh` on the Debian host over one reused SSH connection, copies the created file with SCP, verifies its SHA-256 checksum and saves it under `$HOME/Documents/Docker_db_file/trip_planner`. |
| `scripts/restore.sh` | Restores a checked backup after typing `SIM`, keeping a safety backup of the current database first. |

## Django project

| Path | Why it exists |
|---|---|
| `manage.py` | Django's command-line tool (migrate, createsuperuser, runserver). |
| `config/settings.py` | All configuration. Everything environment-specific is read from environment variables. |
| `config/urls.py` | Top-level URL routing. |
| `config/wsgi.py` | Entry point gunicorn uses to serve the app. |
| `config/asgi.py` | Entry point for async servers. Not used yet. |
| `apps/` | The Django apps (models, views, forms, templates). Thin, no business rules. |
| `apps/contas/` | Login and logout with Django auth (no models). Accounts are created by the admin. |
| `apps/viagens/` | Trips, destinations and itinerary activities (models and migrations), the trip list (one table row per trip with start, end and total spent, newest first; planning and completed), the separate stand-by list and the confirmation screens for state changes and deletion. |
| `templates/base.html` | Base page in pt-BR (top bar with user and logout) that every page extends. |
| `static/css/pico.min.css` | Pico CSS 2.1.1 (MIT, license beside it), vendored so the UI works offline. Replace the file to upgrade. |
| `static/css/app.css` | Small project styles on top of Pico (for example the red `perigo` button for destructive actions). |
| `static/js/despesa_formulario.js` | Shows or hides the optional fields of the expense form (rate and foreign-currency balance) from the currency and the payment method (RN-37). The server applies the same rule. |
| `apps/despesas/` | Expense categories and expenses: models and migrations (the default categories are seeded by migration `0012`, which also renames the old "Passeios" to "Passeios e Lazer"), plus the screens to list, create, edit and delete the expenses of a trip (the BRL value is computed on save by `servicos/despesas.py`; there is no IOF). Also holds `CompraDeMoeda` (foreign-currency purchases, migration `0015`) and `SaqueDeMoeda` (withdrawing what is left, RN-43, migration `0017`), the "Moeda estrangeira" section of the trip page, the separate statement screen (`extrato.html`, RF-24) and the withdrawal form (`saque_formulario.html`, RF-29); `compras.py` groups the purchases by type and currency, computes each group's balance (withdrawals are debits, RN-34, RN-43), the group average, the realignment of the allocated values (RN-44) and the BRL closing of each group. |
| `apps/saldos/` | Migration-only shell kept so the historical migrations that reference `saldos.Saldo` stay loadable. The balances feature (models, views, forms, service, templates) was removed; the app has no models, views or URLs. |
| `apps/planejamento/` | The "Planejamento" page: total spent per year and per trip, for the trips in planning (no models). `totais.py` computes the total of a trip for the other screens. |
| `servicos/` | Business rules in pure Python (money, conversion, splitting, trip comparison, history totals). No HTTP. |
| `servicos/integracoes/` | External APIs behind an interface. `cotacao.py` defines the exchange-rate interface (`ProvedorDeCotacao`) and its result and error; `frankfurter.py` is the client for `api.frankfurter.dev` (standard library, https only, no key). |
| `servicos/cotacao.py` | Rate suggestion rule: validates the currency, picks the expense date's rate or the latest one, and asks the provider (RN-08). |
| `apps/viagens/cotacao.py` | Shared by the expense and foreign-currency purchase forms: the "Sugerir cotação" button fills the rate and shows the result; `provedor_de_cotacao()` is what tests replace. |
| `servicos/despesas.py` | Expense rules: BRL conversion with the stored rate, allowed payment methods by currency (RN-13), foreign-currency purchase rules (RN-32, RN-33), consolidation by type and currency with the running-balance statement (RN-34), withdrawal of the leftover currency (RN-43), the group average and the proportional allocation of the BRL value (RN-44) and totals. |
| `servicos/planejamento.py` | Planning and history rules: trip total, totals per end-date year (RN-06, RN-23), totals per category (RN-35) and totals per category and situation for the trip page (RN-45). |
| `servicos/moeda.py` | Converts amounts to BRL, rounds money in one place and holds the currency list of the expense form (RN-36). |
| `servicos/classificacao.py` | Classifies a trip as national or international from its destinations (RN-02). |
| `servicos/viagens.py` | Trip rules: grouping by state and year, date validation, who can be deleted, itinerary grouping and position, the completion blocks (RN-03, RN-06, RN-18, RN-23, RN-27, RN-43). |
| `servicos/importacao_antiga.py` | Mapping rules (trip status, destinations, exchange rate) for the old database import. |
| `apps/viagens/management/commands/importar_banco_antigo.py` | One-time import: reads an old `db.sqlite3` read-only and writes the new models in one transaction. |
| `tests/` | Automated tests. |
The `__init__.py` files only mark these folders as Python packages.

## Documentation

| File | Why it exists |
|---|---|
| `docs/especificacao.md` | What the app must do (in pt-BR): scope, access, currency, glossary, business rules (RN-xx), open decisions and screen requirements (RF-xx). |
| `docs/roadmap.md` | Step-by-step plan for building the app, one phase per chat. |
| `docs/telas-do-app.md` | Screen-by-screen design notes (in pt-BR): what each screen shows, its actions and its open points. |
| `docs/mockups/` | Static HTML mockups of the screens, one file per screen, used as visual reference. |
| `docs/project-files.md` | This file. |

## Quality

| File | Why it exists |
|---|---|
| `ruff.toml` | Lint and format rules, including security (`S`) and naive-datetime (`DTZ`) checks. |
| `pytest.ini` | Tells pytest where the tests are and which Django settings to use. |
| `scripts/check_money_floats.py` | Fails when `float` is used for money in `apps/` and `servicos/` (the Decimal rule). |
| `.pre-commit-config.yaml` | Runs ruff and the float check on staged files before each commit, inside the container. Install once per clone with `pre-commit install`. |
| `.github/workflows/ci.yml` | GitHub Actions: builds the dev image and runs `make check` on every push to `main` and on pull requests. |

## Instructions for AI assistants

| File | Why it exists |
|---|---|
| `AGENTS.md` | The single project guide for any AI assistant: rules, architecture, money and database rules. |
| `.github/copilot-instructions.md` | Points GitHub Copilot to `AGENTS.md`. |
| `.github/commit-instructions.md` | Commit message rules for Copilot (same as `AGENTS.md` section 16). |
| `.github/skills/`, `.github/agents/` | The skills and agent roles for GitHub Copilot. Edit them here. |

## Editor

| File | Why it exists |
|---|---|
| `.vscode/settings.json` | Format and organize imports with ruff on save; hide cache folders. |
| `.vscode/extensions.json` | Extensions VS Code offers to install for this project. |
| `.vscode/launch.json` | Debug configurations (Django on port 8001, current pytest file). Used inside the dev container. |
| `.devcontainer/devcontainer.json` | Opens VS Code inside the `app` container, so imports, ruff and tests use the real environment. |
