set dotenv-load
# PowerShell blocks npm's script on a default Windows install, so use cmd.
set windows-shell := ["cmd.exe", "/c"]

# List the commands
default:
    @just --list

# Install everything the project needs
setup: setup-backend setup-frontend

# Start the app at http://127.0.0.1:5173
[parallel]
dev: dev-backend dev-frontend

# Run every check that CI runs
check: check-backend check-frontend

# Fix formatting and simple lint problems
[working-directory: 'backend']
format: format-frontend
    uv run ruff check --fix
    uv run ruff format

# Update the frontend's API types after changing the backend's API
types: export-openapi
    cd frontend && npm run types

[private]
[working-directory: 'backend']
export-openapi:
    uv run python -m tools.export_openapi

# Build the Windows app in dist/Sample Library. Needs Windows and Rust.
[windows]
package: package-backend
    cd frontend && npm run build
    cd frontend/src-tauri && cargo build --release --locked
    if exist "dist\Sample Library" rmdir /s /q "dist\Sample Library"
    mkdir "dist\Sample Library"
    move backend\dist\sample-library-backend "dist\Sample Library\backend"
    copy frontend\src-tauri\target\release\sample-library.exe "dist\Sample Library\Sample Library.exe"

[private]
[working-directory: 'backend']
package-backend:
    uv run --group package pyinstaller --noconfirm --paths . --name sample-library-backend --add-data app/db/migrations:app/db/migrations app/desktop.py

[working-directory: 'backend']
setup-backend:
    uv sync --locked

[working-directory: 'frontend']
setup-frontend:
    npm ci

[private]
[working-directory: 'backend']
dev-backend:
    uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

[private]
[working-directory: 'frontend']
dev-frontend:
    npm run dev

[working-directory: 'backend']
check-backend:
    uv run ruff check
    uv run ruff format --check
    uv run mypy
    uv run pytest --cov=app --cov-report=term-missing

[working-directory: 'frontend']
check-frontend:
    npm run lint
    npm run format:check
    npm run types:check
    npm run typecheck
    npm test
    npm run build

[private]
[working-directory: 'frontend']
format-frontend:
    npm run format
