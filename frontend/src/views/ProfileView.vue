<script setup lang="ts">
import { Coins, ShieldCheck, UserCircle2 } from 'lucide-vue-next'
import ThemeToggle from '@/components/ThemeToggle.vue'
import { useAuthStore } from '@/stores/authStore'

const auth = useAuthStore()

const roleDetail: Record<string, { label: string; desc: string }> = {
  user: { label: '普通用户 (user)', desc: '可使用一条龙精修流程、全部创作修图工具、项目版本树与个人伪余额钱包。' },
  reviewer: { label: '业务审核员 (reviewer · 管理员子角色)', desc: '负责业务侧画作人工复审、额度申请审批与预设模板库维护，不接触底层算力与运维配置。' },
  admin: { label: '系统管理员 (admin · 最高权限含运维)', desc: '拥有全站三角色账号权限分配、底层端云算力运维降级开关、审计日志及全部业务审核兜底权限。' },
}
</script>

<template>
  <section class="page-scroll">
    <div class="page-head glass-strong">
      <div>
        <h1><UserCircle2 :size="22" style="vertical-align: -4px; margin-right: 8px" />个人中心与权限明细</h1>
        <p class="page-sub">查看当前身份权限点、昼夜界面偏好及伪余额账户摘要</p>
      </div>
      <ThemeToggle />
    </div>

    <div v-if="auth.user" class="profile-grid">
      <div class="glass-strong card-pad">
        <h2>账号档案</h2>
        <div class="info-list">
          <div class="info-row"><span>用户署名</span><strong>{{ auth.user.display_name }}</strong></div>
          <div class="info-row"><span>登录账号</span><strong class="mono">@{{ auth.user.username }}</strong></div>
          <div class="info-row"><span>绑定邮箱</span><strong class="mono">{{ auth.user.email }}</strong></div>
          <div class="info-row"><span>当前身份</span><span class="badge brand">{{ roleDetail[auth.user.role]?.label }}</span></div>
          <div class="info-row">
            <span>可用余额</span>
            <RouterLink to="/app/credits" class="badge ok mono">
              <Coins :size="14" /> 余额 {{ auth.user.credits_balance }} →
            </RouterLink>
          </div>
        </div>
        <p class="role-explain">{{ roleDetail[auth.user.role]?.desc }}</p>
      </div>

      <div class="glass-panel card-pad">
        <h2><ShieldCheck :size="18" style="vertical-align: -3px; margin-right: 6px" />当前已分配 RBAC 权限点</h2>
        <p class="perm-tip">后端接口严格基于下列细粒度权限点执行鉴权与业务/运维隔离：</p>
        <div class="perm-tags">
          <span v-for="perm in auth.user.permissions" :key="perm" class="badge mono">{{ perm }}</span>
        </div>

        <div class="theme-pref-box">
          <h3>界面视觉与 GIS 图层主题（门户与工作台全站同步）</h3>
          <div class="pref-row">
            <button
              class="btn"
              :class="{ 'btn-primary': auth.gisStyle === 'v2' }"
              @click="auth.setGisStyle('v2')"
            >
              V2.6 山脊流线 + 香槟金 + TIN（默认）
            </button>
            <button
              class="btn"
              :class="{ 'btn-primary': auth.gisStyle === 'v1' }"
              @click="auth.setGisStyle('v1')"
            >
              V1 地形等高环 + 经纬细网（珍藏主题）
            </button>
          </div>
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
  gap: 14px;
}

.page-head h1 {
  font-size: var(--text-h1);
}

.page-sub {
  font-size: 14.5px;
  color: var(--text-secondary);
  margin-top: 4px;
}

.profile-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
  gap: 16px;
}

.card-pad {
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.card-pad h2 {
  font-size: var(--text-h2);
}

.info-list {
  display: flex;
  flex-direction: column;
}

.info-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 0;
  border-bottom: 1px solid var(--border-hair);
  font-size: 14.5px;
}

.info-row span:first-child {
  color: var(--text-muted);
}

.role-explain {
  font-size: 14px;
  color: var(--text-secondary);
  padding: 12px 14px;
  border-radius: var(--radius-md);
  background: var(--glass-subtle);
}

.perm-tip {
  font-size: 14px;
  color: var(--text-secondary);
}

.perm-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.theme-pref-box {
  margin-top: 10px;
  padding-top: 16px;
  border-top: 1px solid var(--border-hair);
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.theme-pref-box h3 {
  font-size: 16px;
  font-weight: 600;
}

.pref-row {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}
</style>
