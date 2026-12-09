# Development tasks. Run them inside the dev shell (`nix develop`, or direnv with .envrc).

# List the recipes
default:
    @just --list

# Install Python and frontend dependencies
setup: setup-py setup-ui

# Install Python dependencies and pre-commit hooks
setup-py:
    uv sync --extra pgsql --group dev
    uv run pre-commit install

# Install frontend dependencies
setup-ui:
    cd frontend && pnpm install

# Install e2e test dependencies (browsers come from `nix develop .#e2e`)
setup-e2e:
    cd tests/e2e && pnpm install

# Run code generators (TypeScript types, schema exports, test helpers)
generate:
    uv run python dev/code-generation/main.py
    just py-format

# Regenerate the OpenSpec skills in .agents/skills with the committed workflows
openspec-update:
    #!/usr/bin/env bash
    set -euo pipefail
    # A throwaway home keeps your global OpenSpec profile and skills out of the run
    home="$(mktemp -d)"
    trap 'rm -rf "$home"' EXIT
    mkdir -p "$home/.config/openspec"
    echo '{"profile": "custom", "workflows": ["propose", "explore", "apply", "update", "sync", "archive"]}' \
      > "$home/.config/openspec/config.json"
    # Unset the variables that point OpenSpec or its agents at a folder outside that home.
    # The list matches OpenSpec 2.2.0; recheck it whenever flake.lock bumps openspec.
    elsewhere=(USERPROFILE APPDATA FLATPAK_XDG_CONFIG_HOME CODEX_HOME CLAUDE_CONFIG_DIR VIBE_HOME HERMES_HOME
      AUTOHAND_HOME GROK_HOME SARVAM_HOME REASONIX_HOME)
    unset "${elsewhere[@]}"
    HOME="$home" XDG_CONFIG_HOME="$home/.config" XDG_DATA_HOME="$home/.local/share" XDG_STATE_HOME="$home/.local/state" \
      OPENSPEC_TELEMETRY=0 OPEN_SPEC_INTERACTIVE=0 openspec update

# Start Postgres and Mailpit (data in dev/data/postgres)
services:
    process-compose up

# Delete all local dev data (dev/data)
clean:
    rm -rf ./dev/data/recipes/ ./dev/data/users/ ./dev/data/postgres/
    rm -f ./dev/data/spork*.db ./dev/data/spork*.db-shm ./dev/data/spork*.db-wal ./dev/data/spork.log ./dev/data/.secret

# Run the documentation server
docs:
    cd docs && uv run zensical serve

# Run the backend server
py:
    uv run python spork/app.py

# Run the backend server against the `just services` Postgres
py-postgres:
    DB_ENGINE=postgres POSTGRES_USER=spork POSTGRES_PASSWORD=spork POSTGRES_SERVER=localhost \
    POSTGRES_PORT=5432 POSTGRES_DB=spork uv run python spork/app.py

# Run Python tests in parallel; each test file runs in order on one worker
py-test *args:
    uv run pytest -n auto --dist loadfile {{ args }}

# Format Python code
py-format:
    uv run ruff format .

# Lint Python code
py-lint:
    uv run ruff check .

# Type check Python code
py-mypy:
    uv run mypy spork

# Run the authz and XSS semgrep rules in .semgrep and their tests
py-semgrep:
    semgrep scan --test --metrics off --config .semgrep/authz.yml .semgrep/authz.py
    semgrep scan --test --metrics off --config .semgrep/xss.yml .semgrep/xss.py
    semgrep scan --error --metrics off --config .semgrep spork

# Run all Python formatters, linters, type checks, and tests
py-check: py-format py-lint py-semgrep py-mypy py-test

# Run Python tests with coverage and write the HTML report to htmlcov/
py-coverage:
    uv run pytest
    uv run coverage report -m
    uv run coveragepy-lcov
    uv run coverage html
    @echo "Report: htmlcov/index.html"

# Generate a database migration, e.g. just py-migrate "add new column"
py-migrate message:
    uv run alembic --config spork/alembic/alembic.ini revision --autogenerate -m "{{ message }}"
    just py-format

# Build the Python sdist and wheel plus pinned requirements files in dist/
py-package: py-package-build
    #!/usr/bin/env bash
    set -euo pipefail
    version=$(python3 -c "import tomllib; print(tomllib.load(open('pyproject.toml', 'rb'))['project']['version'])")
    uv export --no-dev --no-editable --no-emit-project --extra pgsql --format requirements-txt --output-file dist/dependencies.txt
    cp dist/dependencies.txt dist/requirements.txt
    # Include spork in the requirements, hashing the package that was just built to ensure it's the one installed
    hash() { echo "--hash=sha256:$(python3 -c 'import hashlib, sys; print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest())' "$1")"; }
    {
      echo "spork[pgsql]==$version \\"
      echo "    $(hash "dist/spork-$version-py3-none-any.whl") \\"
      echo "    $(hash "dist/spork-$version.tar.gz")"
    } >> dist/requirements.txt

# CI builds the frontend in an earlier step and sets SKIP_PACKAGE_DEPS=true
[private]
py-package-build:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ "${SKIP_PACKAGE_DEPS:-false}" != "true" ]; then
      just setup-py ui-generate
      rm -rf spork/frontend
      cp -a frontend/dist spork/frontend
    fi
    uv build --out-dir dist

# Run the frontend dev server
ui:
    cd frontend && pnpm run dev --no-fork

# Build the frontend in frontend/dist
ui-build:
    cd frontend && pnpm build

# Generate a static frontend in frontend/dist
ui-generate: setup-ui
    cd frontend && pnpm generate

# Lint the frontend
ui-lint:
    cd frontend && pnpm lint --max-warnings=0

# Run the frontend tests
ui-test:
    cd frontend && pnpm test:ci

# Run all frontend checks
ui-check: ui-lint ui-test

# Build the Docker image from the Python package in dist/
docker-build: py-package
    docker build --tag spork:dev --file docker/Dockerfile --build-arg COMMIT="$(git rev-parse HEAD)" --build-context packages=dist .

# Build and run the production Docker image locally
docker-prod:
    cd docker && docker compose -f docker-compose.yml -p spork up -d --build

# Run the full e2e suite: build and start the server, test, and stop the server
e2e:
    #!/usr/bin/env bash
    set -euo pipefail
    just e2e-start-server
    trap 'just e2e-stop-server' EXIT
    just e2e-test

# Build the e2e Docker image
e2e-build-image: py-package
    docker build --tag spork:e2e --file docker/Dockerfile --build-context packages=dist .

# Build the image and start the e2e containers
e2e-start-server: e2e-build-image
    cd tests/e2e/docker && docker compose up -d --wait

# Stop the e2e containers
e2e-stop-server:
    cd tests/e2e/docker && docker compose down --volumes

# Run the e2e tests with the Playwright browsers from the e2e dev shell
e2e-test *args: setup-e2e
    cd tests/e2e && PLAYWRIGHT_HTML_OPEN=never nix develop ..#e2e --command pnpm playwright test {{ args }}
