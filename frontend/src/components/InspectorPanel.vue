<script setup lang="ts">
import {
  CheckCircle2,
  GitBranch,
  Send,
  ShieldCheck,
  Sparkles,
} from 'lucide-vue-next'
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/authStore'
import { useStudioStore } from '@/stores/studioStore'

const store = useStudioStore()
const auth = useAuthStore()
const router = useRouter()
const rightTab = ref<'versions' | 'audit'>('versions')

const scoreLabels: Array<{ key: keyof typeof store.currentAudit.scores; label: string }> = [
  { key: 'composition', label: '构图布局' },
  { key: 'color_harmony', label: '色彩和谐' },
  { key: 'anatomy_structure', label: '结构细节' },
  { key: 'commercial_readiness', label: '交付就绪度' },
]

function statusLabel(status: string) {
  if (status === 'pass') return 'AI 初审通过'
  if (status === 'warning') return '建议微调'
  if (status === 'reject') return '违规拦截'
  return '待审核'
}

function goAudit() {
  if (auth.isReviewerOrAdmin) {
    router.push('/app/audit')
  } else {
    store.showToast('已将该版本转入人工复审队列，等待审核员处理')
  }
}
</script>

<template>
  <aside class="inspector glass-strong">
    <div class="inspector-tabs">
      <button class="itab" :class="{ active: rightTab === 'versions' }" @click="rightTab = 'versions'">
        <GitBranch :size="15" />
        <span>版本树 ({{ store.currentProject.versions.length }})</span>
      </button>
      <button class="itab" :class="{ active: rightTab === 'audit' }" @click="rightTab = 'audit'">
        <ShieldCheck :size="15" />
        <span>AI 审核建议</span>
      </button>
    </div>

    <div class="inspector-body">
      <template v-if="rightTab === 'versions'">
        <div class="section-caption">
          <span>版本血缘历史</span>
          <span class="mono">LINEAGE</span>
        </div>

        <div class="version-list">
          <button
            v-for="ver in store.currentProject.versions"
            :key="ver.id"
            class="version-card"
            :class="{ active: ver.id === store.currentVersion.id }"
            @click="store.selectVersion(ver.id)"
          >
            <img :src="ver.imageUrl" :alt="ver.title" class="ver-thumb" />
            <div class="ver-info">
              <div class="ver-top">
                <span class="ver-no mono">{{ ver.versionNo }}</span>
                <span class="badge" :class="ver.auditStatus === 'pass' ? 'ok' : 'warn'">
                  {{ statusLabel(ver.auditStatus) }}
                </span>
              </div>
              <div class="ver-title">{{ ver.title }}</div>
              <div class="ver-meta mono">Seed #{{ ver.seed }} · {{ ver.elapsedSeconds }}s</div>
            </div>
          </button>
        </div>

        <div class="prompt-preview-box">
          <div class="section-caption"><span>当前版本提示词</span></div>
          <p class="prompt-text">{{ store.currentVersion.prompt }}</p>
        </div>
      </template>

      <template v-else>
        <div class="audit-banner">
          <div class="audit-head mono">
            <Sparkles :size="14" />
            <span>{{ store.currentAudit.aiModel }}</span>
          </div>
          <span class="badge" :class="store.currentAudit.aiStatus === 'pass' ? 'ok' : 'warn'">
            {{ statusLabel(store.currentAudit.aiStatus) }}
          </span>
        </div>

        <div class="score-grid">
          <div v-for="item in scoreLabels" :key="item.key" class="score-row">
            <div class="score-top">
              <span>{{ item.label }}</span>
              <span class="mono score-num">{{ store.currentAudit.scores[item.key] }}</span>
            </div>
            <div class="score-bar">
              <div class="score-fill" :style="{ width: `${store.currentAudit.scores[item.key]}%` }"></div>
            </div>
          </div>
        </div>

        <div class="suggestions-box">
          <div class="section-caption"><span>AI 修改建议</span></div>
          <ul class="suggestion-list">
            <li v-for="(tip, idx) in store.currentAudit.suggestions" :key="idx">
              <CheckCircle2 :size="14" class="tip-icon" />
              <span>{{ tip }}</span>
            </li>
          </ul>
        </div>

        <button class="btn btn-primary btn-pill full-btn" @click="goAudit">
          <Send :size="15" />
          <span>{{ auth.isReviewerOrAdmin ? '前往人工复审台处理' : '发起人工复审申诉' }}</span>
        </button>
      </template>
    </div>
  </aside>
</template>

<style scoped>
.inspector {
  width: 320px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}

.inspector-tabs {
  display: flex;
  padding: 8px;
  gap: 6px;
  border-bottom: 1px solid var(--border-hair);
}

.itab {
  flex: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 9px 6px;
  border-radius: var(--radius-md);
  font-size: 13.5px;
  font-weight: 500;
  color: var(--text-secondary);
}

.itab.active {
  background: var(--brand-soft);
  color: var(--brand);
  font-weight: 600;
}

.inspector-body {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.version-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.version-card {
  display: flex;
  gap: 10px;
  padding: 10px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-hair);
  background: var(--glass-subtle);
  text-align: left;
  transition: border-color 0.16s ease;
}

.version-card.active {
  border-color: var(--brand);
  background: var(--brand-soft);
}

.ver-thumb {
  width: 58px;
  height: 58px;
  border-radius: var(--radius-sm);
  object-fit: cover;
  flex-shrink: 0;
}

.ver-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.ver-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
}

.ver-no {
  font-weight: 700;
  font-size: 13px;
  color: var(--brand);
}

.ver-title {
  font-size: 13.5px;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ver-meta {
  font-size: 11.5px;
  color: var(--text-muted);
}

.prompt-preview-box,
.score-grid,
.suggestions-box {
  padding: 14px;
  border-radius: var(--radius-md);
  background: var(--glass-subtle);
  border: 1px solid var(--border-hair);
}

.prompt-text {
  font-size: 13.5px;
  color: var(--text-secondary);
  line-height: 1.65;
}

.audit-banner {
  padding: 12px 14px;
  border-radius: var(--radius-md);
  background: var(--brand-soft);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}

.audit-head {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12.5px;
  color: var(--brand);
  font-weight: 600;
}

.score-grid {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.score-top {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  margin-bottom: 5px;
}

.score-num {
  color: var(--brand);
  font-weight: 700;
}

.score-bar {
  height: 5px;
  border-radius: 999px;
  background: var(--glass-strong);
  overflow: hidden;
}

.score-fill {
  height: 100%;
  background: var(--brand);
}

.suggestion-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.suggestion-list li {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 13.5px;
  color: var(--text-secondary);
  line-height: 1.55;
}

.tip-icon {
  color: var(--ok);
  flex-shrink: 0;
  margin-top: 3px;
}

.full-btn {
  width: 100%;
}
</style>
