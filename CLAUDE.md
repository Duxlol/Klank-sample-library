# Sample Library

Local desktop sample library for Windows and FL Studio. Python + FastAPI backend, React frontend, SQLite, and later a Tauri shell.

Read [the master plan](open_source_sample_library_master_plan.md) and [docs/decisions.md](docs/decisions.md) before any work.

## Commands

- `just setup`: install the locked dependencies
- `just dev`: run the backend and frontend together at http://127.0.0.1:5173
- `just check`: run every check that CI runs. Do this before opening a PR.
- `just format`: fix formatting and simple lint problems

## Workflow

- Do only the task that was named or approved. List other useful work under "Follow-ups" in the PR.
- Show a short plan and wait for approval before coding. One approval can cover a whole phase.
- One task, one branch, one PR of under about 400 changed lines, not counting lockfiles. Then stop. Never merge.
- Branch from `dev` and open task PRs into `dev`, never into `main`. At the end of a phase, after the owner has tried the app, open one PR from `dev` into `main`.
- Ask before changing the database schema, a public API, a dependency or anything about licensing.
- Report what was not run or does not work.

## Code

- Write direct code. Add an abstraction only when a second real use exists.
- Comments explain why, not what. No dead code or placeholders.
- Test behavior, including failures. Never weaken a test to make CI pass.
- Catch only errors you can handle. One corrupt file must not stop a batch.
- Each new dependency needs a reason and its license in the PR.

## Safety

- Never modify, move or delete the user's original audio.
- Pass `ffmpeg` arguments as a list, never as a shell string.
- Bind the API to `127.0.0.1` only, and guard file paths against traversal.
- Keep secrets in `.env`, and never log them.
- Everything must be free. Ask before adding anything that costs money.

## Licensing

- Online sounds: only CC0, public domain and CC BY. Record the author, source and license at import.
- No Essentia (AGPL, non-commercial models) and no bulk use of the Freesound API without approval.
