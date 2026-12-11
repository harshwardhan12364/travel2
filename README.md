# Wayfinder — Personalized AI Travel Planner

Wayfinder is a React and FastAPI application for creating AI-assisted travel itineraries, saving trips, tracking expenses, checking current weather, and exporting trip plans as PDFs.

## Problem and objectives

Travel planning often means gathering destination ideas, schedules, costs, and weather from separate sources. Wayfinder brings those planning steps together and lets a signed-in traveler save a plan and manage its budget.

Project objectives:

- Generate a day-by-day draft itinerary from travel preferences.
- Keep trip and budget data associated with the authenticated Supabase user.
- Allow travelers to view, update the status of, and delete their trips.
- Provide current weather and a downloadable PDF for a saved trip.

## Features

- Supabase email signup, login, session persistence, protected pages, and logout.
- Groq itinerary generation with schema and schedule validation, one correction retry for invalid output, and a 60-day maximum to stay within provider output limits.
- Trip creation, listing, status updates, and deletion.
- Expense tracking and trip budget updates.
- OpenWeather current conditions.
- PDF itinerary export.
- Responsive layouts and basic English/Hindi/Marathi itinerary-language selection.

Profile editing, password reset, activity editing, saved-destination persistence, maps, collaboration, and full UI translation are not implemented.

## Technology and architecture

- Frontend: React, Vite, React Router, Axios, Supabase JavaScript client.
- Backend: FastAPI, Pydantic, Uvicorn, Supabase Python client.
- Providers: Supabase Auth/PostgREST, Groq, OpenWeather.
- PDF: ReportLab.

The browser uses only the Supabase publishable/anon key. FastAPI verifies the user's Supabase access token and sends that token with database requests so Supabase RLS applies. Groq, OpenWeather, and Supabase service-role credentials belong only in the backend environment.

## Project structure

```text
backend/
  app/
    api/routes/       FastAPI endpoints
    core/             Settings, authentication, Supabase client
    schemas/          Request and response models
    services/         Groq and weather integrations
  tests/              Backend tests
frontend/
  src/                React application and API clients
supabase/
  migrations/         SQL files; see the database warning below
docs/
  checklist.md        Audit and feature status
```

## Prerequisites

- Node.js and npm.
- Python 3.11 or newer.
- A Supabase project with email authentication enabled.
- A Groq API key for itinerary generation.
- An OpenWeather API key for weather lookup.

## Configuration

Copy the root `.env.example` to `backend/.env`, then fill in the backend values locally. The backend loads `backend/.env` regardless of the current working directory. Create `frontend/.env.local` with only:

```dotenv
VITE_SUPABASE_URL=
VITE_SUPABASE_ANON_KEY=
VITE_API_URL=http://localhost:8000
```

Never put the Supabase service-role key, Groq key, or OpenWeather key in a `VITE_` variable. Do not commit `.env` or `.env.local`; `.gitignore` excludes these files. `.env.example` is a placeholder template.

Configure Supabase Auth's site URL and redirect URLs for the local frontend origin you use, such as `http://localhost:5173`.
Use that same origin consistently for sign-up, login, and later visits. `localhost` and `127.0.0.1` are different browser origins and do not share Supabase's saved session.

For a local/demo project where users should not need access to an inbox, open Supabase Dashboard → **Authentication → Providers → Email** and disable **Confirm email**. This setting is currently disabled for the configured project. Signup accepts an unused, syntactically valid email address without inbox verification; it does not allow invalid email strings or logging in without first creating an account. Re-enable email confirmation for public production use.

## Database compatibility warning

The configured Supabase project was checked using read-only zero-row REST requests. Its exposed public tables are `profiles`, `trips`, `itinerary_days`, `activities`, `budget_items`, `saved_destinations`, and `trip_members`; the `expenses` table is not exposed. The backend now maps trips to `user_id`, `start_date`, `end_date`, and `budget`; itinerary records to `itinerary_days` and `activities`; and expense tracking to `budget_items`.

**Do not apply `202612100001_initial_schema.sql`, `202612100002_trip_storage_and_expenses_rls.sql`, or `202612100003_restrict_trip_sharing_read_policy.sql` to this existing database.** These local migrations target a different schema (`owner_id`, `expenses`, and JSONB `trips.itinerary`) and have not been reconciled with production migration history. No migration was applied during this audit. RLS policy behavior still needs verification with an authenticated test account.

For a fresh Supabase project, this repository does not yet include a verified migration set matching the seven-table schema. Obtain/maintain that schema separately before setting up a new database; do not infer it from the incompatible migration files.

## Install and run

Frontend, in one terminal:

```powershell
cd frontend
npm install
npm run dev -- --host localhost
```

Backend, in another terminal:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

FastAPI documentation is available at `http://127.0.0.1:8000/docs`.

## Tests and build

```powershell
cd backend
python -m pytest -q

cd ..\frontend
npm run lint
npm run build
```

The automated backend route tests use a mock Supabase client; they do not prove that authenticated production writes succeed. An authenticated signup-to-PDF journey must be tested with a dedicated test account and the configured services.

## Screenshots

Screenshots can be added here after capturing the landing page, dashboard, trip plan, and budget screens.

## Known limitations

- Production Auth and database writes were not exercised because no authenticated test account/session was available.
- The database's RLS policies and migration history were not inspected with privileged credentials.
- Starting location is used when generating a plan but is not stored in the configured trip table.
- Password reset, profile management, saved destinations, map rendering, collaboration, trip editing, activity editing, and full interface translations are not implemented.
- The frontend production bundle emits a non-blocking chunk-size advisory.
- In VS Code, select `backend/.venv/Scripts/python.exe` as the Python interpreter; the currently selected global interpreter can make Pylance report installed backend imports as missing.
- The frontend CLI dependency added for Supabase tooling could not be launched in this Windows environment (`spawn UNKNOWN`); no Supabase CLI operation or migration was run.
