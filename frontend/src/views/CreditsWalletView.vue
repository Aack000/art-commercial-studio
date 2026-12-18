<script setup lang="ts">
import { Coins, PlusCircle, ReceiptText, Send } from 'lucide-vue-next'
import { onMounted, ref } from 'vue'
import AlpineGlassCard from '@/components/AlpineGlassCard.vue'
import { apiListCreditRequests, apiSubmitCreditRequest } from '@/services/api'
import { useAuthStore } from '@/stores/authStore'
import { useStudioStore } from '@/stores/studioStore'
import type { CreditRequestItem } from '@/types/studio'

const auth = useAuthStore()
const studio = useStudioStore()
const busyAmount = ref<number | null>(null)
const applyAmount = ref(300)
const applyReason = ref('本周插画精修与角色三视图生成测试，申请补充账户余额')
const myRequests = ref<CreditRequestItem[]>([])

const rechargePacks: Array<{ amount: 100 | 500 | 2000; tag: string; title: string; desc: string }> = [
  { amount: 100, tag: 'PACK · 01', title: '轻量体验包', desc: '约可完成 6~10 次插画生图或精修（演示伪余额）' },
  { amount: 500, tag: 'PACK · 02', title: '常用精修包', desc: '适合完整单幅作品多版本精修与上色配色试稿' },
  { amount: 2000, tag: 'PACK · 03', title: '全套创作包', desc: '满足连续三视图设定、多画风改造与一条龙演练' },
]

const txLabelMap: Record<string, { text: string; cls: string }> = {
  signup_bonus: { text: '注册赠金', cls: 'ok' },
  mock_recharge: { text: '模拟充值', cls: 'info' },
  task_cost: { text: '任务扣费', cls: 'danger' },
  task_refund: { text: '异常退费', cls: 'ok' },
  admin_adjust: { text: '审批/调账', cls: 'warn' },
}

async function loadRequests() {
  if (auth.isOfflineDemoSession) return
  try {
    myRequests.value = await apiListCreditRequests()
  } catch {
    // ignore
  }
}

onMounted(() => {
  auth.refreshCredits()
  loadRequests()
})

async function handleRecharge(amount: 100 | 500 | 2000, title: string) {
  busyAmount.value = amount
  try {
    await auth.recharge(amount, title)
    studio.showToast(`模拟充值成功：余额已增加 +${amount}`)
  } catch (err) {
    studio.showToast(err instanceof Error ? err.message : '模拟充值失败')
  } finally {
    busyAmount.value = null
  }
}

async function handleApply() {
  if (applyReason.value.trim().length < 4) {
    studio.showToast('请填写不少于 4 个字的申请理由')
    return
  }
  try {
    await apiSubmitCreditRequest(applyAmount.value, applyReason.value)
    studio.showToast('额度申请已提交，等待审核员或管理员审批入账')
    await loadRequests()
  } catch (err) {
    studio.showToast(err instanceof Error ? err.message : '提交申请失败')
  }
}
</script>

