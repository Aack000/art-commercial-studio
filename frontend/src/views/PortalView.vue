<script setup lang="ts">
import {
  ArrowUp,
  ArrowUpRight,
  Brush,
  Cpu,
  Layers,
  LogIn,
  Palette,
  ShieldCheck,
  Sparkles,
  Workflow,
} from 'lucide-vue-next'
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import AlpineGisBackground from '@/components/AlpineGisBackground.vue'
import AlpineGlassCard from '@/components/AlpineGlassCard.vue'
import ThemeToggle from '@/components/ThemeToggle.vue'
import { useAuthStore } from '@/stores/authStore'
import { useStudioStore } from '@/stores/studioStore'
import type { TaskMode } from '@/types/studio'

const auth = useAuthStore()
const studio = useStudioStore()
const router = useRouter()

const isScrolled = ref(false)
const heroPrompt = ref('')
const selectedTag = ref<TaskMode | 'pipeline'>('pipeline')

const quickModes: Array<{ id: TaskMode | 'pipeline'; label: string; icon: typeof Workflow; hint: string }> = [
  { id: 'pipeline', label: '一条龙精修流程', icon: Workflow, hint: '输入你的画稿需求或精修目标，系统将引导完成「初稿 → 精修 → AI 审核 → 人工复审 → 交付」全流程…' },
  { id: 't2i', label: '自然语言文生图', icon: Sparkles, hint: '描述角色、场景、光影与画风，例如：暖阳画室里的少女插画师，干净清透赛璐璐上色，单人构图…' },
  { id: 'coloring', label: '线稿上色与配色', icon: Palette, hint: '描述配色方案与上色质感，例如：保留原线稿轮廓，按冰川蓝与暖米色板完成赛璐璐二分上色…' },
  { id: 'turnaround', label: '角色直出三视图', icon: Layers, hint: '描述角色外观与服饰细节，自动生成正/侧/背一致的角色三视图设定表…' },
  { id: 'inpaint', label: '局部 / 指令精修', icon: Brush, hint: '输入修改指令，例如：将背景替换为细雨夜晚的霓虹街景，保持人物表情与前景构图不变…' },
]

const systemModules = [
  {
    tag: '01 · END-TO-END WORKFLOW',
    title: '一条龙精修全流程与独立工具并行',
    desc: '侧边栏既提供“需求 → 生图 → 条件修改 → AI 审核 → 精修 → 复审 → 交付”的一条龙引导模块，也平列文生图、线稿上色、局部重绘、三视图与多画风独立工具，新手与专业创作者各取所需。',
    icon: Workflow,
  },
  {
    tag: '02 · HYBRID EDGE-CLOUD ENGINE',
    title: '端云协同推理与应急 API 故障转移',
    desc: '本地采用 ComfyUI Headless + Qwen-Image-2.1 (7B) 作为主力引擎（44~48s/张），内置单卡互斥队列防 OOM；本地算力异常时支持自动熔断或管理员一键切至云端 API 补救。',
    icon: Cpu,
  },
  {
    tag: '03 · MULTIMODAL AUDIT & REVIEW',
    title: '云端多模态审核建议与人工复审闭环',
    desc: '通过云端视觉大模型完成合规检测、构图/色彩/结构四维评分与可执行修改建议，不占用本地显存；未配置 API 或触发预警时自动转入审核员人工复审队列。',
    icon: ShieldCheck,
  },
  {
    tag: '04 · RBAC & VIRTUAL BALANCE',
    title: '三层角色权限与全链路余额账本',
    desc: '支持用户、审核（管理员业务子角色）与管理员（含底层算力运维）三层权限，覆盖任务预扣费、异常自动退费、额度申请审批、站内消息与审计日志。',
    icon: Layers,
  },
]

function onScroll() {
  isScrolled.value = window.scrollY > 36
}

onMounted(() => {
  window.addEventListener('scroll', onScroll, { passive: true })
  onScroll()
})

