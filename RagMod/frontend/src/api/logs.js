/**
 * Logs API - Functions for fetching logs from the backend
 */

const BASE_URL = "http://localhost:8000";

/**
 * Fetch live logs from the last N minutes
 * @param {Object} options - Query options
 * @param {string} options.service - Filter by service name
 * @param {number} options.minutes - Time range in minutes (default: 5)
 * @param {number} options.limit - Max entries (default: 100)
 * @param {string} options.search - Text search filter
 */
export async function fetchLiveLogs({ service = null, minutes = 5, limit = 100, search = null } = {}) {
  const params = new URLSearchParams();
  if (service) params.append("service", service);
  if (minutes) params.append("minutes", minutes.toString());
  if (limit) params.append("limit", limit.toString());
  if (search) params.append("search", search);

  const res = await fetch(`${BASE_URL}/logs/live?${params.toString()}`);
  if (!res.ok) {
    throw new Error(`Failed to fetch logs: ${res.statusText}`);
  }
  return res.json();
}

/**
 * Query logs with advanced filters
 * @param {Object} options - Query options
 * @param {string} options.service - Filter by service
 * @param {string} options.start - Start time (ISO or Unix)
 * @param {string} options.end - End time (ISO or Unix)
 * @param {string} options.query - Text search
 * @param {string} options.level - Log level (error, warning, info, debug)
 * @param {number} options.limit - Max entries
 */
export async function queryLogs({ service, start, end, query, level, limit = 100 } = {}) {
  const params = new URLSearchParams();
  if (service) params.append("service", service);
  if (start) params.append("start", start);
  if (end) params.append("end", end);
  if (query) params.append("query", query);
  if (level) params.append("level", level);
  if (limit) params.append("limit", limit.toString());

  const res = await fetch(`${BASE_URL}/logs/query?${params.toString()}`);
  if (!res.ok) {
    throw new Error(`Failed to query logs: ${res.statusText}`);
  }
  return res.json();
}

/**
 * Fetch available services/containers
 */
export async function fetchServices() {
  const res = await fetch(`${BASE_URL}/logs/services`);
  if (!res.ok) {
    throw new Error(`Failed to fetch services: ${res.statusText}`);
  }
  return res.json();
}

/**
 * Check logs/Loki health
 */
export async function checkLogsHealth() {
  const res = await fetch(`${BASE_URL}/logs/health`);
  if (!res.ok) {
    throw new Error(`Failed to check logs health: ${res.statusText}`);
  }
  return res.json();
}