<template>
  <section class="page-scroll">
    <div class="page-head glass-strong">
      <div>
        <h1>账户伪余额与消费账单</h1>
        <p class="page-sub">
          每次生图与精修均自动计算扣费；任务异常由运维中止时自动原路退费，支持模拟充值与正规额度申请审批流。
        </p>
      </div>

      <div class="balance-card">
        <span class="mono b-label">当前可用余额 · @{{ auth.user?.username }}</span>
        <div class="b-val">
          <Coins :size="24" />
          <strong class="mono">{{ auth.user?.credits_balance ?? 0 }}</strong>
        </div>
      </div>
    </div>

    <div class="pack-grid">
      <AlpineGlassCard v-for="pack in rechargePacks" :key="pack.amount" :tag="pack.tag">
        <div class="pack-top">
          <h3>{{ pack.title }}</h3>
          <strong class="mono pack-amt">+{{ pack.amount }}</strong>
        </div>
        <p class="pack-desc">{{ pack.desc }}</p>
        <button
          class="btn btn-primary full"
          :disabled="busyAmount === pack.amount"
          @click="handleRecharge(pack.amount, pack.title)"
        >
          <PlusCircle :size="15" />
          <span>{{ busyAmount === pack.amount ? '入账中...' : `一键模拟充值 +${pack.amount}` }}</span>
        </button>
      </AlpineGlassCard>
    </div>

    <!-- 额度申请审批单 + 计费标准 -->
    <div class="mid-grid">
      <div class="glass-strong box-pad">
        <h2>提交体验额度申请（审核/管理员审批）</h2>
        <div class="apply-row">
          <input v-model.number="applyAmount" type="number" min="50" max="5000" class="field-input mono" style="max-width: 160px" />
          <input v-model="applyReason" class="field-input" placeholder="填写用途与申请理由..." />
          <button class="btn btn-primary" @click="handleApply">
            <Send :size="15" />
            <span>提交申请</span>
          </button>
        </div>
        <div v-if="myRequests.length" class="req-list">
          <div v-for="r in myRequests.slice(0, 4)" :key="r.id" class="req-item">
            <span class="mono">+{{ r.amount }}</span>
            <span class="req-reason">{{ r.reason }}</span>
            <span class="badge" :class="r.status === 'approved' ? 'ok' : r.status === 'rejected' ? 'danger' : 'warn'">
              {{ r.status === 'approved' ? '已通过入账' : r.status === 'rejected' ? '已驳回' : '待审批' }}
            </span>
          </div>
        </div>
      </div>

      <div class="glass-panel box-pad">
        <h2>功能消耗单价表</h2>
        <table class="std-table">
          <thead>
            <tr><th>功能模块</th><th>单次消耗</th></tr>
          </thead>
          <tbody>
            <tr v-for="item in auth.creditSummary.pricing" :key="item.mode">
              <td>{{ item.label }}</td>
              <td class="mono neg">-{{ item.cost }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 流水账本 -->
    <div class="glass-panel box-pad">
      <h2><ReceiptText :size="18" style="vertical-align: -3px; margin-right: 6px" />账户收支流水明细</h2>
      <table class="std-table">
        <thead>
          <tr><th>类型</th><th>变动</th><th>结余</th><th>摘要</th><th>时间</th></tr>
        </thead>
        <tbody>
          <tr v-for="tx in auth.creditSummary.transactions" :key="tx.id">
            <td>
              <span class="badge" :class="txLabelMap[tx.tx_type]?.cls || 'info'">
                {{ txLabelMap[tx.tx_type]?.text || tx.tx_type }}
              </span>
            </td>
            <td class="mono" :class="tx.delta >= 0 ? 'pos' : 'neg'">
              {{ tx.delta >= 0 ? `+${tx.delta}` : tx.delta }}
            </td>
            <td class="mono">{{ tx.balance_after }}</td>
            <td>{{ tx.description }}</td>
            <td class="mono muted">{{ tx.created_at.replace('T', ' ').slice(0, 19) }}</td>
          </tr>
        </tbody>
      </table>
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
  padding-right: 4px;
}

.page-head {
  padding: 22px 26px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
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

.balance-card {
  padding: 14px 20px;
  border-radius: var(--radius-md);
  background: var(--brand-soft);
  border: 1px solid var(--brand-ring);
}

.b-label {
  display: block;
  font-size: 12px;
  color: var(--text-muted);
  margin-bottom: 4px;
}

.b-val {
  display: flex;
  align-items: baseline;
  gap: 8px;
  color: var(--brand);
}

.b-val strong {
  font-size: 32px;
}

.pack-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 16px;
}

.pack-top {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 8px;
}

.pack-top h3 {
  font-size: 18px;
}

.pack-amt {
  color: var(--brand);
  font-size: 16px;
}

.pack-desc {
  font-size: 14px;
  color: var(--text-secondary);
  margin-bottom: 16px;
}

.full {
  width: 100%;
}

.mid-grid {
  display: grid;
  grid-template-columns: 1.35fr 0.85fr;
  gap: 16px;
}

.box-pad {
  padding: 22px 24px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.box-pad h2 {
  font-size: var(--text-h2);
}

.apply-row {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.apply-row .field-input:nth-child(2) {
  flex: 1;
  min-width: 220px;
}

.req-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.req-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 10px 14px;
  border-radius: var(--radius-md);
  background: var(--glass-subtle);
  font-size: 14px;
}

.req-reason {
  flex: 1;
  color: var(--text-secondary);
}

.pos {
  color: var(--ok);
  font-weight: 600;
}

.neg {
  color: var(--danger);
  font-weight: 600;
}

.muted {
  color: var(--text-muted);
  font-size: 13px;
}

@media (max-width: 960px) {
  .mid-grid {
    grid-template-columns: 1fr;
  }
}
</style>
