<script setup lang="ts">
import {
  Brush,
  Coins,
  Layers,
  Palette,
  ShieldAlert,
  Sparkles,
  Users,
  Wand2,
} from 'lucide-vue-next'
import { computed } from 'vue'
import {
  MODE_COSTS,
  PALETTE_PRESETS,
  STYLE_PRESETS,
  useStudioStore,
} from '@/stores/studioStore'
import type { TaskMode } from '@/types/studio'

const store = useStudioStore()

const modeMeta: Record<TaskMode, { label: string; desc: string; icon: typeof Wand2 }> = {
  t2i: { label: '自然语言文生图', desc: '从零生成高精插画初稿', icon: Sparkles },
  coloring: { label: '线稿上色与配色', desc: '保留线稿轮廓并按色板上色', icon: Palette },
  inpaint: { label: '局部 / 指令精修', desc: '涂抹蒙版或指令定向修改', icon: Brush },
  turnaround: { label: '角色直出三视图', desc: '正 / 侧 / 背一致设定表', icon: Users },
  style_transfer: { label: '多画风改造', desc: '保持构图切换多种插画画风', icon: Layers },
}

const promptChipsByMode: Record<TaskMode, string[]> = {
  t2i: [
    '雪山晨雾中的少年插画师，正在给单只白狐线稿上色，清透赛璐璐光影',
    '新国风立绘，青衣执扇少女，干净浅色宣纸背景，细腻勾线',
  ],
  coloring: [
    '严格保留原线稿轮廓，清透日系赛璐璐二分上色，柔和冷暖高光',
    '按选定色板进行半厚涂质感上色，增强布料层次与立体光影',
  ],
  inpaint: [
    '将背景替换为细雨蒙蒙的夜晚霓虹街景，保持前景人物与姿势不变',
    '优化人物手部结构与发丝细节，补充极淡冷青环境反光',
  ],
  style_transfer: [
    '保持人物五官与姿势完全不变，转化为精致半厚涂封面插画风',
    '保持构图不变，重绘为透明手绘水彩质感与轻盈晕染边缘',
  ],
  turnaround: [
    '输出正/侧/背标准三视图设定表，保持贝雷帽、服饰与发色高度一致',
    '纯浅灰干净背景，角色设定规范排版，细节无崩坏',
  ],
}

const currentCost = computed(() => MODE_COSTS[store.taskMode])
const currentMeta = computed(() => modeMeta[store.taskMode])

function updatePaletteColor(index: number, event: Event) {
  const value = (event.target as HTMLInputElement).value
  const next = [...store.selectedPalette]
  next[index] = value.toUpperCase()
  store.selectedPalette = next
}
</script>

