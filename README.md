# Travelia - Personalized AI Travel Itinerary Planner

A React + FastAPI full-stack college major project with Supabase-ready persistence, Groq AI integration, destination discovery, itinerary fallback mode, optimization, PDF export and a responsive premium UI.

## Windows setup

### Frontend
```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```
Open http://127.0.0.1:5173.

### Backend
```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload
```
Open http://localhost:8000/docs.

## External services
Copy `backend\.env.example` to `backend\.env` and configure Groq and Supabase credentials. Copy `frontend\.env.example` to `frontend\.env` and set `VITE_SUPABASE_URL` plus `VITE_SUPABASE_PUBLISHABLE_KEY` to enable real Supabase authentication. Restart Vite after changing frontend environment variables. The frontend must only use the project's public publishable key—never put a service-role or secret key in frontend code or commit real credentials. The client also accepts the legacy `VITE_SUPABASE_ANON_KEY` for existing local setups.
If `GROQ_API_KEY` is absent, the API returns clearly identified sample recommendations and estimates.
The planner calculates itinerary length inclusively from departure and return dates (1-60 days); fallback recommendations vary by destination and clearly label their costs as estimates.
Without Supabase browser credentials, sign-in offers a clearly marked local preview profile; it does not authenticate a real account or persist private account data. The trip-planner route is available only after signing in or choosing this local preview profile.

## Checks
```powershell
cd frontend
npm test
npm run lint
npm run build
cd ..\backend
venv\Scripts\python.exe -m pytest -q
```

## Supabase authentication setup
1. Create a project at [supabase.com/dashboard](https://supabase.com/dashboard), or open your existing project.
2. In the project dashboard, copy the **Project URL** from **Project Settings → API** and the public **Publishable key** (usually starts with `sb_publishable_`) from **Project Settings → API Keys**. Do not copy the `service_role` or secret key.
3. In `frontend\.env`, replace the placeholders:
   ```dotenv
   VITE_SUPABASE_URL=https://YOUR_PROJECT_ID.supabase.co
   VITE_SUPABASE_PUBLISHABLE_KEY=YOUR_SUPABASE_PUBLISHABLE_KEY
   ```
4. In the dashboard, open **Authentication → Providers → Email** and enable email/password sign-in. Choose whether new users must verify their email. When verification is enabled, configure email delivery for production; Supabase's default email service is intended for limited testing.
5. In **Authentication → URL Configuration**, set the Site URL to your local app URL and add these Redirect URLs (signup returns to the origin; password recovery returns to `/reset-password`):
   - `http://localhost:5173`
   - `http://127.0.0.1:5173`
   - `http://localhost:5173/reset-password`
   - `http://127.0.0.1:5173/reset-password`
   Add your deployed app's `/reset-password` URL there when deploying.
6. Save the settings, restart Vite (`npm run dev` from `frontend`), and test registration, verification email, sign-in, sign-out, and password recovery.

The app stores the signup name in Supabase Auth user metadata (`full_name`); a separate profile table is not needed for authentication. The existing SQL migration supplies database tables and RLS policies for application data. This client-side planner gate is not a substitute for server-side authorization if private APIs or user-owned data are added.
