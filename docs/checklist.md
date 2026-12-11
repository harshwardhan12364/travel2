# Project audit and test status

Status reflects checks actually completed during this audit. A mocked API test is not evidence of a successful production database write.

## Feature checklist

| Feature | Status | Evidence / limitation |
|---|---|---|
| Landing page and public navigation | PASS | Rendered in browser; search routed to the protected planning flow. |
| Responsive landing layout | PASS | No horizontal overflow at 375×812 or 1280×800. |
| Registration and login screens | PASS | Both forms rendered and their links navigated correctly. |
| Supabase email-confirmation setting | PASS | Confirm email is disabled in the configured project; live Auth settings endpoint verified the change. |
| Supabase signup, login, and logout | NOT RUN | No test account/session was supplied, so credential-based Auth and the complete user flow were not submitted. |
| Protected-route redirect | PASS | Anonymous request to a protected page redirected to login. Successful post-login destination restoration was not tested with an account. |
| Profile creation, retrieval, and editing | NOT IMPLEMENTED | No profile screen or profile API is present. Signup only sends user metadata. |
| Trips API create/list/read/update/delete | PASS | Backend route tests passed with a schema-shaped fake Supabase client; live writes were not attempted. |
| Itinerary persistence and retrieval | PASS | Automated test covered normalized day/activity rows and reconstruction; production RLS/write permissions remain unverified. |
| Budget and expense operations | PASS | Automated route test covered budget-item creation/list/deletion and trip budget update. Production writes remain unverified. |
| PDF export | PASS | Route test returned a valid PDF from saved mock records. Production export requires a real saved trip. |
| Groq generation | PASS | One live provider request returned a schema-valid itinerary with one day and five activities. |
| Itinerary date/cost validation | PASS | Tests cover derived totals only from complete daily estimates, requested dates, and overlapping scheduled activities. |
| OpenWeather integration | PASS | One live provider request returned a valid response. |
| CORS for localhost and 127.0.0.1 | PASS | Both preflight requests allowed the matching origin and Authorization header. |
| Trip/activity editing | NOT IMPLEMENTED | Only trip status and budget updates are exposed; there is no activity-edit UI/API. |
| Saved destinations | NOT IMPLEMENTED | The explore cards are static; no saved-destination operations are wired. |
| Map rendering / route optimization | NOT IMPLEMENTED | No map component or route optimizer is used by the app. |
| Collaboration / trip members | NOT IMPLEMENTED | No collaboration UI/API is wired. |
| Full English/Hindi/Marathi interface translation | NOT IMPLEMENTED | Language selection is passed to itinerary generation; the interface text is not translated. |
| Frontend lint and production build | PASS | `npm run lint` passed; `npm run build` passed with a non-blocking large-chunk advisory. |
| Backend automated tests | PASS | 12 passed; two dependency deprecation warnings remain. |
| Backend startup, health, and Swagger | PASS | Uvicorn started; health returned 200; Swagger showed the registered routes. |
| Live database-backed signup-to-PDF journey | BLOCKED | Requires an authenticated test account and verified RLS permissions. No production rows were read or written. |
| GitHub submission / tracked-secret verification | BLOCKED | The workspace is not a Git repository; tracked files, branches, and remotes cannot be verified. No push was attempted. |

## Supabase schema observation

Read-only zero-row REST checks found exposed endpoints for `profiles`, `trips`, `itinerary_days`, `activities`, `budget_items`, `saved_destinations`, and `trip_members`; `expenses` was not exposed. Confirmed fields used by the backend include:

- `trips`: `user_id`, `start_date`, `end_date`, `budget`, `currency`.
- `itinerary_days`: `trip_id`, `day_number`, `day_date`, `notes`.
- `activities`: `day_id`, `activity_name`, `location`, `description`, `category`, `estimated_cost`, `start_time`.
- `budget_items`: `trip_id`, `category`, `description`, `amount`, `expense_date`, `currency`.

The backend was aligned to these names and now filters trip operations by the verified user's `user_id`. The existing local migrations target a different schema and must not be applied to this database. RLS is reported enabled by the project owner, but individual policies and authenticated writes could not be verified with the available anon key.

## Security and dependencies

- Root `.env`, `backend/.env`, and `frontend/.env.local` are present; values were not printed.
- `.gitignore` excludes environment files, virtual environments, `node_modules`, generated build files, and caches; `.env.example` contains placeholders for credentials.
- No service-role/Groq/OpenWeather credential literals were found in frontend source.
- Root, backend, and frontend Supabase URLs match. The configured keys differ in format but each returned HTTP 200 from the Supabase Auth settings endpoint.
- Removed unused `i18next` and `react-i18next` packages after npm audit identified a moderate `i18next` advisory. The follow-up audit reported zero vulnerabilities.
- `pip check` reported no broken requirements.
- A remote Unsplash image request was blocked by the browser environment; no JavaScript page errors were observed.

## Remaining before submission

1. Use a dedicated test account to verify signup/login/logout and the complete authenticated trip → budget → PDF flow.
2. Verify production RLS policies permit only the intended owner operations on `trips`, `itinerary_days`, `activities`, and `budget_items`.
3. Keep the existing production database schema; do not run the local `202612100001`–`202612100003` migrations against it.
4. Initialize or open the intended Git repository, verify ignored secret files are not tracked, then review the staged file list before committing. Do not push without explicit approval.
