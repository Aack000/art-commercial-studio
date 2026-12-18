<script setup lang="ts">
import {
  Bell,
  BookTemplate,
  Brush,
  Coins,
  FolderKanban,
  Home,
  Layers,
  LayoutDashboard,
  LogOut,
  Palette,
  ServerCog,
  ShieldCheck,
  Sparkles,
  UserCircle2,
  Users,
  Workflow,
} from 'lucide-vue-next'
import { computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AlpineGisBackground from '@/components/AlpineGisBackground.vue'
import ThemeToggle from '@/components/ThemeToggle.vue'
import { useAuthStore } from '@/stores/authStore'
import { useStudioStore } from '@/stores/studioStore'

const auth = useAuthStore()
const studio = useStudioStore()
const router = useRouter()
const route = useRoute()

interface SideNavItem {
  key: string
  label: string
  to: string
  icon: typeof Workflow
  badge?: string
}

const sidebarGroups = computed(() => {
  const groups: Array<{ title: string; items: SideNavItem[] }> = [
    {
      title: '精修与创作',
      items: [
        { key: 'pipeline', label: '一条龙精修流程', to: '/app/pipeline', icon: Workflow, badge: '全流程' },
        { key: 't2i', label: '自然语言文生图', to: '/app/studio?mode=t2i', icon: Sparkles },
        { key: 'coloring', label: '线稿上色与配色', to: '/app/studio?mode=coloring', icon: Palette },
        { key: 'inpaint', label: '局部 / 指令精修', to: '/app/studio?mode=inpaint', icon: Brush },
        { key: 'turnaround', label: '角色直出三视图', to: '/app/studio?mode=turnaround', icon: Users },
        { key: 'style_transfer', label: '多画风改造', to: '/app/studio?mode=style_transfer', icon: Layers },
      ],
    },
    {
      title: '个人资产与账户',
      items: [
        { key: 'projects', label: '项目与版本树', to: '/app/projects', icon: FolderKanban },
        { key: 'templates', label: '素材与预设模板', to: '/app/templates', icon: BookTemplate },
        { key: 'credits', label: '账户余额与账单', to: '/app/credits', icon: Coins },
      ],
    },
  ]

  if (auth.isReviewerOrAdmin) {
    groups.push({
      title: '业务审核治理',
      items: [
        { key: 'audit', label: '人工复审与审批台', to: '/app/audit', icon: ShieldCheck },
      ],
    })
  }

  if (auth.isAdmin) {
    groups.push({
      title: '系统管理与运维',
      items: [
        { key: 'admin', label: '账号与权限管理', to: '/app/admin', icon: Users },
        { key: 'ops', label: '算力运维与审计', to: '/app/ops', icon: ServerCog },
      ],
    })
  }

  return groups
})

const currentHeaderTitle = computed(() => {
  if (route.path === '/app/studio') {
    const m = String(route.query.mode || studio.taskMode)
    const map: Record<string, string> = {
      t2i: '自然语言文生图',
      coloring: '线稿上色与配色',
      inpaint: '局部 / 指令精修',
      turnaround: '角色直出三视图',
      style_transfer: '多画风改造',
    }
    return map[m] || '独立创作与精修工作台'
  }
  return String(route.meta.title || '工作台')
})

const roleNameMap: Record<string, string> = {
  user: '用户',
  reviewer: '审核',
  admin: '管理员',
}

function isNavActive(item: SideNavItem): boolean {
  if (item.to.includes('?mode=')) {
    const mode = item.to.split('?mode=')[1]
    return route.path === '/app/studio' && String(route.query.mode || studio.taskMode) === mode
  }
  return route.path === item.to
}

onMounted(() => {
  studio.refreshStatus()
  auth.refreshCredits()
  auth.refreshNotifications()
})

function handleLogout() {
  auth.logout()
  studio.showToast('已安全退出登录')
  router.push('/login')
}
</script>

<template>
  <div class="workspace-root">
    <AlpineGisBackground variant="workspace" />

    <!-- 传统精简顶部栏（仅放工作台、消息通知、余额、昼夜切换、个人中心与退出，不塞一条龙） -->
    <header class="ws-header glass-strong">
      <div class="header-left">
        <RouterLink to="/" class="brand-compact" title="返回门户主页">
          <span class="brand-badge"><Brush :size="15" /></span>
          <span class="brand-title display-title">画稿精修台</span>
        </RouterLink>
        <span class="sep">/</span>
        <span class="current-title">{{ currentHeaderTitle }}</span>
      </div>

      <div class="header-right">
        <RouterLink to="/app/studio?mode=t2i" class="btn btn-ghost head-link">
          <LayoutDashboard :size="16" />
          <span>工作台</span>
        </RouterLink>

        <RouterLink to="/app/credits" class="balance-pill mono" title="查看账户余额与账单明细">
          <Coins :size="15" />
          <span>余额</span>
          <strong>{{ auth.user?.credits_balance ?? 0 }}</strong>
        </RouterLink>

        <RouterLink to="/app/notifications" class="btn btn-ghost icon-bell" title="消息通知中心">
          <Bell :size="17" />
          <span v-if="auth.unreadCount > 0" class="unread-dot">{{ auth.unreadCount }}</span>
        </RouterLink>

        <ThemeToggle />

        <RouterLink to="/app/profile" class="profile-pill" title="个人中心">
          <UserCircle2 :size="18" />
          <span class="p-name">{{ auth.user?.display_name }}</span>
          <span class="badge brand p-role">{{ roleNameMap[auth.role] }}</span>
        </RouterLink>

        <RouterLink to="/" class="btn btn-ghost icon-only" title="返回门户页">
          <Home :size="16" />
        </RouterLink>

        <button class="btn btn-ghost icon-only" title="退出登录" @click="handleLogout">
          <LogOut :size="16" />
        </button>
      </div>
    </header>

    <div class="ws-main">
      <!-- 左侧固定功能侧边栏（一条龙精修流程与各专业模块平级并列） -->
      <aside class="ws-sidebar glass-panel">
        <div class="side-scroll">
          <div v-for="grp in sidebarGroups" :key="grp.title" class="side-group">
            <div class="side-group-title">{{ grp.title }}</div>
            <RouterLink
              v-for="item in grp.items"
              :key="item.key"
              :to="item.to"
              class="side-item"
              :class="{ active: isNavActive(item) }"
            >
              <component :is="item.icon" :size="17" class="side-icon" />
              <span class="side-label">{{ item.label }}</span>
              <span v-if="item.badge" class="side-badge">{{ item.badge }}</span>
            </RouterLink>
          </div>
        </div>

        <div class="side-footer">
          <div class="engine-mini">
            <span class="badge" :class="studio.systemStatus.comfyuiOnline ? 'ok' : 'warn'">
              <span class="status-dot"></span>
              {{ studio.systemStatus.comfyuiOnline ? '本地 2.1 在线' : '本地 2.1 待启' }}
            </span>
            <span class="mono route-mini">{{ studio.systemStatus.engineRouteMode }}</span>
          </div>
        </div>
      </aside>

      <!-- 右侧主业务内容区 -->
      <div class="ws-content">
        <RouterView />
      </div>
    </div>
  </div>
</template>

<style scoped>
.workspace-root {
  position: relative;
  height: 100vh;
  width: 100vw;
  display: flex;
  flex-direction: column;
  padding: 12px;
  gap: 12px;
  overflow: hidden;
}

.ws-header {
  position: relative;
  z-index: 20;
  height: 62px;
  padding: 0 20px;
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  flex-shrink: 0;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.brand-compact {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  font-size: 17px;
  font-weight: 700;
}

.brand-badge {
  width: 30px;
  height: 30px;
  border-radius: 9px;
  background: var(--brand);
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
}

.sep {
  color: var(--text-muted);
}

.current-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.head-link {
  padding: 7px 12px;
  font-size: 14px;
}

.balance-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 13px;
  border-radius: var(--radius-pill);
  border: 1px solid var(--border-hair);
  background: var(--glass-subtle);
  font-size: 13.5px;
  color: var(--brand);
}

.balance-pill:hover {
  border-color: var(--brand);
}

.icon-bell {
  position: relative;
  width: 38px;
  height: 38px;
  padding: 0;
  border-radius: 50%;
}

.unread-dot {
  position: absolute;
  top: 4px;
  right: 4px;
  min-width: 17px;
  height: 17px;
  padding: 0 4px;
  border-radius: 999px;
  background: var(--danger);
  color: #fff;
  font-size: 10.5px;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.profile-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 5px 10px;
  border-radius: var(--radius-pill);
  border: 1px solid var(--border-hair);
  background: var(--glass-subtle);
  font-size: 13.5px;
}

.profile-pill:hover {
  border-color: var(--brand-ring);
}

.p-name {
  font-weight: 600;
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-role {
  padding: 2px 8px;
  font-size: 11.5px;
}

.icon-only {
  width: 36px;
  height: 36px;
  padding: 0;
  border-radius: 10px;
}

.ws-main {
  position: relative;
  z-index: 10;
  flex: 1;
  min-height: 0;
  display: flex;
  gap: 12px;
  overflow: hidden;
}

.ws-sidebar {
  width: 248px;
  flex-shrink: 0;
  border-radius: 16px;
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}

.side-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 16px 12px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.side-group {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.side-group-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-muted);
  padding: 0 10px 6px;
  letter-spacing: 0.04em;
}

.side-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: var(--radius-md);
  font-size: 14.5px;
  font-weight: 500;
  color: var(--text-secondary);
  transition: all 0.16s ease;
}

.side-item:hover {
  background: var(--glass-subtle);
  color: var(--text-primary);
}

.side-item.active {
  background: var(--brand-soft);
  color: var(--brand);
  font-weight: 600;
}

.side-label {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.side-badge {
  font-size: 11px;
  padding: 2px 7px;
  border-radius: 999px;
  background: var(--brand);
  color: #fff;
  font-weight: 600;
}

.side-footer {
  padding: 12px 14px;
  border-top: 1px solid var(--border-hair);
}

.engine-mini {
  display: flex;
  flex-direction: column;
  gap: 5px;
  align-items: flex-start;
}

.route-mini {
  font-size: 11.5px;
  color: var(--text-muted);
  padding-left: 4px;
}

.ws-content {
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  overflow: hidden;
  border-radius: 16px;
}
</style>