onBeforeUnmount(() => {
  window.removeEventListener('scroll', onScroll)
})

function handleLaunch() {
  if (heroPrompt.value.trim()) {
    studio.promptText = heroPrompt.value.trim()
  }
  const target =
    selectedTag.value === 'pipeline'
      ? '/app/pipeline'
      : `/app/studio?mode=${selectedTag.value}`

  if (auth.isAuthenticated) {
    router.push(target)
  } else {
    router.push({ path: '/login', query: { redirect: target } })
  }
}
</script>

<template>
  <div class="portal-root">
    <AlpineGisBackground variant="portal" />

    <!-- 顶格无边界融入雪山背景 -> 下拉丝滑变形为居中大圆角悬浮磨砂条 -->
    <header class="morph-header" :class="{ scrolled: isScrolled }">
      <RouterLink to="/" class="brand-link">
        <span class="brand-mark">
          <Brush :size="16" />
        </span>
        <span class="brand-name serif">画稿精修台</span>
      </RouterLink>

      <div class="header-right">
        <a href="#features" class="nav-anchor">系统能力</a>
        <ThemeToggle />
        <RouterLink
          v-if="auth.isAuthenticated"
          to="/app/pipeline"
          class="btn btn-primary btn-pill nav-btn"
        >
          进入工作台
          <ArrowUpRight :size="15" />
        </RouterLink>
        <RouterLink
          v-else
          to="/login"
          class="btn btn-primary btn-pill nav-btn"
        >
          <LogIn :size="15" />
          <span>登录 / 注册</span>
        </RouterLink>
      </div>
    </header>

    <!-- 首屏中央：雪山留白 + 宽敞高透雾面交互框 -->
    <main class="portal-content">
      <section class="hero-stage">
        <div class="hero-notice glass-panel">
          <span class="badge brand">端云协同</span>
          <span class="notice-text">基于多模态大模型与端云协同的插画作品精修系统</span>
        </div>

        <h1 class="hero-title serif">从线稿到交付，一站式插画精修</h1>
        <p class="hero-subtitle">
          本地 Qwen-Image-2.1 负责高速生图与指令精修 · 云端多模态模型协同审核与人工复审闭环
        </p>

        <!-- 宽敞高透明磨砂气泡互动输入框 -->
        <div class="pseudo-input-box glass-strong">
          <textarea
            v-model="heroPrompt"
            class="pseudo-textarea"
            rows="3"
            :placeholder="quickModes.find((m) => m.id === selectedTag)?.hint"
            @keydown.enter.exact.prevent="handleLaunch"
          />
          <div class="pseudo-bottom">
            <div class="pseudo-tags">
              <button
                v-for="m in quickModes"
                :key="m.id"
                type="button"
                class="tag-pill"
                :class="{ active: selectedTag === m.id }"
                @click="selectedTag = m.id"
              >
                <component :is="m.icon" :size="14" />
                <span>{{ m.label }}</span>
              </button>
            </div>
            <button
              type="button"
              class="send-circle"
              title="携带当前意图进入系统"
              @click="handleLaunch"
            >
              <ArrowUp :size="20" />
            </button>
          </div>
        </div>

        <!-- 简洁入口胶囊 -->
        <div class="entry-capsules">
          <button class="capsule-btn glass-panel" @click="selectedTag = 'pipeline'; handleLaunch()">
            <Workflow :size="15" />
            <span>开始一条龙精修流程</span>
          </button>
          <RouterLink
            :to="auth.isAuthenticated ? '/app/studio?mode=t2i' : '/login'"
            class="capsule-btn glass-panel"
          >
            <LogIn :size="15" />
            <span>{{ auth.isAuthenticated ? '打开独立精修工作台' : '前往账号登录与注册' }}</span>
          </RouterLink>
        </div>
      </section>

      <!-- 下拉展示区：标准化 3D 动态磨砂卡片 -->
      <section id="features" class="features-section">
        <div class="sec-header">
          <h2 class="serif">系统架构与核心功能模块</h2>
          <p>
            面向插画创作与精修交付的端云协同全栈平台，涵盖多模态生成、局部精修、云端审核建议、人工复审与三层权限治理。
          </p>
        </div>

        <div class="cards-grid">
          <AlpineGlassCard v-for="mod in systemModules" :key="mod.tag" :tag="mod.tag">
            <div class="mod-icon">
              <component :is="mod.icon" :size="20" />
            </div>
            <h3 class="mod-title">{{ mod.title }}</h3>
            <p class="mod-desc">{{ mod.desc }}</p>
          </AlpineGlassCard>
        </div>
      </section>
    </main>

    <footer class="portal-footer">
      <div class="footer-inner glass-panel">
        <div class="footer-brand">
          <span class="brand-mark sm"><Brush :size="13" /></span>
          <span>基于多模态大模型与端云协同的插画作品精修系统</span>
        </div>
        <div class="footer-links mono">
          <span>LOCAL · COMFYUI + QWEN-IMAGE-2.1</span>
          <span>CLOUD · BAILIAN VLM & FALLBACK</span>
        </div>
      </div>
    </footer>
  </div>
