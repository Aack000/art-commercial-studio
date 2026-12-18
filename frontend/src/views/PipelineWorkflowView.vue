<script setup lang="ts">
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Download,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Upload,
} from 'lucide-vue-next'
import { computed, ref } from 'vue'
import { useStudioStore } from '@/stores/studioStore'

const store = useStudioStore()

const steps = [
  { id: 1, title: '需求建单', short: '明确画稿用途与参考' },
  { id: 2, title: '初稿出图', short: '自然语言生成或上传原稿' },
  { id: 3, title: '条件精修', short: '上色/局部重绘/风格调整' },
  { id: 4, title: '云端 AI 审核', short: '合规检测与四维修改建议' },
  { id: 5, title: '按建议精修', short: '一键带入建议继续优化' },
  { id: 6, title: '人工复审', short: '复审员/管理员签核确认' },
  { id: 7, title: '成品交付', short: '导出水印样稿与无损成品' },
]

const activeStep = ref(1)
const briefTitle = ref('轻小说角色精修示例项目')
const briefGoal = ref('希望基于暖阳画室线稿，将背景调整为夜晚霓虹街景并保持人物五官与画架结构完全一致')
const editInstruction = ref('将背景替换为细雨蒙蒙的夜晚霓虹街景，人物发丝补充柔和冷青边缘光')
const refineRounds = ref(1)
const manualReviewState = ref<'pending' | 'approved'>('pending')
const fileRef = ref<HTMLInputElement | null>(null)
const uploadedPreview = ref<string | null>(null)

const currentStepMeta = computed(() => steps.find((s) => s.id === activeStep.value) ?? steps[0])

function onUploadDraft(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (!file) return
  uploadedPreview.value = URL.createObjectURL(file)
  store.setCustomUpload(uploadedPreview.value)
}

async function runStepGenerate() {
  store.taskMode = activeStep.value === 2 ? 't2i' : 'inpaint'
  store.promptText = activeStep.value === 2 ? briefGoal.value : editInstruction.value
  await store.submitStudioTask()
}

function applyAiSuggestionToRefine() {
  editInstruction.value =
    '根据 AI 审核建议优化：在人物发丝边缘补一圈极淡冷青色环境反光，清理画布左上角次要草图线稿，保持人物表情与构图不变'
  refineRounds.value += 1
  activeStep.value = 5
  store.showToast('已自动将 AI 审核建议填入第 5 步精修指令')
}

function submitToHumanReview() {
  manualReviewState.value = 'approved'
  store.showToast('人工复审已通过（演示流），可进入第 7 步完成成品交付')
}

async function exportDeliverable(withWatermark: boolean) {
  const img = new Image()
  img.crossOrigin = 'anonymous'
  img.src = uploadedPreview.value || '/demo/v2_neon_edit.webp'
  await new Promise<void>((resolve) => {
    img.onload = () => resolve()
  })
  const canvas = document.createElement('canvas')
  canvas.width = img.naturalWidth
  canvas.height = img.naturalHeight
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  ctx.drawImage(img, 0, 0)
  if (withWatermark) {
    ctx.save()
    ctx.translate(canvas.width / 2, canvas.height / 2)
    ctx.rotate((-22 * Math.PI) / 180)
    ctx.font = '600 28px sans-serif'
    ctx.fillStyle = 'rgba(255,255,255,0.34)'
    ctx.textAlign = 'center'
    for (let y = -canvas.height; y <= canvas.height; y += 160) {
      ctx.fillText('插画作品精修系统 · 交付样稿', 0, y)
    }
    ctx.restore()
  }
  const a = document.createElement('a')
  a.href = canvas.toDataURL('image/png')
  a.download = `${briefTitle.value}_${withWatermark ? '水印样稿' : '无损成品'}.png`
  a.click()
  store.showToast(withWatermark ? '已导出水印交付样稿' : '已导出无损精修成品图')
}
</script>

