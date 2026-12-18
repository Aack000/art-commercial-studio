<script setup lang="ts">
import {
  Brush,
  Columns2,
  Download,
  Eraser,
  Maximize2,
  Trash2,
  Upload,
  ZoomIn,
  ZoomOut,
} from 'lucide-vue-next'
import { computed, onMounted, ref, watch } from 'vue'
import { useStudioStore } from '@/stores/studioStore'

const store = useStudioStore()

const splitPercent = ref(50)
const zoom = ref(1)
const maskMode = ref(false)
const brushTool = ref<'paint' | 'erase'>('paint')
const brushSize = ref(28)
const isDrawing = ref(false)
const maskCanvasRef = ref<HTMLCanvasElement | null>(null)
const fileInputRef = ref<HTMLInputElement | null>(null)

const displayImageUrl = computed(
  () => store.customUploadUrl ?? store.currentVersion.imageUrl,
)

const canCompare = computed(
  () => !store.customUploadUrl && Boolean(store.parentVersion) && !maskMode.value,
)

watch(
  () => store.taskMode,
  (mode) => {
    if (mode === 'inpaint') {
      maskMode.value = true
      store.compareMode = false
    } else {
      maskMode.value = false
    }
  },
)

onMounted(() => {
  const canvas = maskCanvasRef.value
  if (canvas) {
    canvas.width = 768
    canvas.height = 768
  }
})

function getCanvasPoint(e: PointerEvent) {
  const canvas = maskCanvasRef.value
  if (!canvas) return { x: 0, y: 0 }
  const rect = canvas.getBoundingClientRect()
  return {
    x: ((e.clientX - rect.left) / rect.width) * canvas.width,
    y: ((e.clientY - rect.top) / rect.height) * canvas.height,
  }
}

function startPaint(e: PointerEvent) {
  if (!maskMode.value) return
  const canvas = maskCanvasRef.value
  if (!canvas) return
  canvas.setPointerCapture(e.pointerId)
  isDrawing.value = true
  paintDot(e)
}

function paintMove(e: PointerEvent) {
  if (!isDrawing.value || !maskMode.value) return
  paintDot(e)
}

function stopPaint() {
  if (!isDrawing.value) return
  isDrawing.value = false
  const canvas = maskCanvasRef.value
  if (canvas) store.maskDataUrl = canvas.toDataURL('image/png')
}

function paintDot(e: PointerEvent) {
  const canvas = maskCanvasRef.value
  const ctx = canvas?.getContext('2d')
  if (!canvas || !ctx) return
  const { x, y } = getCanvasPoint(e)

  ctx.save()
  ctx.beginPath()
  ctx.arc(x, y, brushSize.value, 0, Math.PI * 2)
  if (brushTool.value === 'erase') {
    ctx.globalCompositeOperation = 'destination-out'
    ctx.fillStyle = 'rgba(0,0,0,1)'
  } else {
    ctx.globalCompositeOperation = 'source-over'
    ctx.fillStyle = 'rgba(37, 99, 235, 0.52)'
  }
  ctx.fill()
  ctx.restore()
}

function clearMask() {
  const canvas = maskCanvasRef.value
  const ctx = canvas?.getContext('2d')
  if (!canvas || !ctx) return
  ctx.clearRect(0, 0, canvas.width, canvas.height)
  store.maskDataUrl = null
  store.showToast('已清空局部重绘蒙版')
}

function exportBinaryMask() {
  const src = maskCanvasRef.value
  if (!src) return
  const out = document.createElement('canvas')
  out.width = src.width
  out.height = src.height
  const octx = out.getContext('2d')
  const sctx = src.getContext('2d')
  if (!octx || !sctx) return

  const srcData = sctx.getImageData(0, 0, src.width, src.height)
  const outImg = octx.createImageData(src.width, src.height)
  for (let i = 0; i < srcData.data.length; i += 4) {
    const painted = srcData.data[i + 3] > 10 ? 255 : 0
    outImg.data[i] = painted
    outImg.data[i + 1] = painted
    outImg.data[i + 2] = painted
    outImg.data[i + 3] = 255
  }
  octx.putImageData(outImg, 0, 0)

  const link = document.createElement('a')
  link.href = out.toDataURL('image/png')
  link.download = `inpaint_mask_${Date.now()}.png`
  link.click()
  store.showToast('已导出标准黑白 Mask PNG（白=重绘区，黑=保留区）')
}

