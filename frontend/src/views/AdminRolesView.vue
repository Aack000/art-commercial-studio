<script setup lang="ts">
import { Coins, RefreshCw, Shield, UserCog } from 'lucide-vue-next'
import { onMounted, ref } from 'vue'
import {
  apiAdminAdjustCredits,
  apiAdminListUsers,
  apiAdminUpdateRole,
} from '@/services/api'
import { useAuthStore } from '@/stores/authStore'
import { useStudioStore } from '@/stores/studioStore'
import type { UserProfile, UserRole } from '@/types/studio'

const auth = useAuthStore()
const studio = useStudioStore()

const users = ref<UserProfile[]>([])
const loading = ref(false)
const adjustTarget = ref<UserProfile | null>(null)
const adjustDelta = ref<number>(500)
const adjustReason = ref<string>('精修创作体验补贴')

async function loadUsers() {
  loading.value = true
  try {
    if (auth.isOfflineDemoSession) {
      users.value = [
        { id: 1, username: 'user', display_name: '普通用户', email: 'user@studio.local', role: 'user', credits_balance: 1280, is_active: true, permissions: [], unread_notifications: 0, created_at: '2026-12-18' },
        { id: 2, username: 'reviewer', display_name: '业务审核员', email: 'reviewer@studio.local', role: 'reviewer', credits_balance: 500, is_active: true, permissions: [], unread_notifications: 0, created_at: '2026-12-18' },
        { id: 3, username: 'admin', display_name: '系统管理员', email: 'admin@studio.local', role: 'admin', credits_balance: 9999, is_active: true, permissions: [], unread_notifications: 0, created_at: '2026-12-18' },
      ]
      return
    }
    users.value = await apiAdminListUsers()
  } catch (err) {
    studio.showToast(err instanceof Error ? err.message : '加载账号列表失败')
  } finally {
    loading.value = false
  }
}

onMounted(loadUsers)

async function handleRoleChange(u: UserProfile, nextRole: UserRole) {
  if (auth.isOfflineDemoSession) {
    u.role = nextRole
    studio.showToast(`离线演示：已将 ${u.username} 角色调整为 ${nextRole}`)
    return
  }
  try {
    const updated = await apiAdminUpdateRole(u.id, nextRole, u.is_active)
    Object.assign(u, updated)
    studio.showToast(`已更新账号 [${u.username}] 角色为 ${nextRole}`)
  } catch (err) {
    studio.showToast(err instanceof Error ? err.message : '修改角色失败')
  }
}

async function handleToggleActive(u: UserProfile) {
  const nextActive = !u.is_active
  if (auth.isOfflineDemoSession) {
    u.is_active = nextActive
    return
  }
  try {
    const updated = await apiAdminUpdateRole(u.id, u.role, nextActive)
    Object.assign(u, updated)
    studio.showToast(`账号 [${u.username}] 已${nextActive ? '恢复启用' : '停用'}`)
  } catch (err) {
    studio.showToast(err instanceof Error ? err.message : '切换状态失败')
  }
}

async function confirmAdjustCredits() {
  if (!adjustTarget.value) return
  const u = adjustTarget.value
  try {
    if (!auth.isOfflineDemoSession) {
      const updated = await apiAdminAdjustCredits(u.id, adjustDelta.value, adjustReason.value)
      Object.assign(u, updated)
      if (auth.user && auth.user.id === u.id) {
        auth.user.credits_balance = updated.credits_balance
        auth.refreshCredits()
      }
    } else {
      u.credits_balance = Math.max(0, u.credits_balance + adjustDelta.value)
    }
    studio.showToast(`余额调账完成：[${u.username}] 当前余额 ${u.credits_balance}`)
    adjustTarget.value = null
  } catch (err) {
    studio.showToast(err instanceof Error ? err.message : '调账失败')
  }
}
</script>