<template>
  <aside class="control-panel glass-strong">
    <div class="panel-scroll">
      <div class="active-mode-banner">
        <div class="amb-icon">
          <component :is="currentMeta.icon" :size="18" />
        </div>
        <div>
          <h3>{{ currentMeta.label }}</h3>
          <p>{{ currentMeta.desc }}</p>
        </div>
      </div>

      <!-- 线稿上色专属色板 -->
      <section v-if="store.taskMode === 'coloring'" class="panel-block">
        <div class="section-caption"><span>商业配色方案（点击色块微调）</span></div>
        <div class="palette-presets">
          <button
            v-for="preset in PALETTE_PRESETS"
            :key="preset.name"
            class="preset-chip"
            @click="store.selectedPalette = [...preset.colors]"
          >
            <span>{{ preset.name }}</span>
            <span class="mini-dots">
              <i v-for="c in preset.colors" :key="c" class="mini-dot" :style="{ background: c }" />
            </span>
          </button>
        </div>
        <div class="active-palette">
          <label v-for="(hex, idx) in store.selectedPalette" :key="idx" class="swatch-item">
            <input type="color" :value="hex" class="swatch-input" @input="updatePaletteColor(idx, $event)" />
            <span class="swatch-bar" :style="{ background: hex }"></span>
            <span class="mono swatch-hex">{{ hex }}</span>
          </label>
        </div>
      </section>

      <!-- 多画风改造专属 -->
      <section v-if="store.taskMode === 'style_transfer'" class="panel-block">
        <div class="section-caption"><span>目标插画风格</span></div>
        <div class="style-list">
          <button
            v-for="st in STYLE_PRESETS"
            :key="st.id"
            class="style-item"
            :class="{ active: store.selectedStyle === st.id }"
            @click="store.selectedStyle = st.id"
          >
            <span class="style-swatch" :style="{ background: st.swatch }"></span>
            <div class="style-info">
              <span class="style-name">{{ st.name }}</span>
              <span class="style-desc">{{ st.desc }}</span>
            </div>
          </button>
        </div>
      </section>

      <!-- 局部精修提示 -->
      <section v-if="store.taskMode === 'inpaint'" class="panel-block">
        <div class="hint-card">
          <strong>涂抹蒙版 / 指令精修说明</strong>
          <p>可在画布顶部开启「涂抹重绘蒙版」圈选局部区域，或直接输入自然语言执行全局构图保留精修。</p>
          <span v-if="store.maskDataUrl" class="badge ok">已绘制蒙版图层</span>
        </div>
      </section>

      <!-- 提示词与快捷芯片 -->
      <section class="panel-block">
        <div class="section-caption">
          <span>自然语言描述 / 修改指令</span>
          <span class="mono">PROMPT</span>
        </div>
        <textarea
          v-model="store.promptText"
          class="field-textarea"
          placeholder="清晰描述你想生成或修改的画面细节..."
        />
        <div class="chip-list">
          <button
            v-for="(chip, idx) in promptChipsByMode[store.taskMode]"
            :key="idx"
            class="prompt-chip"
            @click="store.promptText = chip"
          >
            + {{ chip }}
          </button>
        </div>
      </section>

      <!-- 参数配置 -->
      <section class="panel-block">
        <div class="section-caption"><span>输出尺寸与端云路由</span></div>

        <div class="param-row">
          <span class="param-label">分辨率</span>
          <div class="seg-group">
            <button class="seg-btn mono" :class="{ active: store.resolution === 768 }" @click="store.resolution = 768">
              768² (~45s)
            </button>
            <button class="seg-btn mono" :class="{ active: store.resolution === 1024 }" @click="store.resolution = 1024">
              1024² (~48s)
            </button>
          </div>
        </div>

        <div class="param-row">
          <span class="param-label">推理路由（支持云端应急补救）</span>
          <div class="seg-group">
            <button class="seg-btn" :class="{ active: store.enginePreference === 'auto' }" @click="store.enginePreference = 'auto'">
              端云自动
            </button>
            <button class="seg-btn" :class="{ active: store.enginePreference === 'local' }" @click="store.enginePreference = 'local'">
              本地 2.1
            </button>
            <button class="seg-btn" :class="{ active: store.enginePreference === 'cloud' }" @click="store.enginePreference = 'cloud'">
              云端应急
            </button>
          </div>
        </div>

        <div class="seed-guard">
          <ShieldAlert :size="16" />
          <div>
            <strong>防同种子过曝守卫已开启</strong>
            <p>
              当前父版本 Seed <span class="mono">#{{ store.currentVersion.seed }}</span>，每次精修自动分配新种子。
            </p>
          </div>
        </div>
      </section>
    </div>

    <div class="panel-footer">
      <div class="cost-row mono">
        <span>本次消耗余额</span>
        <strong><Coins :size="14" style="vertical-align: -2px" /> -{{ currentCost }}</strong>
      </div>
      <button
        class="btn btn-primary btn-pill submit-btn"
        :disabled="store.activeTask !== null && store.activeTask.status !== 'completed' && store.activeTask.status !== 'failed'"
        @click="store.submitStudioTask()"
      >
        <Wand2 :size="16" />
        <span>开始生成 / 精修</span>
      </button>
    </div>
  </aside>