<template>
  <section class="pipeline-page">
    <div class="pipe-header glass-strong">
      <div>
        <h1>一条龙插画精修流程</h1>
        <p class="pipe-sub">
          适合新手入门与标准交付的端到端流水线：输入需求 → 初稿 → 条件修改 → 云端 AI 审核 → 回炉精修 → 人工复审 → 成品交付
        </p>
      </div>
      <span class="badge brand mono">STEP 0{{ activeStep }} / 07</span>
    </div>

    <!-- 7 步可视化进度条（点击可自由切换审视） -->
    <div class="stepper glass-panel">
      <button
        v-for="s in steps"
        :key="s.id"
        class="step-node"
        :class="{ active: activeStep === s.id, done: activeStep > s.id }"
        @click="activeStep = s.id"
      >
        <span class="step-num mono">{{ activeStep > s.id ? '✓' : s.id }}</span>
        <div class="step-copy">
          <strong>{{ s.title }}</strong>
          <span>{{ s.short }}</span>
        </div>
      </button>
    </div>

    <!-- 当前步骤交互主舞台 -->
    <div class="stage-grid">
      <div class="stage-card glass-strong">
        <div class="stage-title-row">
          <h2>第 {{ activeStep }} 步 · {{ currentStepMeta.title }}</h2>
          <span class="badge info">{{ currentStepMeta.short }}</span>
        </div>

        <!-- Step 1: 需求建单 -->
        <div v-if="activeStep === 1" class="step-body">
          <label class="f-item">
            <span>作品 / 项目名称</span>
            <input v-model="briefTitle" class="field-input" />
          </label>
          <label class="f-item">
            <span>核心需求与精修目标</span>
            <textarea v-model="briefGoal" class="field-textarea" rows="4" />
          </label>
          <div class="tip-box">
            小贴士：本流程会保留您的每一步中间版本与随机种子，并自动启用防同种子过曝保护。
          </div>
        </div>

        <!-- Step 2: 初稿出图或上传 -->
        <div v-else-if="activeStep === 2" class="step-body">
          <p class="step-desc">选择直接用自然语言生成初稿（消耗余额 10），或上传你已绘制好的线稿/原图作为起点。</p>
          <div class="action-pair">
            <button class="btn btn-primary" @click="runStepGenerate">
              <Sparkles :size="16" />
              <span>生成文生图初稿 (消耗 10)</span>
            </button>
            <button class="btn" @click="fileRef?.click()">
              <Upload :size="16" />
              <span>上传本地原稿 / 线稿</span>
            </button>
            <input ref="fileRef" type="file" accept="image/*" hidden @change="onUploadDraft" />
          </div>
          <div v-if="store.activeTask" class="task-inline">
            <span class="badge brand">{{ store.activeTask.stepLabel }}</span>
            <span class="mono">{{ store.activeTask.progress }}%</span>
          </div>
        </div>

        <!-- Step 3: 条件精修 -->
        <div v-else-if="activeStep === 3" class="step-body">
          <label class="f-item">
            <span>按条件修改指令（支持上色、换背景、调光影、局部细节修正）</span>
            <textarea v-model="editInstruction" class="field-textarea" rows="4" />
          </label>
          <button class="btn btn-primary" @click="runStepGenerate">
            <Sparkles :size="16" />
            <span>提交端云协同精修 (消耗 15 · 自动分配新 Seed)</span>
          </button>
          <div v-if="store.activeTask" class="task-inline">
            <span class="badge brand">{{ store.activeTask.stepLabel }}</span>
            <span class="mono">{{ store.activeTask.progress }}%</span>
          </div>
        </div>

        <!-- Step 4: 云端 AI 审核 -->
        <div v-else-if="activeStep === 4" class="step-body">
          <div class="audit-card-inline">
            <div class="audit-top">
              <span class="badge brand"><ShieldCheck :size="14" /> {{ store.currentAudit.aiModel }}</span>
              <span class="badge warn">AI 建议微调后交付</span>
            </div>
            <div class="score-row">
              <div><span>构图</span><strong class="mono">{{ store.currentAudit.scores.composition }}</strong></div>
              <div><span>色彩</span><strong class="mono">{{ store.currentAudit.scores.color_harmony }}</strong></div>
              <div><span>结构</span><strong class="mono">{{ store.currentAudit.scores.anatomy_structure }}</strong></div>
              <div><span>交付度</span><strong class="mono">{{ store.currentAudit.scores.commercial_readiness }}</strong></div>
            </div>
            <ul class="sug-list">
              <li v-for="(s, i) in store.currentAudit.suggestions" :key="i">{{ i + 1 }}. {{ s }}</li>
            </ul>
          </div>
          <button class="btn btn-primary" @click="applyAiSuggestionToRefine">
            <RefreshCw :size="15" />
            <span>采纳 AI 建议，进入第 5 步回炉精修</span>
          </button>
        </div>

        <!-- Step 5: 按建议继续修改至正常 -->
        <div v-else-if="activeStep === 5" class="step-body">
          <span class="badge info mono">当前精修轮次：第 {{ refineRounds }} 轮（可多次循环直至满意）</span>
          <label class="f-item">
            <span>依据审核建议修订后的精修指令</span>
            <textarea v-model="editInstruction" class="field-textarea" rows="4" />
          </label>
          <div class="action-pair">
            <button class="btn btn-primary" @click="runStepGenerate">
              <Sparkles :size="15" />
              <span>执行本轮精修 (消耗 15)</span>
            </button>
            <button class="btn" @click="activeStep = 4">返回重新 AI 复检</button>
          </div>
        </div>

        <!-- Step 6: 人工复审 -->
        <div v-else-if="activeStep === 6" class="step-body">
          <p class="step-desc">
            若云端 API 未配置、出现异常，或用户对 AI 初审存在异议/需要最终人工把关，系统将自动流转至审核员（`reviewer`）或管理员（`admin`）人工复审队列。
          </p>
          <div class="review-status-box">
            <span class="badge" :class="manualReviewState === 'approved' ? 'ok' : 'warn'">
              {{ manualReviewState === 'approved' ? '人工复审已签核通过' : '等待审核员人工复审' }}
            </span>
            <button v-if="manualReviewState !== 'approved'" class="btn btn-ok" @click="submitToHumanReview">
              <CheckCircle2 :size="15" />
              <span>模拟触发审核通过（进入交付）</span>
            </button>
          </div>
        </div>

        <!-- Step 7: 成品交付 -->
        <div v-else class="step-body">
          <div class="deliver-ok">
            <CheckCircle2 :size="22" />
            <div>
              <strong>恭喜！作品已完成全流程精修与审核</strong>
              <p>所有版本记录、Seed 与消费流水已完整留痕，可直接导出水印样稿或无损原图。</p>
            </div>
          </div>
          <div class="action-pair">
            <button class="btn btn-primary" @click="exportDeliverable(false)">
              <Download :size="16" />
              <span>下载无损精修成品 PNG</span>
            </button>
            <button class="btn" @click="exportDeliverable(true)">
              <Download :size="16" />
              <span>下载带水印交付样稿 PNG</span>
            </button>
          </div>
        </div>

        <div class="stage-nav">
          <button class="btn" :disabled="activeStep === 1" @click="activeStep--">
            <ArrowLeft :size="15" />
            <span>上一步</span>
          </button>
          <button class="btn btn-primary" :disabled="activeStep === 7" @click="activeStep++">
            <span>下一步</span>
            <ArrowRight :size="15" />
          </button>
        </div>
      </div>

      <!-- 右侧实时画稿预览卡 -->
      <div class="preview-card glass-panel">
        <div class="section-caption">
          <span>当前流程作品预览</span>
          <span class="mono">{{ activeStep <= 2 ? 'V1 初稿' : 'V2 精修稿' }}</span>
        </div>
        <div class="preview-box">
          <img
            :src="uploadedPreview || (activeStep <= 2 ? '/demo/v1_sunny.webp' : '/demo/v2_neon_edit.webp')"
            alt="精修预览图"
          />
        </div>
        <div class="preview-meta">
          <strong>{{ briefTitle }}</strong>
          <span class="mono">引擎：ComfyUI · Qwen-Image-2.1 (7B) · 自动防同种子</span>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.pipeline-page {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding-right: 4px;
}