</template>

<style scoped>
.portal-root {
  position: relative;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

/* 滚动变形顶栏（使用 margin: 0 auto 居中，无 transform，使预烘焙磨砂贴图 100% 像素对齐） */
.morph-header {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  margin: 0 auto;
  width: 100%;
  max-width: 100%;
  z-index: 60;
  padding: 20px 40px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border: 1px solid transparent;
  background-color: transparent;
  border-radius: 0;
  transition:
    top 0.3s cubic-bezier(0.22, 1, 0.36, 1),
    max-width 0.3s cubic-bezier(0.22, 1, 0.36, 1),
    width 0.3s cubic-bezier(0.22, 1, 0.36, 1),
    padding 0.3s cubic-bezier(0.22, 1, 0.36, 1),
    border-radius 0.3s cubic-bezier(0.22, 1, 0.36, 1),
    background-color 0.24s ease,
    box-shadow 0.24s ease;
}

.morph-header.scrolled {
  top: 14px;
  max-width: 880px;
  width: calc(100% - 32px);
  padding: 9px 20px;
  background-color: var(--glass-pill);
  background-image: linear-gradient(135deg, var(--glass-strong-hi), var(--glass-strong-lo)), var(--bg-frost-url);
  background-size: cover;
  background-position: center bottom;
  background-attachment: fixed;
  border-color: var(--border-glass);
  border-radius: var(--radius-pill);
  box-shadow: var(--shadow-float);
}

.brand-link {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  font-size: 18.5px;
  font-weight: 700;
  letter-spacing: 0.04em;
}

.brand-mark {
  width: 32px;
  height: 32px;
  border-radius: 10px;
  background: var(--brand);
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 12px rgba(37, 99, 235, 0.28);
}

.brand-mark.sm {
  width: 24px;
  height: 24px;
  border-radius: 7px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.nav-anchor {
  font-size: 14.5px;
  font-weight: 500;
  color: var(--text-secondary);
  padding: 6px 10px;
}

.nav-anchor:hover {
  color: var(--brand);
}

.nav-btn {
  padding: 8px 18px;
}

/* 主体容器 */
.portal-content {
  position: relative;
  z-index: 2;
  max-width: 1120px;
  width: 100%;
  margin: 0 auto;
  padding: 0 24px 80px;
}

.hero-stage {
  min-height: 92vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding-top: 78px;
  padding-bottom: 44px;
  text-align: center;
}

.hero-notice {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 6px 18px 6px 8px;
  border-radius: var(--radius-pill);
  margin-bottom: 22px;
  flex-wrap: wrap;
  justify-content: center;
}

.notice-text {
  font-size: 14px;
  color: var(--text-secondary);
  font-weight: 500;
}

.hero-title {
  font-size: var(--text-hero);
  font-weight: 700;
  letter-spacing: 0.05em;
  line-height: 1.24;
  margin-bottom: 14px;
  color: var(--text-primary);
}

.hero-subtitle {
  font-size: 16px;
  color: var(--text-secondary);
  max-width: 680px;
  margin-bottom: 30px;
  font-weight: 400;
}

/* 宽敞高透磨砂气泡输入框 */
.pseudo-input-box {
  width: 100%;
  max-width: 880px;
  min-height: 188px;
  border-radius: 28px;
  padding: 24px 26px 18px;
  box-shadow: var(--shadow-float);
  text-align: left;
  margin-bottom: 24px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.pseudo-textarea {
  width: 100%;
  border: none;
  background: transparent;
  outline: none;
  resize: none;
  font-size: 16.5px;
  line-height: 1.7;
  color: var(--text-primary);
  margin-bottom: 16px;
}

.pseudo-textarea::placeholder {
  color: var(--text-muted);
}

.pseudo-bottom {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.pseudo-tags {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.tag-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 15px;
  border-radius: var(--radius-pill);
  font-size: 13.5px;
  font-weight: 500;
  border: 1px solid var(--border-hair);
  background: var(--glass-subtle);
  color: var(--text-secondary);
  transition: background-color 0.16s ease, border-color 0.16s ease, color 0.16s ease;
}

.tag-pill:hover {
  border-color: var(--brand-ring);
  background: var(--glass-hover);
  color: var(--text-primary);
}

.tag-pill.active {
  background: var(--brand-soft);
  border-color: var(--brand-ring);
  color: var(--brand);
  font-weight: 600;
}

.send-circle {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: var(--brand);
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 6px 18px rgba(37, 99, 235, 0.34);
  transition: transform 0.16s ease, background-color 0.16s ease;
  flex-shrink: 0;
}

.send-circle:hover {
  background: var(--brand-hover);
  transform: translateY(-2px);
}

.entry-capsules {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  flex-wrap: wrap;
}

.capsule-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 11px 22px;
  border-radius: var(--radius-pill);
  font-size: 14.5px;
  font-weight: 500;
  color: var(--text-primary);
  transition: transform 0.16s ease, border-color 0.16s ease, background-color 0.16s ease;
}

.capsule-btn:hover {
  transform: translateY(-2px);
  border-color: var(--brand-ring);
  background: var(--glass-hover);
  color: var(--brand);
}

/* 下半区 3D 动态卡片 */
.features-section {
  padding-top: 32px;
}

.sec-header {
  text-align: center;
  margin-bottom: 34px;
}

.sec-header h2 {
  font-size: 28px;
  font-weight: 700;
  margin-bottom: 10px;
}

.sec-header p {
  font-size: 15.5px;
  color: var(--text-secondary);
  max-width: 680px;
  margin: 0 auto;
}

.cards-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
}

.mod-icon {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  background: var(--brand-soft);
  color: var(--brand);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 14px;
}

.mod-title {
  font-size: 18px;
  font-weight: 600;
  margin-bottom: 8px;
}

.mod-desc {
  font-size: 14.5px;
  color: var(--text-secondary);
  line-height: 1.75;
}

/* 页脚 */
.portal-footer {
  position: relative;
  z-index: 2;
  padding: 0 24px 28px;
  max-width: 1120px;
  width: 100%;
  margin: auto auto 0;
}

.footer-inner {
  padding: 16px 24px;
  border-radius: var(--radius-pill);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.footer-brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  font-size: 14px;
  font-weight: 500;
}

.footer-links {
  display: flex;
  gap: 18px;
  font-size: 12.5px;
  color: var(--text-muted);
}

@media (max-width: 820px) {
  .cards-grid {
    grid-template-columns: 1fr;
  }
  .morph-header {
    padding: 14px 18px;
  }
  .nav-anchor {
    display: none;
  }
}
</style>
