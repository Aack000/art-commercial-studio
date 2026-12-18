import type {
  AuditLogItem,
  CreditRequestItem,
  CreditSummary,
  NotificationItem,
  OpsConfig,
  PresetTemplateItem,
  SystemStatus,
  TaskMode,
  UserProfile,
  UserRole,
} from '@/types/studio'

const TOKEN_KEY = 'snowpeak_access_token'

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setStoredToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

function authHeaders(extra: Record<string, string> = {}): Record<string, string> {
  const token = getStoredToken()
  return {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...extra,
  }
}

async function parseJsonOrThrow<T>(res: Response): Promise<T> {
  const text = await res.text()
  const data = text ? JSON.parse(text) : {}
  if (!res.ok) {
    throw new Error(data.detail || `请求失败 (${res.status})`)
  }
  return data as T
}

export interface AuthResponse {
  access_token: string
  token_type: string
  user: UserProfile
}

export async function apiLogin(username: string, password: string): Promise<AuthResponse> {
  const res = await fetch('/api/auth/login', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ username, password }),
  })
  return parseJsonOrThrow<AuthResponse>(res)
}

export async function apiRegister(payload: {
  username: string
  display_name: string
  email: string
  password: string
}): Promise<AuthResponse> {
  const res = await fetch('/api/auth/register', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify(payload),
  })
  return parseJsonOrThrow<AuthResponse>(res)
}

export async function apiFetchMe(): Promise<UserProfile> {
  const res = await fetch('/api/auth/me', { headers: authHeaders() })
  return parseJsonOrThrow<UserProfile>(res)
}

export async function apiFetchCredits(): Promise<CreditSummary> {
  const res = await fetch('/api/credits/me', { headers: authHeaders() })
  return parseJsonOrThrow<CreditSummary>(res)
}

export async function apiMockRecharge(amount: 100 | 500 | 2000, note?: string): Promise<CreditSummary> {
  const res = await fetch('/api/credits/recharge', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ amount, note: note || '演示环境模拟充值' }),
  })
  return parseJsonOrThrow<CreditSummary>(res)
}

export async function apiSubmitCreditRequest(amount: number, reason: string): Promise<CreditRequestItem> {
  const res = await fetch('/api/credits/requests', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ amount, reason }),
  })
  return parseJsonOrThrow<CreditRequestItem>(res)
}

export async function apiListCreditRequests(): Promise<CreditRequestItem[]> {
  const res = await fetch('/api/credits/requests', { headers: authHeaders() })
  return parseJsonOrThrow<CreditRequestItem[]>(res)
}

export async function apiReviewCreditRequest(
  requestId: number,
  decision: 'approved' | 'rejected',
  review_note: string,
): Promise<CreditRequestItem> {
  const res = await fetch(`/api/credits/requests/${requestId}/review`, {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ decision, review_note }),
  })
  return parseJsonOrThrow<CreditRequestItem>(res)
}

export async function apiListNotifications(): Promise<NotificationItem[]> {
  const res = await fetch('/api/notifications', { headers: authHeaders() })
  return parseJsonOrThrow<NotificationItem[]>(res)
}

export async function apiMarkNotificationRead(id: number): Promise<void> {
  const res = await fetch(`/api/notifications/${id}/read`, { method: 'POST', headers: authHeaders() })
  await parseJsonOrThrow(res)
}

export async function apiMarkAllNotificationsRead(): Promise<void> {
  const res = await fetch('/api/notifications/read-all', { method: 'POST', headers: authHeaders() })
  await parseJsonOrThrow(res)
}

export async function apiListTemplates(): Promise<PresetTemplateItem[]> {
  const res = await fetch('/api/templates', { headers: authHeaders() })
  return parseJsonOrThrow<PresetTemplateItem[]>(res)
}

export async function apiCreateTemplate(payload: {
  name: string
  mode: TaskMode
  category: string
  prompt_template: string
  palette: string[]
  style_preset: string
  description: string
}): Promise<PresetTemplateItem> {
  const res = await fetch('/api/templates', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify(payload),
  })
  return parseJsonOrThrow<PresetTemplateItem>(res)
}

export async function apiDeleteTemplate(id: number): Promise<void> {
  const res = await fetch(`/api/templates/${id}`, { method: 'DELETE', headers: authHeaders() })
  await parseJsonOrThrow(res)
}

export async function apiAdminListUsers(): Promise<UserProfile[]> {
  const res = await fetch('/api/admin/users', { headers: authHeaders() })
  return parseJsonOrThrow<UserProfile[]>(res)
}

export async function apiAdminUpdateRole(
  userId: number,
  role: UserRole,
  is_active: boolean,
): Promise<UserProfile> {
  const res = await fetch(`/api/admin/users/${userId}/role`, {
    method: 'PATCH',
    headers: authHeaders(),
    body: JSON.stringify({ role, is_active }),
  })
  return parseJsonOrThrow<UserProfile>(res)
}