function handleFileSelect(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (!file) return
  store.setCustomUpload(URL.createObjectURL(file))
}
</script>

<template>
  <main class="canvas-stage glass-panel">
    <div class="canvas-toolbar">
      <div class="toolbar-group">
        <span class="project-label">
          <strong>{{ store.currentProject.title }}</strong>
          <span class="badge brand mono">{{ store.currentVersion.versionNo }}</span>
        </span>
        <button class="btn" @click="fileInputRef?.click()">
          <Upload :size="15" />
          <span>上传画稿</span>
        </button>
        <input ref="fileInputRef" type="file" accept="image/*" hidden @change="handleFileSelect" />
      </div>

      <div class="toolbar-group">
        <button
          class="btn"
          :class="{ 'btn-primary': store.compareMode && canCompare }"
          :disabled="!store.parentVersion || maskMode"
          @click="store.compareMode = !store.compareMode"
        >
          <Columns2 :size="15" />
          <span>前后对比</span>
        </button>

        <button
          class="btn"
          :class="{ 'btn-primary': maskMode }"
          @click="maskMode = !maskMode; if (maskMode) store.compareMode = false"
        >
          <Brush :size="15" />
          <span>涂抹蒙版</span>
        </button>

        <div class="zoom-bar">
          <button class="btn btn-ghost zbtn" @click="zoom = Math.max(0.6, +(zoom - 0.15).toFixed(2))">
            <ZoomOut :size="15" />
          </button>
          <span class="mono zoom-val">{{ Math.round(zoom * 100) }}%</span>
          <button class="btn btn-ghost zbtn" @click="zoom = Math.min(1.4, +(zoom + 0.15).toFixed(2))">
            <ZoomIn :size="15" />
          </button>
          <button class="btn btn-ghost zbtn" title="重置缩放" @click="zoom = 1">
            <Maximize2 :size="14" />
          </button>
        </div>
      </div>
    </div>

    <div v-if="maskMode" class="mask-toolbar">
      <button class="btn" :class="{ 'btn-primary': brushTool === 'paint' }" @click="brushTool = 'paint'">
        <Brush :size="14" />
        <span>涂抹笔刷</span>
      </button>
      <button class="btn" :class="{ 'btn-primary': brushTool === 'erase' }" @click="brushTool = 'erase'">
        <Eraser :size="14" />
        <span>橡皮擦</span>
      </button>
      <label class="brush-slider mono">
        <span>笔刷 {{ brushSize }}px</span>
        <input v-model.number="brushSize" type="range" min="8" max="72" />
      </label>
      <button class="btn btn-ghost" @click="clearMask">
        <Trash2 :size="14" />
        <span>清空</span>
      </button>
      <button class="btn" @click="exportBinaryMask">
        <Download :size="14" />
        <span>导出黑白 Mask</span>
      </button>
    </div>

    <div class="stage-viewport">
      <div class="artwork-frame" :style="{ transform: `scale(${zoom})` }">
        <template v-if="store.compareMode && canCompare && store.parentVersion">
          <img :src="store.currentVersion.imageUrl" alt="当前版本" class="art-img" draggable="false" />
          <div class="compare-overlay" :style="{ clipPath: `inset(0 ${100 - splitPercent}% 0 0)` }">
            <img :src="store.parentVersion.imageUrl" alt="父版本原图" class="art-img" draggable="false" />
          </div>
          <div class="compare-divider" :style="{ left: `${splitPercent}%` }">
            <div class="compare-handle mono">⇄</div>
          </div>
          <input
            v-model.number="splitPercent"
            type="range"
            min="0"
            max="100"
            class="compare-range"
            aria-label="拖动对比修改前后画作"
          />
          <span class="corner-tag left mono">原稿 {{ store.parentVersion.versionNo }}</span>
          <span class="corner-tag right mono">精修 {{ store.currentVersion.versionNo }}</span>
        </template>

        <template v-else>
          <img :src="displayImageUrl" alt="当前画作" class="art-img" draggable="false" />
          <canvas
            v-show="maskMode"
            ref="maskCanvasRef"
            class="mask-canvas"
            @pointerdown="startPaint"
            @pointermove="paintMove"
            @pointerup="stopPaint"
            @pointerleave="stopPaint"
          />
          <span class="corner-tag left mono">
            {{ store.customUploadUrl ? '本地上传画稿' : `${store.currentVersion.versionNo} · ${store.currentVersion.width}²` }}
          </span>
          <span v-if="maskMode" class="corner-tag right mono">蓝色涂抹区 = 局部精修 Mask</span>
        </template>
      </div>
    </div>

    <div class="stage-footer">
      <template v-if="store.activeTask">
        <div class="progress-head">
          <span class="badge" :class="store.activeTask.status === 'completed' ? 'ok' : 'brand'">
            <span class="status-dot"></span>
            {{ store.activeTask.stepLabel }}
          </span>
          <span class="mono progress-meta">
            Seed #{{ store.activeTask.assignedSeed }} · {{ store.activeTask.progress }}%
          </span>
        </div>
        <div class="progress-track">
          <div class="progress-fill" :style="{ width: `${store.activeTask.progress}%` }"></div>
        </div>
      </template>
      <template v-else>
        <div class="idle-bar">
          <span>
            引擎实测样本：<strong class="mono">{{ store.currentVersion.engineUsed }}</strong>
            （{{ store.currentVersion.elapsedSeconds }}s · Seed #{{ store.currentVersion.seed }}）
          </span>
          <span class="idle-tip">拖动画面中线可直接对比修改前后细节</span>
        </div>
      </template>
    </div>
  </main>
