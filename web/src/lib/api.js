const BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
const KEY  = import.meta.env.VITE_API_KEY || ''

function authHeaders() {
  return { 'X-API-Key': KEY, 'Content-Type': 'application/json' }
}

async function handleResponse(res) {
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail ?? `HTTP ${res.status}`)
  }
  return res.json()
}

export async function fetchOptions() {
  const res = await fetch(`${BASE}/v1/options`)
  return handleResponse(res)
}

export async function submitFlights(flights) {
  const res = await fetch(`${BASE}/v1/emissions/compare`, {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ flights }),
  })
  return handleResponse(res)
}

export async function pollJob(jobId) {
  const res = await fetch(`${BASE}/v1/emissions/compare/${jobId}`, {
    headers: authHeaders(),
  })
  return handleResponse(res)
}
