# IncidentPilot — Phase 7 React Dashboard

This package adds a compact React/Vite dashboard and two read endpoints for listing and inspecting incidents. It reuses the existing FastAPI upload and AI investigation endpoints.

## Files in this package

- `app/main.py` — adds CORS for the local Vite dev/preview origins.
- `app/routes/incidents.py` — adds `GET /incidents` and `GET /incidents/{incident_id}`; preserves the existing search and investigation routes.
- `frontend/` — React dashboard, API client, styling, and a small demo log.

No Python dependency changes are required.

## Start the backend

From the repository root, activate the existing environment and start FastAPI:

```bash
source .venv/Scripts/activate
uvicorn app.main:app --reload
```

The API should be available at `http://127.0.0.1:8000`.

## Start the React dashboard

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

Optional: copy `frontend/.env.example` to `frontend/.env` and change `VITE_API_BASE_URL` if the API runs somewhere other than `http://127.0.0.1:8000`. Restart Vite after changing the environment file.

## Reviewer demo flow

1. In the dashboard, use **Download sample log** or select `frontend/public/sample-payment-errors.log` from the project directory.
2. Keep **Application** selected and click **Analyze logs**.
3. The dashboard uploads the file to `POST /logs/upload`, then refreshes `GET /incidents`.
4. Select the new checkout incident from the list. Its time range, error count, and linked example logs appear.
5. Click **Investigate with AI**. The dashboard calls `POST /incidents/{incident_id}/investigate`.
6. Review the summary, possible causes, recommended checks, log/runbook evidence references, retrieval information, tool execution trace, and limitations.

The sample contains three matching ERROR records so it should create one incident. Re-uploading it creates another set of records and a new incident ID; this prototype does not deduplicate uploads.

## API additions

### `GET /incidents?limit=100`

Returns `{ "count": number, "incidents": [...] }`. Each item contains incident facts and up to five linked log examples.

### `GET /incidents/{incident_id}`

Returns one incident with up to 50 linked log examples. Returns HTTP 404 for an unknown ID.

The existing routes remain:

- `POST /logs/upload?log_type=application|apache`
- `POST /incidents/{incident_id}/investigate`
- `GET /health`

## Quick validation

- [ ] FastAPI starts without import errors.
- [ ] `GET http://127.0.0.1:8000/incidents` returns JSON.
- [ ] Vite starts and the API badge shows connected.
- [ ] Uploading the sample creates one incident and refreshes the list.
- [ ] Selecting it shows three linked example logs.
- [ ] AI investigation renders the report and evidence, including `tool_execution` when the report is complete.
- [ ] Empty, loading, and API error states are visible and usable.

## Notes

- CORS is limited to local Vite development and preview origins (`localhost`/`127.0.0.1`, ports 5173 and 4173). Add the deployed frontend origin explicitly before hosting the UI elsewhere.
- The dashboard does not hide limitations or evidence returned by the API.
- The API's one-megabyte upload limit and accepted `.log`/`.txt` extensions remain enforced by FastAPI.