</template>

<style scoped>
.control-panel {
  width: 336px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}

.panel-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.active-mode-banner {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 14px;
  border-radius: var(--radius-md);
  background: var(--brand-soft);
  border: 1px solid var(--brand-ring);
}

.amb-icon {
  width: 38px;
  height: 38px;
  border-radius: 10px;
  background: var(--brand);
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.active-mode-banner h3 {
  font-size: 16px;
  font-weight: 700;
}

.active-mode-banner p {
  font-size: 12.5px;
  color: var(--text-secondary);
}

.panel-block {
  display: flex;
  flex-direction: column;
}

.palette-presets {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
  margin-bottom: 10px;
}

.preset-chip {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 8px 10px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-hair);
  background: var(--glass-subtle);
  font-size: 13px;
  text-align: left;
}

.preset-chip:hover {
  border-color: var(--brand);
}

.mini-dots {
  display: flex;
  gap: 3px;
}

.mini-dot {
  flex: 1;
  height: 6px;
  border-radius: 2px;
}

.active-palette {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 6px;
}

.swatch-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  cursor: pointer;
}

.swatch-input {
  position: absolute;
  opacity: 0;
  width: 0;
  height: 0;
}

.swatch-bar {
  width: 100%;
  height: 26px;
  border-radius: 6px;
  border: 1px solid var(--border-strong);
}

.swatch-hex {
  font-size: 10px;
  color: var(--text-muted);
}

.style-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.style-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 11px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-hair);
  background: var(--glass-subtle);
  text-align: left;
}

.style-item.active {
  border-color: var(--brand);
  background: var(--brand-soft);
}

.style-swatch {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  flex-shrink: 0;
}

.style-info {
  display: flex;
  flex-direction: column;
}

.style-name {
  font-size: 14px;
  font-weight: 600;
}

.style-desc {
  font-size: 12px;
  color: var(--text-muted);
}

.hint-card {
  padding: 12px 14px;
  border-radius: var(--radius-md);
  background: var(--info-soft);
  font-size: 13px;
  color: var(--text-secondary);
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.hint-card strong {
  color: var(--info);
}

.chip-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 8px;
}

.prompt-chip {
  text-align: left;
  font-size: 12.5px;
  color: var(--text-secondary);
  background: var(--glass-subtle);
  border: 1px dashed var(--border-hair);
  border-radius: var(--radius-sm);
  padding: 7px 10px;
}

.prompt-chip:hover {
  border-color: var(--brand);
  color: var(--text-primary);
}

.param-row {
  margin-bottom: 12px;
}

.param-label {
  display: block;
  font-size: 13px;
  color: var(--text-secondary);
  margin-bottom: 6px;
}

.seg-group {
  display: flex;
  padding: 3px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-hair);
  background: var(--glass-subtle);
  gap: 3px;
}

.seg-btn {
  flex: 1;
  padding: 7px 4px;
  border-radius: var(--radius-sm);
  font-size: 13px;
  color: var(--text-secondary);
}

.seg-btn.active {
  background: var(--brand);
  color: #fff;
  font-weight: 600;
}

.seed-guard {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  padding: 11px 12px;
  border-radius: var(--radius-md);
  background: var(--ok-soft);
  color: var(--text-secondary);
  font-size: 12.5px;
  line-height: 1.5;
}

.seed-guard strong {
  display: block;
  color: var(--ok);
  margin-bottom: 2px;
}

.panel-footer {
  padding: 14px 18px;
  border-top: 1px solid var(--border-hair);
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.cost-row {
  display: flex;
  justify-content: space-between;
  font-size: 13.5px;
  color: var(--text-secondary);
}

.cost-row strong {
  color: var(--brand);
}

.submit-btn {
  width: 100%;
  padding: 11px 16px;
  font-size: 15px;
}
</style>