export async function apiAdminAdjustCredits(
  userId: number,
  delta: number,
  reason: string,
): Promise<UserProfile> {
  const res = await fetch(`/api/admin/users/${userId}/credits`, {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ delta, reason }),
  })
  return parseJsonOrThrow<UserProfile>(res)
}

export async function apiAdminGetOpsConfig(): Promise<OpsConfig> {
  const res = await fetch('/api/admin/ops/config', { headers: authHeaders() })
  return parseJsonOrThrow<OpsConfig>(res)
}

export async function apiAdminUpdateOpsConfig(cfg: OpsConfig): Promise<OpsConfig> {
  const res = await fetch('/api/admin/ops/config', {
    method: 'PATCH',
    headers: authHeaders(),
    body: JSON.stringify(cfg),
  })
  return parseJsonOrThrow<OpsConfig>(res)
}

export async function apiAdminListAuditLogs(): Promise<AuditLogItem[]> {
  const res = await fetch('/api/admin/audit-logs', { headers: authHeaders() })
  return parseJsonOrThrow<AuditLogItem[]>(res)
}

export async function apiAdminGetMetrics(): Promise<Record<string, number | boolean>> {
  const res = await fetch('/api/admin/ops/metrics', { headers: authHeaders() })
  return parseJsonOrThrow<Record<string, number | boolean>>(res)
}

export async function apiListTasks(): Promise<Array<Record<string, unknown>>> {
  const res = await fetch('/api/tasks', { headers: authHeaders() })
  return parseJsonOrThrow<Array<Record<string, unknown>>>(res)
}

export async function apiOpsRefundCancelTask(taskId: string): Promise<void> {
  const res = await fetch(`/api/admin/ops/tasks/${taskId}/refund-cancel`, {
    method: 'POST',
    headers: authHeaders(),
  })
  await parseJsonOrThrow(res)
}

export async function fetchSystemStatus(): Promise<SystemStatus> {
  try {
    const res = await fetch('/api/system/status', { signal: AbortSignal.timeout(2500) })
    if (!res.ok) throw new Error('status error')
    const data = await res.json()
    return {
      backendOnline: true,
      inferenceMode: data.inference_mode,
      engineRouteMode: data.engine_route_mode || 'auto_failover',
      cloudApiFallbackEnabled: Boolean(data.cloud_api_fallback_enabled),
      localEngine: data.local_engine,
      comfyuiOnline: Boolean(data.comfyui_online),
      comfyuiUrl: data.comfyui_url,
      bailianConfigured: Boolean(data.bailian_configured),
      bailianVlmModel: data.bailian_vlm_model,
      queueSize: Number(data.queue_size ?? 0),
      gpuBusy: Boolean(data.gpu_busy),
    }
  } catch {
    return {
      backendOnline: false,
      inferenceMode: 'hybrid',
      engineRouteMode: 'auto_failover',
      cloudApiFallbackEnabled: true,
      localEngine: 'comfyui',
      comfyuiOnline: false,
      comfyuiUrl: 'http://127.0.0.1:8188',
      bailianConfigured: false,
      bailianVlmModel: 'qwen3.5-flash',
      queueSize: 0,
      gpuBusy: false,
    }
  }
}

export interface SubmitTaskPayload {
  project_id: number
  parent_version_id: number | null
  parent_seed: number | null
  mode: TaskMode
  prompt: string
  negative_prompt?: string
  palette_colors: string[]
  style_preset: string | null
  width: number
  height: number
  steps: number
  seed: number | null
  engine_preference: 'auto' | 'local' | 'cloud'
}

export interface SubmitTaskResponse {
  task_id: string
  status: string
  compiled_prompt: string
  assigned_seed: number
  engine_route: string
  queue_position: number
  credits_charged: number
  remaining_credits: number
}

export async function submitGenerationTask(
  payload: SubmitTaskPayload,
): Promise<SubmitTaskResponse> {
  const res = await fetch('/api/tasks', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify(payload),
  })
  return parseJsonOrThrow<SubmitTaskResponse>(res)
}

export function subscribeTaskEvents(
  taskId: string,
  onEvent: (event: Record<string, unknown>) => void,
  onDone: () => void,
): () => void {
  const es = new EventSource(`/api/tasks/${taskId}/events`)
  es.onmessage = (msg) => {
    try {
      const parsed = JSON.parse(msg.data)
      onEvent(parsed)
      if (parsed.status === 'completed' || parsed.status === 'failed') {
        es.close()
        onDone()
      }
    } catch {
      // ignore keep-alive
    }
  }
  es.onerror = () => {
    es.close()
    onDone()
  }
  return () => es.close()
}

export async function submitHumanAuditDecision(
  auditId: number,
  decision: 'approved' | 'rejected',
  comment: string,
): Promise<void> {
  const res = await fetch(`/api/audits/${auditId}/decision`, {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ decision, comment }),
  })
  await parseJsonOrThrow(res)
}
