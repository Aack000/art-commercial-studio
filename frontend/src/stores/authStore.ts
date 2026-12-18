import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import {
  apiFetchCredits,
  apiFetchMe,
  apiListNotifications,
  apiLogin,
  apiMarkAllNotificationsRead,
  apiMarkNotificationRead,
  apiMockRecharge,
  apiRegister,
  getStoredToken,
  setStoredToken,
} from '@/services/api'
import type { CreditSummary, NotificationItem, ThemeMode, UserProfile } from '@/types/studio'

const THEME_KEY = 'snowpeak_theme_mode'
const GIS_STYLE_KEY = 'snowpeak_gis_style'

export type GisStyle = 'v2' | 'v1'

const DEFAULT_PRICING = [
  { mode: 't2i' as const, label: '自然语言文生图', cost: 10 },
  { mode: 'coloring' as const, label: '线稿上色与配色', cost: 15 },
  { mode: 'inpaint' as const, label: '局部 / 指令精修', cost: 15 },
  { mode: 'style_transfer' as const, label: '多画风改造', cost: 15 },
  { mode: 'turnaround' as const, label: '角色直出三视图', cost: 25 },
]

export const useAuthStore = defineStore('auth', () => {
  const initialTheme = (localStorage.getItem(THEME_KEY) as ThemeMode) || 'day'
  const theme = ref<ThemeMode>(initialTheme)
  const initialGis = (localStorage.getItem(GIS_STYLE_KEY) as GisStyle) || 'v2'
  const gisStyle = ref<GisStyle>(initialGis)
  const user = ref<UserProfile | null>(null)
  const isOfflineDemoSession = ref(false)
  const showLoginModal = ref(false)
  const initialized = ref(false)

  const creditSummary = ref<CreditSummary>({
    balance: 0,
    pricing: DEFAULT_PRICING,
    transactions: [],
  })

  const notifications = ref<NotificationItem[]>([])

  const isAuthenticated = computed(() => Boolean(user.value))
  const role = computed(() => user.value?.role ?? 'user')
  const isReviewerOrAdmin = computed(() => role.value === 'reviewer' || role.value === 'admin')
  const isAdmin = computed(() => role.value === 'admin')
  const unreadCount = computed(() => notifications.value.filter((n) => !n.is_read).length)

  function applyTheme(mode: ThemeMode) {
    theme.value = mode
    localStorage.setItem(THEME_KEY, mode)
    document.documentElement.setAttribute('data-theme', mode)
  }

  function toggleTheme() {
    applyTheme(theme.value === 'day' ? 'night' : 'day')
  }

  function setGisStyle(style: GisStyle) {
    gisStyle.value = style
    localStorage.setItem(GIS_STYLE_KEY, style)
  }

  function toggleGisStyle() {
    setGisStyle(gisStyle.value === 'v2' ? 'v1' : 'v2')
  }

  async function bootstrap() {
    applyTheme(theme.value)
    if (initialized.value) return
    initialized.value = true

    const token = getStoredToken()
    if (!token) return
    try {
      user.value = await apiFetchMe()
      isOfflineDemoSession.value = false
      await Promise.all([refreshCredits(), refreshNotifications()])
    } catch {
      setStoredToken(null)
      user.value = null
    }
  }

  async function refreshCredits() {
    if (!user.value) return
    if (isOfflineDemoSession.value) {
      creditSummary.value.balance = user.value.credits_balance
      return
    }
    try {
      const summary = await apiFetchCredits()
      creditSummary.value = summary
      user.value.credits_balance = summary.balance
    } catch {
      // keep existing
    }
  }

  async function refreshNotifications() {
    if (!user.value || isOfflineDemoSession.value) return
    try {
      notifications.value = await apiListNotifications()
      user.value.unread_notifications = unreadCount.value
    } catch {
      // keep existing
    }
  }

  async function markRead(id: number) {
    const target = notifications.value.find((n) => n.id === id)
    if (target) target.is_read = true
    if (!isOfflineDemoSession.value) {
      await apiMarkNotificationRead(id)
    }
  }

  async function markAllRead() {
    notifications.value.forEach((n) => (n.is_read = true))
    if (!isOfflineDemoSession.value) {
      await apiMarkAllNotificationsRead()
    }
  }

  async function login(username: string, password: string): Promise<UserProfile> {
    try {
      const res = await apiLogin(username, password)
      setStoredToken(res.access_token)
      user.value = res.user
      isOfflineDemoSession.value = false
      await Promise.all([refreshCredits(), refreshNotifications()])
      showLoginModal.value = false
      return res.user
    } catch (err) {
      const msg = err instanceof Error ? err.message : ''
      if (msg.includes('Failed to fetch') || msg.includes('NetworkError') || msg.includes('500')) {
        const offlineMap: Record<string, UserProfile> = {
          user: {
            id: 1,
            username: 'user',
            display_name: '普通用户',
            email: 'user@studio.local',
            role: 'user',
            credits_balance: 1280,
            is_active: true,
            permissions: ['studio:generate', 'studio:edit', 'pipeline:run', 'credits:self'],
            unread_notifications: 1,
            created_at: new Date().toISOString(),
          },
          reviewer: {
            id: 2,
            username: 'reviewer',
            display_name: '业务审核员',
            email: 'reviewer@studio.local',
            role: 'reviewer',
            credits_balance: 500,
            is_active: true,
            permissions: ['studio:generate', 'audit:review', 'template:manage', 'credits:approve_request'],
            unread_notifications: 1,
            created_at: new Date().toISOString(),
          },
          admin: {
            id: 3,
            username: 'admin',
            display_name: '系统管理员',
            email: 'admin@studio.local',
            role: 'admin',
            credits_balance: 9999,
            is_active: true,
            permissions: ['user:manage_roles', 'audit:review', 'ops:engine_failover', 'ops:queue_manage', 'ops:audit_logs'],
            unread_notifications: 1,
            created_at: new Date().toISOString(),
          },
        }
        const matched = offlineMap[username.trim()]
        if (matched && password === '123456') {
          user.value = { ...matched }
          isOfflineDemoSession.value = true
          creditSummary.value = {
            balance: matched.credits_balance,
            pricing: DEFAULT_PRICING,
            transactions: [
              {
                id: 1,
                delta: matched.credits_balance,
                balance_after: matched.credits_balance,
                tx_type: 'signup_bonus',
                description: '离线前端演练初始余额（启动后端后自动切换真实 SQLite 持久化）',
                created_at: new Date().toISOString(),
              },
            ],
          }
          notifications.value = [
            {
              id: 1,
              category: 'system',
              title: '离线演示会话已就绪',
              content: `当前以 [${matched.role}] 角色运行，使用根目录 start-dev.ps1 启动后端即可接通真实数据库。`,
              is_read: false,
              created_at: new Date().toISOString(),
            },
          ]
          showLoginModal.value = false
          return user.value
        }
      }
      throw err
    }
  }

  async function register(payload: {
    username: string
    display_name: string
    email: string
    password: string
  }): Promise<UserProfile> {
    const res = await apiRegister(payload)
    setStoredToken(res.access_token)
    user.value = res.user
    isOfflineDemoSession.value = false
    await Promise.all([refreshCredits(), refreshNotifications()])
    showLoginModal.value = false
    return res.user
  }

  async function recharge(amount: 100 | 500 | 2000, note?: string) {
    if (!user.value) return
    if (isOfflineDemoSession.value) {
      user.value.credits_balance += amount
      creditSummary.value.balance = user.value.credits_balance
      creditSummary.value.transactions.unshift({
        id: Date.now(),
        delta: amount,
        balance_after: user.value.credits_balance,
        tx_type: 'mock_recharge',
        description: `${note || '模拟充值'}（+${amount}）`,
        created_at: new Date().toISOString(),
      })
      return
    }
    const summary = await apiMockRecharge(amount, note)
    creditSummary.value = summary
    user.value.credits_balance = summary.balance
    await refreshNotifications()
  }

  function deductLocalDemoCredits(cost: number, desc: string) {
    if (!user.value) return
    user.value.credits_balance = Math.max(0, user.value.credits_balance - cost)
    creditSummary.value.balance = user.value.credits_balance
    creditSummary.value.transactions.unshift({
      id: Date.now(),
      delta: -cost,
      balance_after: user.value.credits_balance,
      tx_type: 'task_cost',
      description: desc,
      created_at: new Date().toISOString(),
    })
  }

  function logout() {
    setStoredToken(null)
    user.value = null
    notifications.value = []
    isOfflineDemoSession.value = false
  }

  return {
    theme,
    gisStyle,
    user,
    isOfflineDemoSession,
    showLoginModal,
    initialized,
    creditSummary,
    notifications,
    isAuthenticated,
    role,
    isReviewerOrAdmin,
    isAdmin,
    unreadCount,
    applyTheme,
    toggleTheme,
    setGisStyle,
    toggleGisStyle,
    bootstrap,
    refreshCredits,
    refreshNotifications,
    markRead,
    markAllRead,
    login,
    register,
    recharge,
    deductLocalDemoCredits,
    logout,
  }
})
