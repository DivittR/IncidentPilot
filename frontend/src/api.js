const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
const ACCESS_STORAGE_KEY = "incidentpilot_demo_access_code";

let accessRequiredPromise;

async function isAccessRequired() {
  if (!accessRequiredPromise) {
    accessRequiredPromise = fetch(`${API_BASE}/auth/status`)
      .then(async (response) => {
        if (!response.ok) throw new Error("Could not check demo access configuration.");
        const result = await response.json();
        return Boolean(result.required);
      })
      .catch((error) => {
        accessRequiredPromise = undefined;
        throw error;
      });
  }
  return accessRequiredPromise;
}

async function getAccessCode() {
  if (!(await isAccessRequired())) return "";

  let accessCode = sessionStorage.getItem(ACCESS_STORAGE_KEY);
  if (!accessCode) {
    accessCode = window.prompt(
      "IncidentPilot is access-protected. Enter the demo access code supplied by the project owner:"
    );
    if (!accessCode || !accessCode.trim()) {
      throw new Error("A demo access code is required to use IncidentPilot.");
    }
    accessCode = accessCode.trim();
    sessionStorage.setItem(ACCESS_STORAGE_KEY, accessCode);
  }
  return accessCode;
}

async function request(path, options = {}) {
  const headers = new Headers(options.headers || {});

  if (path !== "/health" && path !== "/auth/status") {
    const accessCode = await getAccessCode();
    if (accessCode) headers.set("Authorization", `Bearer ${accessCode}`);
  }

  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  } catch {
    throw new Error(`Cannot reach the API at ${API_BASE}. Check the API URL and service status.`);
  }

  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json")
    ? await response.json()
    : await response.text();

  if (response.status === 401) {
    sessionStorage.removeItem(ACCESS_STORAGE_KEY);
  }

  if (!response.ok) {
    const detail = typeof data === "object" && data !== null
      ? data.detail || data.message || JSON.stringify(data)
      : data;
    throw new Error(`${response.status}: ${detail || response.statusText}`);
  }
  return data;
}

export function checkHealth() {
  return request("/health");
}

export function getIncidents() {
  return request("/incidents?limit=100");
}

export function getIncident(incidentId) {
  return request(`/incidents/${encodeURIComponent(incidentId)}`);
}

export function uploadLogs(file, logType) {
  const form = new FormData();
  form.append("file", file);
  return request(`/logs/upload?log_type=${encodeURIComponent(logType)}`, {
    method: "POST",
    body: form,
  });
}

export function investigateIncident(incidentId) {
  return request(`/incidents/${encodeURIComponent(incidentId)}/investigate`, {
    method: "POST",
  });
}