.pipe-header {
  flex-shrink: 0;
  padding: 20px 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.pipe-header h1 {
  font-size: var(--text-h1);
  font-weight: 700;
  margin-bottom: 4px;
}

.pipe-sub {
  font-size: 14.5px;
  color: var(--text-secondary);
}

.stepper {
  flex-shrink: 0;
  padding: 12px;
  display: grid;
  grid-template-columns: repeat(7, minmax(128px, 1fr));
  gap: 8px;
  overflow-x: auto;
  overflow-y: visible;
}

.step-node {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-hair);
  background: var(--glass-subtle);
  text-align: left;
  transition: all 0.16s ease;
}

.step-node.active {
  border-color: var(--brand);
  background: var(--brand-soft);
}

.step-node.done {
  border-color: var(--ok);
}

.step-num {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: var(--glass-strong);
  color: var(--text-secondary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 12.5px;
  font-weight: 700;
  flex-shrink: 0;
}

.step-node.active .step-num {
  background: var(--brand);
  color: #fff;
}

.step-node.done .step-num {
  background: var(--ok);
  color: #fff;
}

.step-copy {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.step-copy strong {
  font-size: 14px;
  font-weight: 600;
  white-space: nowrap;
}

.step-copy span {
  font-size: 12.5px;
  color: var(--text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.stage-grid {
  flex-shrink: 0;
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(300px, 0.85fr);
  gap: 14px;
  align-items: start;
}

.stage-card {
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.stage-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.stage-title-row h2 {
  font-size: var(--text-h2);
}

.step-body {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.f-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 14px;
  font-weight: 500;
  color: var(--text-secondary);
}

.step-desc {
  font-size: 15px;
  color: var(--text-secondary);
}

.tip-box {
  padding: 12px 16px;
  border-radius: var(--radius-md);
  background: var(--brand-soft);
  color: var(--brand);
  font-size: 13.5px;
}

.action-pair {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.task-inline {
  padding: 12px 14px;
  border-radius: var(--radius-md);
  background: var(--glass-subtle);
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.audit-card-inline {
  padding: 16px;
  border-radius: var(--radius-md);
  background: var(--glass-subtle);
  border: 1px solid var(--border-hair);
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.audit-top {
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
}

.score-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
}

.score-row div {
  padding: 10px;
  border-radius: var(--radius-sm);
  background: var(--glass-strong);
  display: flex;
  flex-direction: column;
  align-items: center;
}

.score-row span {
  font-size: 12.5px;
  color: var(--text-muted);
}

.score-row strong {
  font-size: 20px;
  color: var(--brand);
}

.sug-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 8px;
  font-size: 14px;
  color: var(--text-secondary);
}

.review-status-box {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 16px;
  border-radius: var(--radius-md);
  background: var(--glass-subtle);
  flex-wrap: wrap;
}

.deliver-ok {
  display: flex;
  gap: 12px;
  padding: 16px;
  border-radius: var(--radius-md);
  background: var(--ok-soft);
  color: var(--ok);
}

.deliver-ok p {
  font-size: 13.5px;
  color: var(--text-secondary);
  margin-top: 3px;
}

.stage-nav {
  padding-top: 14px;
  border-top: 1px solid var(--border-hair);
  display: flex;
  justify-content: space-between;
}

.preview-card {
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.preview-box {
  border-radius: var(--radius-md);
  overflow: hidden;
  border: 1px solid var(--border-hair);
}

.preview-box img {
  width: 100%;
  display: block;
}

.preview-meta {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.preview-meta strong {
  font-size: 16px;
}

.preview-meta span {
  font-size: 12.5px;
  color: var(--text-muted);
}

@media (max-width: 980px) {
  .stage-grid {
    grid-template-columns: 1fr;
  }
}
</style>
