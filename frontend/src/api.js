const API_BASE = ''

export async function apiStatus() {
  const res = await fetch(`${API_BASE}/health`)
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}

export async function apiAsk(query) {
  const res = await fetch(`${API_BASE}/api/ask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query }),
  })
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}

export async function apiHistory() {
  const res = await fetch(`${API_BASE}/api/history`)
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}
