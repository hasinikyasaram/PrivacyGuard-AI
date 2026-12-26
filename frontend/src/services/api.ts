import type {
  AuthStatusResponse,
  DecisionRecord,
  EvaluationResponse,
  HealthResponse,
  MetricsResponse,
  PrivacyStatusResponse,
  Product,
  ScenarioId,
  SessionDetail,
  SessionSummary,
  SimulationStatus,
} from '@/types'

const API_BASE = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, '') || '/api'

// Held in module memory only (never localStorage or cookies) and rotated on login/logout.
let csrfToken: string | null = null

export class ApiError extends Error {
  status: number
  retryAfter?: number
  detail: string

  constructor(status: number, detail: string, retryAfter?: number) {
    super(detail)
    this.status = status
    this.detail = detail
    this.retryAfter = retryAfter
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const method = (init.method || 'GET').toUpperCase()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...((init.headers as Record<string, string> | undefined) || {}),
  }

  if (method !== 'GET' && method !== 'HEAD' && method !== 'OPTIONS') {
    if (!csrfToken) {
      await api.authStatus()
    }
    if (csrfToken) {
      headers['X-CSRF-Token'] = csrfToken
    }
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    method,
    credentials: 'include',
    headers,
  })
  if (!res.ok) {
    let detail = `Request failed (${res.status})`
    try {
      const json = (await res.json()) as { detail?: string; message?: string }
      detail = json.detail || json.message || detail
    } catch {
      // ignore non-json error bodies
    }
    const retryHdr = res.headers.get('retry-after')
    const retryAfter = retryHdr && /^\d+$/.test(retryHdr) ? Number(retryHdr) : undefined
    throw new ApiError(res.status, detail, retryAfter)
  }
  return (await res.json()) as T
}

export const api = {
  health: () => request<HealthResponse>('/health'),
  authStatus: async () => {
    const res = await request<AuthStatusResponse>('/auth/status')
    if (res.csrf_token) {
      csrfToken = res.csrf_token
    }
    return res
  },
  login: async (token: string) => {
    const res = await request<{
      authenticated: boolean
      expires_in_seconds: number
      idle_timeout_seconds: number
      csrf_token: string
    }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ token }),
    })
    if (res.csrf_token) {
      csrfToken = res.csrf_token
    }
    return res
  },
  logout: async () => {
    const res = await request<{ authenticated: boolean; csrf_token: string }>('/auth/logout', {
      method: 'POST',
    })
    if (res.csrf_token) {
      csrfToken = res.csrf_token
    }
    return res
  },

  metrics: () => request<MetricsResponse>('/metrics'),
  sessions: (params: { risk?: string; action?: string; search?: string } = {}) => {
    const q = new URLSearchParams()
    if (params.risk && params.risk !== 'all') q.set('risk', params.risk)
    if (params.action && params.action !== 'all') q.set('action', params.action)
    if (params.search?.trim()) q.set('search', params.search.trim())
    const suffix = q.toString() ? `?${q.toString()}` : ''
    return request<{ sessions: SessionSummary[]; count: number }>(`/sessions${suffix}`)
  },
  sessionDetail: (sessionId: string) =>
    request<SessionDetail>(`/sessions/${encodeURIComponent(sessionId)}`),
  actions: (limit = 120) =>
    request<{ actions: DecisionRecord[]; count: number }>(`/actions?limit=${limit}`),
  evaluation: () => request<EvaluationResponse>('/evaluation'),
  privacyStatus: () => request<PrivacyStatusResponse>('/privacy/status'),
  simulationStatus: () => request<SimulationStatus>('/simulate/status'),

  simulate: (scenarioId: ScenarioId) =>
    request<SimulationStatus>('/simulate', {
      method: 'POST',
      body: JSON.stringify({ scenario_id: scenarioId }),
    }),
  cleanup: () => request<PrivacyStatusResponse['retention']>('/cleanup', { method: 'POST' }),
  revoke: (identifier: string) =>
    request<{ revoked: boolean; session_id: string }>(
      `/actions/${encodeURIComponent(identifier)}/revoke`,
      { method: 'POST' },
    ),
  demoReset: () => request<{ reset: boolean; message: string }>('/demo/reset', { method: 'POST' }),

  // Protected Demo Storefront requests (sent with visitor's pseudonymous cookie/header)
  storeProducts: (category?: string, sessionId?: string) => {
    const q = category && category !== 'All' ? `?category=${encodeURIComponent(category)}` : ''
    const headers: Record<string, string> = sessionId ? { 'X-Session-ID': sessionId } : {}
    return request<{ products: Product[]; count: number }>(`/store/products${q}`, { headers })
  },
  storeProduct: (productId: string, sessionId?: string) => {
    const headers: Record<string, string> = sessionId ? { 'X-Session-ID': sessionId } : {}
    return request<{ product: Product }>(`/store/products/${encodeURIComponent(productId)}`, {
      headers,
    })
  },
  storeInventoryUnauthorizedProbe: (sessionId?: string) => {
    const headers: Record<string, string> = {
      'X-Authorized-Bot': 'true', // Intentionally ignored by server!
      'X-Integration-Key': 'invalid-demo-key',
      ...(sessionId ? { 'X-Session-ID': sessionId } : {}),
    }
    return request<unknown>('/store/inventory', { headers })
  },
}
