<script setup lang="ts">
import { ArrowRight, KeyRound, UserPlus } from 'lucide-vue-next'
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/authStore'
import { useStudioStore } from '@/stores/studioStore'

const props = withDefaults(defineProps<{ compact?: boolean }>(), { compact: false })
const emit = defineEmits<{ (e: 'success'): void }>()

const auth = useAuthStore()
const studio = useStudioStore()
const router = useRouter()
const route = useRoute()

const mode = ref<'login' | 'register'>('login')
const username = ref('')
const password = ref('')
const displayName = ref('')
const email = ref('')
const loading = ref(false)
const errorText = ref('')

const testRoles = [
  { user: 'user', label: '普通用户 (user)' },
  { user: 'reviewer', label: '业务审核员 (reviewer)' },
  { user: 'admin', label: '系统管理员 (admin)' },
]

function fillAccount(u: string) {
  mode.value = 'login'
  username.value = u
  password.value = '123456'
  errorText.value = ''
}

async function handleSubmit() {
  errorText.value = ''
  loading.value = true
  try {
    const loggedIn =
      mode.value === 'login'
        ? await auth.login(username.value, password.value)
        : await auth.register({
            username: username.value,
            display_name: displayName.value || username.value,
            email: email.value,
            password: password.value,
          })

    studio.showToast(`登录成功，欢迎 ${loggedIn.display_name}（可用余额 ${loggedIn.credits_balance}）`)
    emit('success')

    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : ''
    if (redirect && redirect.startsWith('/app')) {
      await router.push(redirect)
    } else if (loggedIn.role === 'admin') {
      await router.push('/app/ops')
    } else if (loggedIn.role === 'reviewer') {
      await router.push('/app/audit')
    } else {
      await router.push('/app/pipeline')
    }
  } catch (err) {
    errorText.value = err instanceof Error ? err.message : '认证失败，请核对账号与密码'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-card glass-strong" :class="{ compact }">
    <div class="auth-header">
      <div>
        <h2>{{ mode === 'login' ? '登录系统' : '注册新账号' }}</h2>
        <p class="auth-sub">
          {{ mode === 'login' ? '输入账号与密码进入对应权限工作台' : '新注册账号默认获赠 500 初始余额' }}
        </p>
      </div>
      <div class="mode-switch">
        <button type="button" :class="{ active: mode === 'login' }" @click="mode = 'login'; errorText = ''">登录</button>
        <button type="button" :class="{ active: mode === 'register' }" @click="mode = 'register'; errorText = ''">注册</button>
      </div>
    </div>

    <form class="auth-form" @submit.prevent="handleSubmit">
      <label class="form-field">
        <span>账号或邮箱</span>
        <input
          v-model="username"
          class="field-input"
          required
          autocomplete="username"
          placeholder="请输入账号或邮箱"
        />
      </label>

      <template v-if="mode === 'register'">
        <label class="form-field">
          <span>显示名称</span>
          <input v-model="displayName" class="field-input" placeholder="请输入昵称或姓名" />
        </label>
        <label class="form-field">
          <span>邮箱地址</span>
          <input v-model="email" type="email" class="field-input" required placeholder="name@example.com" />
        </label>
      </template>

      <label class="form-field">
        <span>密码</span>
        <input
          v-model="password"
          type="password"
          class="field-input"
          required
          autocomplete="current-password"
          placeholder="请输入密码"
        />
      </label>

      <p v-if="errorText" class="error-box">{{ errorText }}</p>

      <button type="submit" class="btn btn-primary btn-pill submit-auth" :disabled="loading">
        <KeyRound v-if="mode === 'login'" :size="16" />
        <UserPlus v-else :size="16" />
        <span>{{ loading ? '验证中...' : mode === 'login' ? '登录并进入工作台' : '完成注册（赠 500 余额）' }}</span>
        <ArrowRight :size="16" />
      </button>
    </form>

    <div class="test-hint">
      <span class="hint-label">本地测试账号（初始密码 123456）：</span>
      <div class="hint-links">
        <button
          v-for="item in testRoles"
          :key="item.user"
          type="button"
          class="hint-btn mono"
          @click="fillAccount(item.user)"
        >
          {{ item.label }}
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.auth-card {
  border-radius: var(--radius-xl);
  padding: 32px;
  display: flex;
  flex-direction: column;
  gap: 22px;
}

.auth-card.compact {
  padding: 26px;
}

.auth-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
}

.auth-header h2 {
  font-size: 22px;
  font-weight: 700;
  margin-bottom: 4px;
}

.auth-sub {
  font-size: 14px;
  color: var(--text-muted);
}

.mode-switch {
  display: inline-flex;
  padding: 3px;
  border-radius: var(--radius-pill);
  background: var(--glass-subtle);
  border: 1px solid var(--border-hair);
}

.mode-switch button {
  padding: 6px 14px;
  border-radius: var(--radius-pill);
  font-size: 13.5px;
  color: var(--text-secondary);
}

.mode-switch button.active {
  background: var(--brand);
  color: #fff;
  font-weight: 600;
}

.auth-form {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.form-field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 14px;
  font-weight: 500;
  color: var(--text-secondary);
}

.error-box {
  padding: 10px 14px;
  border-radius: var(--radius-md);
  background: var(--danger-soft);
  color: var(--danger);
  font-size: 13.5px;
}

.submit-auth {
  width: 100%;
  padding: 12px 18px;
  font-size: 15px;
  margin-top: 4px;
}

.test-hint {
  padding-top: 14px;
  border-top: 1px solid var(--border-hair);
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.hint-label {
  font-size: 13px;
  color: var(--text-muted);
}

.hint-links {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.hint-btn {
  padding: 5px 11px;
  border-radius: var(--radius-pill);
  border: 1px solid var(--border-hair);
  background: var(--glass-subtle);
  font-size: 12.5px;
  color: var(--text-secondary);
  transition: border-color 0.15s ease, color 0.15s ease;
}

.hint-btn:hover {
  border-color: var(--brand);
  color: var(--brand);
}
</style>