<template>
  <section class="page-scroll">
    <div class="page-head glass-strong">
      <div>
        <h1><UserCog :size="22" style="vertical-align: -4px; margin-right: 8px" />账号与三层角色权限管理</h1>
        <p class="page-sub">
          管理「用户 (user) / 审核 (reviewer · 管理员业务子角色) / 管理员 (admin · 最高权限含运维)」的授权、启停与余额调账
        </p>
      </div>
      <button class="btn btn-pill" :disabled="loading" @click="loadUsers">
        <RefreshCw :size="15" />
        <span>刷新用户列表</span>
      </button>
    </div>

    <div class="glass-panel table-wrap">
      <div class="section-caption">
        <span><Shield :size="13" style="vertical-align: -2px" /> 全站账号授权清单（受后端 require_roles("admin") 保护）</span>
        <span class="mono">{{ users.length }} ACCOUNTS</span>
      </div>

      <table class="std-table">
        <thead>
          <tr>
            <th>ID</th>
            <th>账号 / 署名</th>
            <th>邮箱</th>
            <th>三层角色授权</th>
            <th>账户余额</th>
            <th>状态</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="u in users" :key="u.id">
            <td class="mono">#{{ u.id }}</td>
            <td>
              <strong>{{ u.display_name }}</strong>
              <div class="mono sub-u">@{{ u.username }}</div>
            </td>
            <td class="mono">{{ u.email }}</td>
            <td>
              <select
                class="field-select role-select"
                :value="u.role"
                :disabled="auth.user?.id === u.id"
                @change="handleRoleChange(u, ($event.target as HTMLSelectElement).value as UserRole)"
              >
                <option value="user">user · 普通用户</option>
                <option value="reviewer">reviewer · 审核（业务子角色）</option>
                <option value="admin">admin · 管理员（最高权限）</option>
              </select>
            </td>
            <td class="mono credit-num">{{ u.credits_balance }}</td>
            <td>
              <span class="badge" :class="u.is_active ? 'ok' : 'danger'">
                {{ u.is_active ? '正常启用' : '已停用' }}
              </span>
            </td>
            <td>
              <div class="op-row">
                <button class="btn" @click="adjustTarget = u; adjustDelta = 500; adjustReason = '精修创作体验补贴'">
                  <Coins :size="14" />
                  <span>余额调账</span>
                </button>
                <button
                  class="btn"
                  :class="u.is_active ? 'btn-danger' : 'btn-ok'"
                  :disabled="auth.user?.id === u.id"
                  @click="handleToggleActive(u)"
                >
                  {{ u.is_active ? '停用' : '恢复' }}
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="adjustTarget" class="modal-mask" @click.self="adjustTarget = null">
      <div class="adjust-dialog glass-strong">
        <h3>为「{{ adjustTarget.display_name }}」调整账户余额</h3>
        <p class="mono muted">当前结余：{{ adjustTarget.credits_balance }}</p>
        <label class="d-field">
          <span>变动额度（正数发放，负数扣减）</span>
          <input v-model.number="adjustDelta" type="number" class="field-input mono" />
        </label>
        <label class="d-field">
          <span>调账事由（写入流水与审计日志）</span>
          <input v-model="adjustReason" type="text" class="field-input" />
        </label>
        <div class="dialog-actions">
          <button class="btn" @click="adjustTarget = null">取消</button>
          <button class="btn btn-primary" @click="confirmAdjustCredits">确认入账</button>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.page-scroll {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.page-head {
  padding: 20px 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.page-head h1 {
  font-size: var(--text-h1);
}

.page-sub {
  font-size: 14.5px;
  color: var(--text-secondary);
  margin-top: 4px;
}

.table-wrap {
  padding: 20px 22px;
}

.sub-u {
  font-size: 12px;
  color: var(--text-muted);
}

.role-select {
  width: 215px;
  padding: 7px 10px;
  font-size: 13.5px;
}

.credit-num {
  font-weight: 700;
  color: var(--brand);
}

.op-row {
  display: flex;
  gap: 8px;
}

.modal-mask {
  position: fixed;
  inset: 0;
  z-index: 300;
  background: rgba(10, 18, 34, 0.54);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
}

.adjust-dialog {
  width: min(440px, 100%);
  padding: 26px;
  border-radius: var(--radius-xl);
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.muted {
  font-size: 13px;
  color: var(--text-muted);
}

.d-field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 14px;
  color: var(--text-secondary);
}

.dialog-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 6px;
}
</style>
