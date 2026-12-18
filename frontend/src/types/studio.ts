export type TaskMode = 't2i' | 'coloring' | 'inpaint' | 'style_transfer' | 'turnaround'

export type UserRole = 'user' | 'reviewer' | 'admin'

export type ThemeMode = 'day' | 'night'

export type AuditStatus = 'pass' | 'warning' | 'reject' | 'skipped_offline' | 'pending'

export type HumanAuditStatus = 'pending' | 'approved' | 'rejected'

export interface UserProfile {
  id: number
  username: string
  display_name: string
  email: string
  role: UserRole
  credits_balance: number
  is_active: boolean
  permissions: string[]
  unread_notifications: number
  created_at: string
}

export interface CreditPricingItem {
  mode: TaskMode
  label: string
  cost: number
}

export interface CreditTransaction {
  id: number
  delta: number
  balance_after: number
  tx_type: string
  description: string
  created_at: string
}

export interface CreditSummary {
  balance: number
  pricing: CreditPricingItem[]
  transactions: CreditTransaction[]
}

export interface CreditRequestItem {
  id: number
  user_id: number
  username: string
  display_name: string
  amount: number
  reason: string
  status: 'pending' | 'approved' | 'rejected'
  review_note: string
  created_at: string
  reviewed_at: string | null
}

export interface NotificationItem {
  id: number
  category: 'task' | 'audit' | 'credit' | 'system'
  title: string
  content: string
  is_read: boolean
  created_at: string
}

export interface PresetTemplateItem {
  id: number
  name: string
  mode: TaskMode
  category: string
  prompt_template: string
  palette: string[]
  style_preset: string
  description: string
  created_by: string
  created_at: string
}

export interface OpsConfig {
  engine_route_mode: 'local_primary' | 'auto_failover' | 'cloud_emergency'
  cloud_api_fallback_enabled: boolean
  auto_failover_threshold: number
  max_queue_length: number
}

export interface AuditLogItem {
  id: number
  actor_username: string
  actor_role: string
  action: string
  target: string
  detail: string
  created_at: string
}

export interface AuditScores {
  composition: number
  color_harmony: number
  anatomy_structure: number
  commercial_readiness: number
}

export interface AuditReport {
  id: number
  versionId: number
  projectTitle: string
  versionLabel: string
  imageUrl: string
  aiStatus: AuditStatus
  aiModel: string
  complianceFlags: string[]
  scores: AuditScores
  suggestions: string[]
  humanStatus: HumanAuditStatus
  reviewerComment: string
  createdAt: string
}

export interface ArtworkVersion {
  id: number
  parentId: number | null
  versionNo: string
  title: string
  mode: TaskMode | 'upload'
  prompt: string
  seed: number
  engineUsed: string
  elapsedSeconds: number
  width: number
  height: number
  imageUrl: string
  createdAt: string
  auditStatus: AuditStatus
}

export interface ArtworkProject {
  id: number
  title: string
  clientTag: string
  status: 'draft' | 'reviewing' | 'approved' | 'delivered'
  updatedAt: string
  coverUrl: string
  versions: ArtworkVersion[]
}

export interface ActiveTaskProgress {
  taskId: string
  mode: TaskMode
  status: 'queued' | 'running' | 'auditing' | 'completed' | 'failed'
  progress: number
  stepLabel: string
  assignedSeed: number
  compiledPrompt: string
  engineRoute: string
}

export interface SystemStatus {
  backendOnline: boolean
  inferenceMode: string
  engineRouteMode: string
  cloudApiFallbackEnabled: boolean
  localEngine: string
  comfyuiOnline: boolean
  comfyuiUrl: string
  bailianConfigured: boolean
  bailianVlmModel: string
  queueSize: number
  gpuBusy: boolean
}