</template>

<style scoped>
.canvas-stage {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.canvas-toolbar {
  padding: 12px 16px;
  border-bottom: 1px solid var(--border-hair);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}

.toolbar-group {
  display: flex;
  align-items: center;
  gap: 8px;
}

.project-label {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
}

.zoom-bar {
  display: inline-flex;
  align-items: center;
  padding: 2px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-hair);
  background: var(--glass-subtle);
}

.zbtn {
  width: 28px;
  height: 28px;
  padding: 0;
}

.zoom-val {
  font-size: 12.5px;
  min-width: 44px;
  text-align: center;
  color: var(--text-secondary);
}

.mask-toolbar {
  padding: 10px 16px;
  background: var(--brand-soft);
  border-bottom: 1px solid var(--brand-ring);
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.brush-slider {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.brush-slider input {
  width: 110px;
  accent-color: var(--brand);
}

.stage-viewport {
  flex: 1;
  min-height: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: auto;
  padding: 20px;
}

.artwork-frame {
  position: relative;
  width: min(520px, 60vh);
  aspect-ratio: 1 / 1;
  border-radius: var(--radius-lg);
  overflow: hidden;
  border: 1px solid var(--border-strong);
  box-shadow: var(--shadow-float);
  transition: transform 0.15s ease;
  user-select: none;
}

.art-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.compare-overlay {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.compare-divider {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 2px;
  background: var(--brand);
  pointer-events: none;
}

.compare-handle {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--brand);
  color: #fff;
  font-weight: 700;
  font-size: 13px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 14px rgba(37, 99, 235, 0.45);
}

.compare-range {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  opacity: 0;
  cursor: ew-resize;
}

.mask-canvas {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  cursor: crosshair;
  touch-action: none;
}

.corner-tag {
  position: absolute;
  top: 12px;
  padding: 4px 12px;
  border-radius: var(--radius-pill);
  font-size: 12.5px;
  font-weight: 500;
  background: var(--glass-hover);
  color: var(--text-primary);
  border: 1px solid var(--border-glass);
  pointer-events: none;
}

.corner-tag.left {
  left: 12px;
}

.corner-tag.right {
  right: 12px;
}

.stage-footer {
  padding: 12px 16px;
  border-top: 1px solid var(--border-hair);
}

.progress-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.progress-meta {
  font-size: 13px;
  color: var(--text-secondary);
}

.progress-track {
  height: 6px;
  border-radius: 999px;
  background: var(--glass-subtle);
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: var(--brand);
  transition: width 0.25s ease;
}

.idle-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-size: 13px;
  color: var(--text-secondary);
  flex-wrap: wrap;
}

.idle-tip {
  color: var(--text-muted);
}
</style>
