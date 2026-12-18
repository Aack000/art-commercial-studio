<script setup lang="ts">
import { CheckCircle2, Coins, ShieldCheck, Sparkles, XCircle } from 'lucide-vue-next'
import { computed, onMounted, ref } from 'vue'
import { apiListCreditRequests, apiReviewCreditRequest } from '@/services/api'
import { useAuthStore } from '@/stores/authStore'
import { useStudioStore } from '@/stores/studioStore'
import type { CreditRequestItem } from '@/types/studio'

const store = useStudioStore()
const auth = useAuthStore()

const activeSubTab = ref<'artworks' | 'credits'>('artworks')
const selectedAuditId = ref<number>(store.auditReports[0]?.id ?? 501)
const reviewComment = ref<string>('')
const creditRequests = ref<CreditRequestItem[]>([])

const activeReport = computed(
  () => store.auditReports.find((r) => r.id === selectedAuditId.value) ?? store.auditReports[0],
)

async function loadCreditRequests() {
  if (auth.isOfflineDemoSession) return
  try {
    creditRequests.value = await apiListCreditRequests()
  } catch {
    // ignore
  }
}

onMounted(loadCreditRequests)

function humanTag(status: string) {
  if (status === 'approved') return { text: '人工复审通过', cls: 'ok' }
  if (status === 'rejected') return { text: '人工驳回修改', cls: 'danger' }
  return { text: '待人工复审', cls: 'warn' }
}

function handleDecision(decision: 'approved' | 'rejected') {
  if (!activeReport.value) return
  store.decideAudit(activeReport.value.id, decision, reviewComment.value)
  reviewComment.value = ''
}

async function handleReviewCreditReq(req: CreditRequestItem, decision: 'approved' | 'rejected') {
  try {
    const updated = await apiReviewCreditRequest(
      req.id,
      decision,
      decision === 'approved' ? '符合创作使用场景，准予发放' : '申请理由不足，请补充说明',
    )
    Object.assign(req, updated)
    store.showToast(decision === 'approved' ? `已批准 ${req.username} 增加余额 +${req.amount}` : '已驳回该额度申请')
  } catch (err) {
    store.showToast(err instanceof Error ? err.message : '审批失败')
  }
}
</script>

<template>
  <section class="audit-root">
    <div class="audit-topbar glass-strong">
      <div>
        <h1><ShieldCheck :size="22" style="vertical-align: -4px; margin-right: 8px" />业务审核与人工复审工作台</h1>
        <p class="sub">审核员（管理员业务子角色）与管理员专属：处理画作人工复审、云端审核兜底与用户额度申请审批</p>
      </div>
      <div class="sub-tabs">
        <button class="btn btn-pill" :class="{ 'btn-primary': activeSubTab === 'artworks' }" @click="activeSubTab = 'artworks'">
          画作人工复审 ({{ store.auditReports.length }})
        </button>
        <button class="btn btn-pill" :class="{ 'btn-primary': activeSubTab === 'credits' }" @click="activeSubTab = 'credits'; loadCreditRequests()">
          <Coins :size="15" />
          <span>额度申请审批 ({{ creditRequests.filter((r) => r.status === 'pending').length }})</span>
        </button>
      </div>
    </div>

    <!-- 子视图 1：画作人工复审 -->
    <div v-if="activeSubTab === 'artworks'" class="audit-layout">
      <aside class="audit-queue glass-panel">
        <div class="queue-header">待复审画作队列</div>
        <div class="queue-list">
          <button
            v-for="item in store.auditReports"
            :key="item.id"
            class="queue-card"
            :class="{ active: item.id === activeReport.id }"
            @click="selectedAuditId = item.id"
          >
            <img :src="item.imageUrl" :alt="item.projectTitle" class="q-thumb" />
            <div class="q-meta">
              <div class="q-title">{{ item.projectTitle }}</div>
              <div class="q-ver">{{ item.versionLabel }}</div>
              <span class="badge" :class="humanTag(item.humanStatus).cls">
                {{ humanTag(item.humanStatus).text }}
              </span>
            </div>
          </button>
        </div>
      </aside>

      <div v-if="activeReport" class="audit-detail">
        <div class="detail-grid">
          <div class="art-preview-card glass-strong">
            <img :src="activeReport.imageUrl" :alt="activeReport.versionLabel" />
            <div class="preview-caption">
              <strong>{{ activeReport.projectTitle }} · {{ activeReport.versionLabel }}</strong>
              <span class="mono">{{ activeReport.createdAt }}</span>
            </div>
          </div>

          <div class="decision-pane">
            <div class="box-panel glass-strong">
              <div class="vlm-head">
                <span class="badge brand mono"><Sparkles :size="13" /> {{ activeReport.aiModel }}</span>
                <span class="badge" :class="humanTag(activeReport.humanStatus).cls">
                  {{ humanTag(activeReport.humanStatus).text }}
                </span>
              </div>

              <div class="metrics-row">
                <div class="metric"><span>构图</span><strong class="mono">{{ activeReport.scores.composition }}</strong></div>
                <div class="metric"><span>色彩</span><strong class="mono">{{ activeReport.scores.color_harmony }}</strong></div>
                <div class="metric"><span>结构</span><strong class="mono">{{ activeReport.scores.anatomy_structure }}</strong></div>
                <div class="metric"><span>交付度</span><strong class="mono">{{ activeReport.scores.commercial_readiness }}</strong></div>
              </div>

              <div class="section-caption"><span>云端 AI 合规与修改建议</span></div>
              <ul class="ai-tips">
                <li v-for="(s, i) in activeReport.suggestions" :key="i">{{ i + 1 }}. {{ s }}</li>
              </ul>
            </div>

            <div class="box-panel glass-strong">
              <div class="section-caption"><span>人工复审裁决（RBAC 权限校验）</span></div>
              <p v-if="activeReport.reviewerComment" class="existing-comment">
                上次复审批注：{{ activeReport.reviewerComment }}
              </p>
              <textarea
                v-model="reviewComment"
                class="field-textarea"
                placeholder="填写人工复审意见，通过后允许交付，驳回则站内通知用户精修..."
              />
              <div class="decision-actions">
                <button class="btn btn-ok" @click="handleDecision('approved')">
                  <CheckCircle2 :size="16" />
                  <span>复审通过 · 准予交付</span>
                </button>
                <button class="btn btn-danger" @click="handleDecision('rejected')">
                  <XCircle :size="16" />
                  <span>驳回 · 退回修改</span>
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 子视图 2：用户伪余额额度申请审批 -->
    <div v-else class="glass-panel credit-approval-box">
      <table class="std-table">
        <thead>
          <tr>
            <th>单号</th>
            <th>申请用户</th>
            <th>申请额度</th>
            <th>申请事由</th>
            <th>状态</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="req in creditRequests" :key="req.id">
            <td class="mono">#{{ req.id }}</td>
            <td>{{ req.display_name }} <span class="mono muted">@{{ req.username }}</span></td>
            <td class="mono brand-num">+{{ req.amount }}</td>
            <td>{{ req.reason }}</td>
            <td>
              <span class="badge" :class="req.status === 'approved' ? 'ok' : req.status === 'rejected' ? 'danger' : 'warn'">
                {{ req.status === 'approved' ? '已批准入账' : req.status === 'rejected' ? '已驳回' : '待审批' }}
              </span>
            </td>
            <td>
              <div v-if="req.status === 'pending'" class="op-btns">
                <button class="btn btn-ok" @click="handleReviewCreditReq(req, 'approved')">同意发放</button>
                <button class="btn btn-danger" @click="handleReviewCreditReq(req, 'rejected')">驳回</button>
              </div>
              <span v-else class="muted">{{ req.review_note || '已办结' }}</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<style scoped>
