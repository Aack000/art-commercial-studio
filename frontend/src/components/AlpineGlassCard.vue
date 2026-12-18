<script setup lang="ts">
import { onBeforeUnmount, ref } from 'vue'

/**
 * 标准化 3D 动态透明卡片模块（零 backdrop-filter 开销 + rAF 节流，保证 60~120fps 顺滑倾角）
 */
const props = withDefaults(
  defineProps<{
    tag?: string
    interactive?: boolean
  }>(),
  { tag: '', interactive: true },
)

const cardRef = ref<HTMLElement | null>(null)
const hovering = ref(false)
let rafId: number | null = null
let pendingX = 0
let pendingY = 0

function applyTilt() {
  rafId = null
  const el = cardRef.value
  if (!el || !hovering.value) return
  const rect = el.getBoundingClientRect()
  const px = (pendingX - rect.left) / rect.width
  const py = (pendingY - rect.top) / rect.height
  const ry = (px - 0.5) * 6.5
  const rx = (0.5 - py) * 6.5
  el.style.transform = `perspective(960px) rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg) translate3d(0, -3px, 0)`
  el.style.setProperty('--gx', `${Math.round(px * 100)}%`)
  el.style.setProperty('--gy', `${Math.round(py * 100)}%`)
}

function onMove(e: PointerEvent) {
  if (!props.interactive || !cardRef.value) return
  pendingX = e.clientX
  pendingY = e.clientY
  if (!hovering.value) hovering.value = true
  if (rafId === null) {
    rafId = window.requestAnimationFrame(applyTilt)
  }
}

function onLeave() {
  hovering.value = false
  if (rafId !== null) {
    window.cancelAnimationFrame(rafId)
    rafId = null
  }
  if (cardRef.value) {
    cardRef.value.style.transform = ''
  }
}

onBeforeUnmount(() => {
  if (rafId !== null) window.cancelAnimationFrame(rafId)
})
</script>

<template>
  <div
    ref="cardRef"
    class="alpine-card"
    :class="{ hovering }"
    @pointermove="onMove"
    @pointerleave="onLeave"
  >
    <div class="card-sheen" aria-hidden="true"></div>
    <div v-if="tag" class="card-tag mono">{{ tag }}</div>
    <slot />
  </div>
</template>

<style scoped>
.alpine-card {
  position: relative;
  background: linear-gradient(135deg, var(--glass-card-hi), var(--glass-card-lo));
  border: 1px solid var(--border-glass);
  border-radius: var(--radius-lg);
  padding: 24px;
  box-shadow: var(--shadow-soft);
  transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.16s ease, box-shadow 0.2s ease;
  overflow: hidden;
}

.alpine-card.hovering {
  border-color: var(--brand-ring);
  box-shadow: var(--shadow-float);
}

.card-sheen {
  position: absolute;
  inset: 0;
  pointer-events: none;
  opacity: 0;
  background: radial-gradient(
    320px circle at var(--gx, 50%) var(--gy, 50%),
    var(--card-sheen),
    transparent 62%
  );
  transition: opacity 0.2s ease;
}

.alpine-card.hovering .card-sheen {
  opacity: 1;
}

.card-tag {
  display: inline-block;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--brand);
  letter-spacing: 0.05em;
  margin-bottom: 10px;
}
</style>
