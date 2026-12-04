# Rajamehar Online – ISP Management Platform

Spec: [`docs/PRD.md`](docs/PRD.md) (source PRD, Bengali). Phase 0 scaffold per PRD §9.1.

- `backend/` Django + DRF modular monolith (apps per PRD §10.2, `integrations/` for vendor adapters)
- `frontend/` React (Vite) + TypeScript + Tailwind
- `mobile/` React Native (Phase 2)

## Run
```
cp .env.example .env   # set secrets
docker compose up --build
docker compose exec api python manage.py migrate
```
Health: `GET /health/` · API docs: `/api/docs/` · Checks: `pytest`, `ruff`, `black`, `npm run lint`.
