# Code Golf Contest Platform — Architecture (Prototype)

## Goals
- Timed contests (1–2 hours) with **3–5 problems**.
- Scoring/leaderboard:
  1. **Problems solved** (desc)
  2. **Total bytes** across solved problems (asc)
- **Byte count is UTF‑8 encoded length** of submitted source code.
- Real execution (no faking) inside **Docker sandbox**:
  - **No network**
  - **2s per test**
  - **256MB memory**

## High-level components
- **Frontend** (`frontend/`): Vite + React + Tailwind + Monaco Editor
  - REST for CRUD + submissions
  - WebSocket for leaderboard + timer sync
- **Backend** (`backend/`): FastAPI + SQLModel (SQLite for prototype)
  - JWT auth
  - Admin problem/contest management
  - Submission + judging via Docker runner
  - WebSocket hub (per contest)
- **Sandbox runner images** (`backend/sandbox/`):
  - Minimal images per language (Python/Node/GCC)
  - Runs user code against tests with resource limits and no network

## Data model (SQLite; easily portable to Postgres)
### Users
- `id` (uuid)
- `username` (unique)
- `password_hash`
- `is_admin` (bool)
- `created_at`

### Problems
- `id` (uuid)
- `title`
- `description_md`
- `sample_input`
- `sample_output`
- `created_at`
- `updated_at`

### TestCases
- `id` (uuid)
- `problem_id` (fk)
- `input_data` (text)
- `expected_output` (text)
- `is_hidden` (bool)
- `created_at`

### Contests
- `id` (uuid)
- `name`
- `join_code` (unique, short)
- `duration_seconds`
- `starts_at` (nullable; set when admin starts contest)
- `created_by` (fk user)
- `created_at`

### ContestProblems (many-to-many)
- `contest_id` (fk)
- `problem_id` (fk)
- `order_index` (int)

### ContestParticipants
- `contest_id` (fk)
- `user_id` (fk)
- `joined_at`

### Submissions
- `id` (uuid)
- `contest_id` (fk)
- `problem_id` (fk)
- `user_id` (fk)
- `language` (enum: python/js/c)
- `source_code` (text)
- `byte_count` (int; utf-8)
- `status` (queued/running/accepted/wrong_answer/runtime_error/time_limit/compile_error)
- `stdout` (text)
- `stderr` (text)
- `created_at`

## Judging model
- Treat problems as **stdin → stdout** tasks.
- For each hidden test case:
  - Run submission in sandbox container
  - Provide test input via stdin
  - Capture stdout/stderr
  - Normalize output by trimming trailing whitespace lines and comparing to expected (prototype rule).
- Submission result:
  - Accepted only if all hidden tests pass.
  - Store last run output and error for debugging (prototype).

## Leaderboard computation (server-authoritative)
For a contest:
- Per user, per problem pick the **best accepted submission** = minimal `byte_count`.
- `solved = count(best_per_problem)`
- `total_bytes = sum(best_per_problem.byte_count)`
- Sort by:
  1. `solved` desc
  2. `total_bytes` asc
  3. `username` asc (tie-break)

Language-specific leaderboard is the same but filtered by `language`.

## REST API (v1)
### Auth
- `POST /api/auth/signup` -> JWT
- `POST /api/auth/login` -> JWT
- `GET /api/me` -> current user

### Problems (admin)
- `GET /api/admin/problems`
- `POST /api/admin/problems`
- `PUT /api/admin/problems/{problem_id}`
- `DELETE /api/admin/problems/{problem_id}`
- `POST /api/admin/problems/{problem_id}/tests` (add test case)
- `DELETE /api/admin/tests/{test_id}`

### Contests
- `POST /api/admin/contests` (create with selected problems, duration)
- `POST /api/admin/contests/{contest_id}/start` (sets starts_at)
- `GET /api/contests/by-code/{join_code}`
- `POST /api/contests/{contest_id}/join`
- `GET /api/contests/{contest_id}` (metadata + problems list)

### Submissions
- `POST /api/contests/{contest_id}/problems/{problem_id}/run` (runs against sample tests only)
- `POST /api/contests/{contest_id}/problems/{problem_id}/submit` (runs hidden tests; stores submission)
- `GET /api/contests/{contest_id}/my-submissions?problem_id=...`

### Leaderboard
- `GET /api/contests/{contest_id}/leaderboard` (overall)
- `GET /api/contests/{contest_id}/leaderboard?language=python` (filtered)

## WebSocket
Single WS endpoint:
- `GET /ws` with query `token=...&contest_id=...`

Server emits:
- `timer`:
  - `{ type: "timer", server_now_ms, starts_at_ms, ends_at_ms }`
- `leaderboard`:
  - `{ type: "leaderboard", contest_id, language: null|"python"|"js"|"c", rows: [...] }`

Client emits:
- `{ type: "ping" }` (optional)

Broadcast cadence:
- On accepted submission -> push updated leaderboard immediately.
- Timer sync -> push every 5s (prototype).

## Sandbox (Docker)
We run code in Docker with:
- `--network none`
- memory limit `--memory 256m --pids-limit 128`
- CPU limit `--cpus 1`
- Hard timeout at 2s per test (host-level kill)

Implementation detail:
- Backend uses Docker Engine (local) and the Python docker SDK.
- Each run:
  - Create temp workdir with `main.py` / `main.js` / `main.c`
  - Container compiles if needed (C), then runs program reading stdin
  - Capture stdout/stderr and exit code

