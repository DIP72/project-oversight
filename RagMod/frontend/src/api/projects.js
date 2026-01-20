/**
 * Projects API - Functions for managing monitored projects
 */

const BASE_URL = "http://localhost:8000";

/**
 * Create a new project to monitor
 */
export async function createProject({ name, url, description }) {
  const res = await fetch(`${BASE_URL}/projects`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, url, description })
  });
  if (!res.ok) throw new Error(`Failed to create project: ${res.statusText}`);
  return res.json();
}

/**
 * List all projects
 */
export async function fetchProjects(includeInactive = false) {
  const res = await fetch(`${BASE_URL}/projects?include_inactive=${includeInactive}`);
  if (!res.ok) throw new Error(`Failed to fetch projects: ${res.statusText}`);
  return res.json();
}

/**
 * Get a single project by ID
 */
export async function fetchProject(projectId) {
  const res = await fetch(`${BASE_URL}/projects/${projectId}`);
  if (!res.ok) throw new Error(`Failed to fetch project: ${res.statusText}`);
  return res.json();
}

/**
 * Get project insights (risk score, error rates, anomalies)
 */
export async function fetchProjectInsights(projectId, minutes = 60) {
  const res = await fetch(`${BASE_URL}/projects/${projectId}/insights?minutes=${minutes}`);
  if (!res.ok) throw new Error(`Failed to fetch insights: ${res.statusText}`);
  return res.json();
}

/**
 * Get project logs
 */
export async function fetchProjectLogs(projectId, { level, limit = 100 } = {}) {
  const params = new URLSearchParams();
  if (level) params.append('level', level);
  params.append('limit', limit.toString());
  
  const res = await fetch(`${BASE_URL}/projects/${projectId}/logs?${params}`);
  if (!res.ok) throw new Error(`Failed to fetch logs: ${res.statusText}`);
  return res.json();
}

/**
 * Delete a project
 */
export async function deleteProject(projectId) {
  const res = await fetch(`${BASE_URL}/projects/${projectId}`, { method: 'DELETE' });
  if (!res.ok) throw new Error(`Failed to delete project: ${res.statusText}`);
  return res.json();
}

/**
 * Regenerate webhook token
 */
export async function regenerateWebhook(projectId) {
  const res = await fetch(`${BASE_URL}/projects/${projectId}/regenerate-token`, { method: 'POST' });
  if (!res.ok) throw new Error(`Failed to regenerate token: ${res.statusText}`);
  return res.json();
}
