const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, options);
  } catch {
    throw new Error(`Cannot reach the API at ${API_BASE}. Start FastAPI and check the API URL.`);
  }

  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json")
    ? await response.json()
    : await response.text();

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