.audit-root {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 14px;
  overflow: hidden;
}

.audit-topbar {
  padding: 18px 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.audit-topbar h1 {
  font-size: var(--text-h1);
}

.sub {
  font-size: 14px;
  color: var(--text-secondary);
  margin-top: 4px;
}

.sub-tabs {
  display: flex;
  gap: 10px;
}

.audit-layout {
  flex: 1;
  min-height: 0;
  display: flex;
  gap: 14px;
  overflow: hidden;
}

.audit-queue {
  width: 310px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.queue-header {
  padding: 14px 16px;
  border-bottom: 1px solid var(--border-hair);
  font-size: 15px;
  font-weight: 600;
}

.queue-list {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.queue-card {
  display: flex;
  gap: 10px;
  padding: 10px;
  border-radius: var(--radius-md);
  background: var(--glass-subtle);
  border: 1px solid var(--border-hair);
  text-align: left;
}

.queue-card.active {
  border-color: var(--brand);
  background: var(--brand-soft);
}

.q-thumb {
  width: 60px;
  height: 60px;
  border-radius: var(--radius-sm);
  object-fit: cover;
  flex-shrink: 0;
}

.q-meta {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
}

.q-title {
  font-weight: 600;
  font-size: 14px;
  width: 100%;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.q-ver {
  font-size: 12px;
  color: var(--text-muted);
}

.audit-detail {
  flex: 1;
  overflow-y: auto;
  padding-right: 4px;
}

.detail-grid {
  display: grid;
  grid-template-columns: minmax(300px, 0.92fr) minmax(360px, 1.08fr);
  gap: 16px;
  align-items: start;
}

.art-preview-card {
  padding: 14px;
}

.art-preview-card img {
  width: 100%;
  border-radius: var(--radius-md);
  display: block;
}

.preview-caption {
  padding-top: 12px;
  display: flex;
  justify-content: space-between;
  font-size: 13.5px;
  color: var(--text-secondary);
}

.decision-pane {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.box-panel {
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.vlm-head {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}

.metrics-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
}

.metric {
  padding: 12px 8px;
  border-radius: var(--radius-md);
  background: var(--glass-subtle);
  display: flex;
  flex-direction: column;
  align-items: center;
}

.metric span {
  font-size: 12.5px;
  color: var(--text-muted);
}

.metric strong {
  font-size: 22px;
  color: var(--brand);
}

.ai-tips {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 8px;
  font-size: 14px;
  color: var(--text-secondary);
}

.existing-comment {
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  background: var(--ok-soft);
  color: var(--text-primary);
  font-size: 13.5px;
}

.decision-actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.credit-approval-box {
  flex: 1;
  overflow-y: auto;
  padding: 18px 22px;
}

.brand-num {
  color: var(--brand);
  font-weight: 700;
}

.muted {
  color: var(--text-muted);
  font-size: 13px;
}

.op-btns {
  display: flex;
  gap: 8px;
}
</style>
