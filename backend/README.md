## Backend (FastAPI)

### Prereqs
- Python 3.11+
- Docker Desktop (required for sandbox execution)

### Setup
1. Create env file:
   - Copy `.env.example` to `.env`
   - You already changed `APP_SECRET_KEY` (good). Keep `APP_DATABASE_URL` as-is for SQLite.

2. Start with Docker Compose (recommended):

```bash
docker compose --profile build build
docker compose up --build backend
```

Backend will run at `http://localhost:8000`.

### Seeded credentials
- Admin: `admin` / `admin`

### Notes (Windows / Docker Desktop)
- The sandbox uses the local Docker engine. Make sure Docker Desktop is running.

