import { useCallback, useEffect, useMemo, useState } from "react";
import {
  checkHealth,
  getIncident,
  getIncidents,
  investigateIncident,
  uploadLogs,
} from "./api.js";

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function formatRelativeTime(value) {
  if (!value) return "Time unavailable";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  const seconds = Math.round((date.getTime() - Date.now()) / 1000);
  const absolute = Math.abs(seconds);
  const intervals = [
    { limit: 60, divisor: 1, unit: "second" },
    { limit: 3600, divisor: 60, unit: "minute" },
    { limit: 86400, divisor: 3600, unit: "hour" },
    { limit: 604800, divisor: 86400, unit: "day" },
    { limit: 2629800, divisor: 604800, unit: "week" },
    { limit: 31557600, divisor: 2629800, unit: "month" },
    { limit: Infinity, divisor: 31557600, unit: "year" },
  ];
  const interval = intervals.find((item) => absolute < item.limit) || intervals[intervals.length - 1];
  const amount = Math.max(1, Math.floor(absolute / interval.divisor));
  const phrase = `${amount} ${interval.unit}${amount === 1 ? "" : "s"}`;
  return seconds >= 0 ? `in ${phrase}` : `${phrase} ago`;
}

function BrandMark() {
  return (
    <svg className="brand-mark" viewBox="0 0 40 40" role="img" aria-label="IncidentPilot compass and signal mark">
      <rect x="1" y="1" width="38" height="38" rx="10" fill="currentColor" opacity="0.09" />
      <circle cx="20" cy="20" r="12.5" fill="none" stroke="currentColor" strokeWidth="1.6" opacity="0.75" />
      <path d="M23.8 9.6 18.5 20.5 29.2 16.8 23.8 9.6Z" fill="currentColor" />
      <path d="M8.2 23.5h6.1l2.2-3.2 3.1 6 2.7-4.1h9.5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function Severity({ value }) {
  const severity = (value || "unknown").toLowerCase();
  return <span className={`severity severity-${severity}`}>{value || "UNKNOWN"}</span>;
}

function ErrorMessage({ children }) {
  if (!children) return null;
  return <div className="alert alert-error" role="alert">{children}</div>;
}

function EmptyState({ title, description }) {
  return (
    <div className="empty-state">
      <div className="empty-mark">◎</div>
      <strong>{title}</strong>
      <p>{description}</p>
    </div>
  );
}

function EvidenceList({ evidence }) {
  if (!evidence?.length) {
    return <p className="muted small">No evidence references were returned.</p>;
  }
  return (
    <div className="evidence-list">
      {evidence.map((item) => (
        <details className="evidence-item" key={`${item.source_type}-${item.database_id}`}>
          <summary className="evidence-summary">
            <span className="evidence-summary-main">
              <span className="evidence-topline">
                <span className={`source-tag source-${item.source_type}`}>
                  {item.source_type === "runbook_chunk" ? "RUNBOOK" : "LOG"}
                </span>
                <strong>{item.reference_id}</strong>
              </span>
              <span className="evidence-title">{item.source_title}{item.section ? ` · ${item.section}` : ""}</span>
            </span>
            <span className="evidence-summary-end">
              {item.similarity_score != null && (
                <span className="score">{(item.similarity_score * 100).toFixed(1)}% match</span>
              )}
              <span className="evidence-chevron" aria-hidden="true">⌄</span>
            </span>
          </summary>
          <p>{item.excerpt}</p>
        </details>
      ))}
    </div>
  );
}

function InvestigationReport({ report }) {
  if (!report) return null;
  const complete = report.status === "investigation_complete";
  return (
    <section className="report-section" id="investigation-report" aria-live="polite">
      <div className="section-heading report-heading">
        <div>
          <div className="eyebrow">AI INVESTIGATION</div>
          <h3>Investigation report</h3>
        </div>
        <span className={`report-status ${complete ? "status-complete" : "status-incomplete"}`}>
          {complete ? "Investigation complete" : "Not enough evidence"}
        </span>
      </div>

      <div className="report-facts">
        <div className="report-facts-heading">Verified facts</div>
        <div className="report-facts-grid">
          <div><span>Occurrences</span><strong>{report.incident?.occurrence_count ?? "—"}</strong></div>
          <div><span>Linked logs</span><strong>{report.incident?.supporting_log_count ?? "—"}</strong></div>
          <div><span>Service</span><strong>{report.incident?.service || "Unknown"}</strong></div>
          <div className="report-time-fact"><span>Incident window</span><strong>{formatDate(report.incident?.start_time)} – {formatDate(report.incident?.end_time)}</strong></div>
        </div>
      </div>

      <div className="report-summary">
        <div className="eyebrow">INVESTIGATION SUMMARY</div>
        <p>{report.summary}</p>
      </div>

      {report.possible_causes?.length > 0 && (
        <div className="report-block">
          <h4>Possible causes <span className="section-hint">Hypotheses, not confirmed root causes</span></h4>
          <div className="cause-grid">
            {report.possible_causes.map((cause, index) => (
              <article className="cause-card" key={`${cause.title}-${index}`}>
                <div className="cause-card-top">
                  <strong>{cause.title}</strong>
                  <span className={`confidence confidence-${cause.confidence}`}>{cause.confidence} confidence</span>
                </div>
                <p>{cause.explanation}</p>
              </article>
            ))}
          </div>
        </div>
      )}

      {report.recommended_checks?.length > 0 && (
        <div className="report-block">
          <h4>Recommended checks</h4>
          <ol className="check-list">
            {report.recommended_checks.map((check, index) => <li key={`${index}-${check}`}>{check}</li>)}
          </ol>
        </div>
      )}

      <div className="report-block">
        <h4>Evidence references <span className="count-pill">{report.evidence_references?.length || 0}</span></h4>
        <EvidenceList evidence={report.evidence_references} />
      </div>

      <div className="report-meta-grid">
        {report.generation_model && (
          <div className="meta-card">
            <span className="eyebrow">GENERATION MODEL</span>
            <strong>{report.generation_model}</strong>
            <span className="muted small">AI-generated investigation draft</span>
          </div>
        )}
        <div className="meta-card">
          <span className="eyebrow">RETRIEVAL</span>
          <strong>{report.retrieval?.relevant_chunks ?? 0} / {report.retrieval?.chunks_considered ?? 0}</strong>
          <span className="muted small">Relevant runbook chunks</span>
          {report.retrieval?.top_similarity_score != null && (
            <span className="muted small">Top similarity: {(report.retrieval.top_similarity_score * 100).toFixed(1)}%</span>
          )}
        </div>
        {report.tool_execution && (
          <div className="meta-card">
            <span className="eyebrow">BACKEND TOOL</span>
            <strong>{report.tool_execution.tool_name}</strong>
            <span className="muted small">Executed by: {report.tool_execution.executed_by}</span>
            <span className={`tool-status ${report.tool_execution.status === "executed" ? "tool-ok" : "tool-rejected"}`}>
              {report.tool_execution.status}
            </span>
          </div>
        )}
      </div>

      {report.limitations?.length > 0 && (
        <details className="limitations">
          <summary>Limitations and caveats ({report.limitations.length})</summary>
          <ul>{report.limitations.map((item, index) => <li key={`${index}-${item}`}>{item}</li>)}</ul>
        </details>
      )}
    </section>
  );
}

export default function App() {
  const [apiState, setApiState] = useState("checking");
  const [incidents, setIncidents] = useState([]);
  const [listLoading, setListLoading] = useState(true);
  const [listError, setListError] = useState("");
  const [selectedId, setSelectedId] = useState("");
  const [selectedIncident, setSelectedIncident] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState("");
  const [file, setFile] = useState(null);
  const [logType, setLogType] = useState("application");
  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState("");
  const [uploadError, setUploadError] = useState("");
  const [investigating, setInvestigating] = useState(false);
  const [investigationError, setInvestigationError] = useState("");
  const [report, setReport] = useState(null);
  const [incidentSearch, setIncidentSearch] = useState("");
  const [severityFilter, setSeverityFilter] = useState("all");

  const refreshIncidents = useCallback(async () => {
    setListLoading(true);
    setListError("");
    try {
      const result = await getIncidents();
      const items = result.incidents || [];
      setIncidents(items);
      setSelectedId((current) => {
        if (current && items.some((item) => item.incident_id === current)) return current;
        return items[0]?.incident_id || "";
      });
      return items;
    } catch (error) {
      setListError(error.message);
      return [];
    } finally {
      setListLoading(false);
    }
  }, []);

  useEffect(() => {
    checkHealth()
      .then(() => setApiState("connected"))
      .catch(() => setApiState("offline"));
    refreshIncidents();
  }, [refreshIncidents]);

  useEffect(() => {
    if (!selectedId) {
      setSelectedIncident(null);
      setReport(null);
      return;
    }
    let active = true;
    setDetailLoading(true);
    setDetailError("");
    setReport(null);
    getIncident(selectedId)
      .then((item) => { if (active) setSelectedIncident(item); })
      .catch((error) => { if (active) setDetailError(error.message); })
      .finally(() => { if (active) setDetailLoading(false); });
    return () => { active = false; };
  }, [selectedId]);

  const selectedListItem = useMemo(
    () => incidents.find((item) => item.incident_id === selectedId),
    [incidents, selectedId]
  );

  const overviewStats = useMemo(() => {
    const highSeverity = incidents.filter((item) => ["ERROR", "CRITICAL"].includes((item.severity || "").toUpperCase())).length;
    const services = new Set(incidents.map((item) => item.service).filter(Boolean));
    const occurrences = incidents.reduce((total, item) => total + (Number(item.occurrence_count) || 0), 0);
    return { total: incidents.length, highSeverity, services: services.size, occurrences };
  }, [incidents]);

  const filteredIncidents = useMemo(() => {
    const query = incidentSearch.trim().toLowerCase();
    return incidents.filter((incident) => {
      const matchesQuery = !query || [incident.incident_id, incident.service, incident.message]
        .some((value) => String(value || "").toLowerCase().includes(query));
      const severity = (incident.severity || "").toLowerCase();
      const matchesSeverity = severityFilter === "all"
        || (severityFilter === "high" && ["error", "critical"].includes(severity))
        || severity === severityFilter;
      return matchesQuery && matchesSeverity;
    });
  }, [incidents, incidentSearch, severityFilter]);

  async function handleUpload(event) {
    event.preventDefault();
    const formElement = event.currentTarget;
    if (!file) {
      setUploadError("Choose a .log or .txt file first.");
      return;
    }
    setUploading(true);
    setUploadError("");
    setUploadMessage("");
    try {
      const result = await uploadLogs(file, logType);
      setUploadMessage(`${result.parsed_lines} parsed lines · ${result.saved_incidents} incidents detected · ${result.saved_logs} logs saved.`);
      setFile(null);
      formElement.reset();
      const items = await refreshIncidents();
      const newIncidentId = result.incidents?.[0]?.incident_id;
      setSelectedId(newIncidentId || items[0]?.incident_id || "");
    } catch (error) {
      setUploadError(error.message);
    } finally {
      setUploading(false);
    }
  }

  async function handleInvestigate() {
    if (!selectedId) return;
    setInvestigating(true);
    setInvestigationError("");
    setReport(null);
    try {
      const result = await investigateIncident(selectedId);
      setReport(result);
    } catch (error) {
      setInvestigationError(error.message);
    } finally {
      setInvestigating(false);
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand-lockup">
          <BrandMark />
          <div className="brand-copy">
            <div className="brand-name">IncidentPilot</div>
            <div className="brand-credit">Created by Divit Rastogi</div>
          </div>
        </div>
        <div className="topbar-right">
          <span className={`connection-dot connection-${apiState}`} />
          <span className="connection-label">
            {apiState === "checking" ? "Checking API" : apiState === "connected" ? "API connected" : "API offline"}
          </span>
          <button className="button button-quiet refresh-button" onClick={refreshIncidents} disabled={listLoading}>
            ↻ <span>Refresh</span>
          </button>
        </div>
      </header>

      <div className="app-body">
        <aside className="sidebar" aria-label="Main navigation">
          <div className="sidebar-label">WORKSPACE</div>
          <a className="sidebar-link" href="#overview"><span className="nav-glyph">⌂</span>Overview</a>
          <a className="sidebar-link" href="#upload-logs"><span className="nav-glyph">↑</span>Upload logs</a>
          <a className="sidebar-link" href="#incidents"><span className="nav-glyph">≡</span>Incidents</a>
          {selectedId && <a className="sidebar-link" href="#incident-detail"><span className="nav-glyph">↗</span>Selected incident</a>}
          {report && <a className="sidebar-link" href="#investigation-report"><span className="nav-glyph">⌕</span>AI report</a>}
        </aside>

        <main className="page-content" id="overview">
        <section className="page-intro">
          <div>
            <div className="eyebrow">OPERATIONS OVERVIEW</div>
            <h1>Incident console</h1>
            <p>Upload application logs, review detected incidents, and generate evidence-grounded investigations.</p>
          </div>
          <div className="summary-chip"><span className="summary-number">{incidents.length}</span><span>incidents loaded</span></div>
        </section>

        <section className="overview-strip" aria-label="Operations overview">
          <div className="overview-metric"><span>Incidents loaded</span><strong>{overviewStats.total}</strong></div>
          <div className="overview-metric"><span>Error / critical</span><strong>{overviewStats.highSeverity}</strong></div>
          <div className="overview-metric"><span>Affected services</span><strong>{overviewStats.services}</strong></div>
          <div className="overview-metric"><span>Error occurrences</span><strong>{overviewStats.occurrences}</strong></div>
        </section>

        <section className="upload-panel panel" id="upload-logs">
          <div className="panel-heading">
            <div>
              <div className="eyebrow">INGESTION</div>
              <h2>Upload logs</h2>
            </div>
            <a className="sample-link" href="/sample-payment-errors.log" download>Download sample log ↗</a>
          </div>
          <form className="upload-form" onSubmit={handleUpload}>
            <label className="file-picker">
              <input
                type="file"
                accept=".log,.txt,text/plain"
                onChange={(event) => { setFile(event.target.files?.[0] || null); setUploadError(""); setUploadMessage(""); }}
              />
              <span className="upload-icon">↑</span>
              <span className="file-copy">
                <strong>{file ? file.name : "Choose a log file"}</strong>
                <small>{file ? `${(file.size / 1024).toFixed(1)} KB` : " .log or .txt · maximum 1 MB"}</small>
              </span>
              <span className="browse-label">Browse</span>
            </label>
            <label className="select-field">
              <span>Log format</span>
              <select value={logType} onChange={(event) => setLogType(event.target.value)}>
                <option value="application">Application</option>
                <option value="apache">Apache access</option>
              </select>
            </label>
            <button className="button button-primary upload-button" type="submit" disabled={uploading || !file}>
              {uploading ? <><span className="spinner" /> Uploading…</> : "Analyze logs"}
            </button>
          </form>
          <ErrorMessage>{uploadError}</ErrorMessage>
          {uploadMessage && <div className="alert alert-success">Upload complete: {uploadMessage}</div>}
        </section>

        <div className="workspace-grid">
          <section className="panel incident-panel" id="incidents">
            <div className="panel-heading list-heading">
              <div>
                <div className="eyebrow">DETECTED ISSUES</div>
                <h2>Incidents <span className="count-pill">{incidents.length}</span></h2>
              </div>
              <span className="muted small">Most recent first</span>
            </div>
            <div className="incident-tools">
              <label className="search-field">
                <span className="search-icon" aria-hidden="true">⌕</span>
                <input
                  type="search"
                  value={incidentSearch}
                  onChange={(event) => setIncidentSearch(event.target.value)}
                  placeholder="Search ID, service or message"
                  aria-label="Search incidents"
                />
              </label>
              <select
                className="severity-filter"
                value={severityFilter}
                onChange={(event) => setSeverityFilter(event.target.value)}
                aria-label="Filter incidents by severity"
              >
                <option value="all">All severities</option>
                <option value="high">Error + critical</option>
                <option value="warning">Warning</option>
                <option value="info">Info</option>
              </select>
            </div>
            {listError && <ErrorMessage>{listError}</ErrorMessage>}
            {listLoading ? (
              <div className="loading-state"><span className="spinner" /> Loading incidents…</div>
            ) : incidents.length === 0 ? (
              <EmptyState title="No incidents yet" description="Upload a log file with repeated errors to detect your first incident." />
            ) : filteredIncidents.length === 0 ? (
              <EmptyState title="No matching incidents" description="Try a different search term or severity filter." />
            ) : (
              <div className="incident-list">
                {filteredIncidents.map((incident) => (
                  <button
                    className={`incident-row ${selectedId === incident.incident_id ? "incident-row-selected" : ""}`}
                    key={incident.incident_id}
                    onClick={() => setSelectedId(incident.incident_id)}
                  >
                    <span className="incident-severity-rail" />
                    <span className="incident-row-content">
                      <span className="incident-row-top"><strong>{incident.service || "Unknown service"}</strong><Severity value={incident.severity} /></span>
                      <span className="incident-message">{incident.message}</span>
                      <span className="incident-row-meta"><span>{incident.incident_id}</span><span>{incident.occurrence_count} errors</span></span>
                      <span className="incident-row-time" title={formatDate(incident.start_time)}>{formatRelativeTime(incident.start_time)} · {formatDate(incident.start_time).split(",")[0]}</span>
                    </span>
                    <span className="row-chevron">›</span>
                  </button>
                ))}
              </div>
            )}
          </section>

          <section className="panel detail-panel" id="incident-detail">
            {!selectedId ? (
              <EmptyState title="Select an incident" description="Choose an incident from the list to inspect its logs and run an AI investigation." />
            ) : detailLoading ? (
              <div className="loading-state"><span className="spinner" /> Loading incident details…</div>
            ) : detailError ? (
              <ErrorMessage>{detailError}</ErrorMessage>
            ) : selectedIncident ? (
              <>
                <div className="detail-header">
                  <div>
                    <div className="eyebrow">INCIDENT DETAIL</div>
                    <h2>{selectedIncident.service || "Unknown service"}</h2>
                    <div className="incident-id-line">{selectedIncident.incident_id}</div>
                  </div>
                  <Severity value={selectedIncident.severity} />
                </div>
                <p className="detail-message">{selectedIncident.message}</p>
                <div className="fact-grid">
                  <div className="fact"><span>Occurrences</span><strong>{selectedIncident.occurrence_count}</strong></div>
                  <div className="fact"><span>Linked logs</span><strong>{selectedIncident.supporting_log_count}</strong></div>
                  <div className="fact fact-wide"><span>Time range</span><strong>{formatDate(selectedIncident.start_time)} – {formatDate(selectedIncident.end_time)}</strong></div>
                </div>

                <div className="detail-section-heading"><h3>Example logs</h3><span className="muted small">{selectedIncident.example_logs?.length || 0} shown</span></div>
                {selectedIncident.example_logs?.length ? (
                  <div className="log-table-wrap">
                    <table className="log-table">
                      <thead><tr><th>Time</th><th>Level</th><th>Message</th></tr></thead>
                      <tbody>
                        {selectedIncident.example_logs.map((log) => (
                          <tr key={log.log_id}>
                            <td className="log-time">{formatDate(log.timestamp)}</td>
                            <td><Severity value={log.severity} /></td>
                            <td>{log.message}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : <p className="muted small">No linked log rows found.</p>}

                <div className="investigate-bar">
                  <div><strong>Need a diagnosis?</strong><span>Retrieve runbooks and investigate with Gemini.</span></div>
                  <button className="button button-primary" onClick={handleInvestigate} disabled={investigating}>
                    {investigating ? <><span className="spinner" /> Investigating…</> : "✦ Investigate with AI"}
                  </button>
                </div>
                <ErrorMessage>{investigationError}</ErrorMessage>
                <InvestigationReport report={report} />
              </>
            ) : selectedListItem ? (
              <div className="loading-state">Loading incident detail…</div>
            ) : <EmptyState title="Incident unavailable" description="Refresh the incident list and try again." />}
          </section>
        </div>
        <footer className="footer-note">IncidentPilot · AI-assisted investigation, human-reviewed decisions.</footer>
        </main>
      </div>
    </div>
  );
}
