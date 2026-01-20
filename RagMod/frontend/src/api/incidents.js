const BASE_URL = "http://localhost:8000";

export async function fetchLatestIncident() {
  const res = await fetch(`${BASE_URL}/analysis/latest`);
  return res.json();
}

export async function simulateFailure() {
  const res = await fetch(`${BASE_URL}/simulate/failure`, {
    method: "POST",
  });
  return res.json();
}

export async function uploadFile(file) {
  const formData = new FormData();
  formData.append('file', file);

  const res = await fetch(`${BASE_URL}/upload`, {
    method: 'POST',
    body: formData,
  });

  if (!res.ok) {
    throw new Error(`Upload failed: ${res.statusText}`);
  }

  return res.json();
}
