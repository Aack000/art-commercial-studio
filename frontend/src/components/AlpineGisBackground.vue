<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watchEffect } from 'vue'
import { GIS_FLOW_PATHS } from '@/data/gisFlowPaths'
import { useAuthStore } from '@/stores/authStore'

/**
 * 4K UHD 雪山 GIS 背景引擎 + 像素级对齐矢量流光（V2 山脊流线 & V1 等高环双支持）+ 门户滚动视差渐隐
 *
 * 性能优化：
 * 1. 静态 4K 单层底图 + 零开销预烘焙磨砂贴图 (--bg-frost-url)，无实时 backdrop-filter；
 * 2. 矢量流光与峰顶脉冲坐标均由与 4K 底图同源的高程场精确导出，采用 <g transform="translate(x,y)"> 本地原点缩放，
 *    彻底杜绝 Chromium SVG fill-box 偏移；
 * 3. 加长柔光流带 + 去除高开销 SVG blur 滤镜与 non-scaling-stroke，保持 60~120fps 顺滑流动。
 */
const props = withDefaults(
  defineProps<{
    variant?: 'portal' | 'workspace'
    scrollFade?: boolean
  }>(),
  { variant: 'portal', scrollFade: false },
)

const auth = useAuthStore()
const sceneRef = ref<HTMLElement | null>(null)
let rafId: number | null = null

const bgKey = computed(() => {
  const scope = props.variant === 'workspace' ? 'ws' : 'portal'
  const theme = auth.theme === 'night' ? 'night' : 'day'
  const gis = auth.gisStyle === 'v1' ? 'v1' : 'v2'
  return `bg_${scope}_${theme}_${gis}`
})

const sharpUrl = computed(() => `/bg/${bgKey.value}.webp`)
const frostUrl = computed(() => `/bg/${bgKey.value}_frost.webp`)

const modePaths = computed(() => (auth.theme === 'night' ? GIS_FLOW_PATHS.night : GIS_FLOW_PATHS.day))
const v2Data = computed(() => modePaths.value.v2)
const v1Contours = computed(() => modePaths.value.v1.contours)

watchEffect(() => {
  const root = document.documentElement
  root.style.setProperty('--bg-sharp-url', `url('${sharpUrl.value}')`)
  root.style.setProperty('--bg-frost-url', `url('${frostUrl.value}')`)
})

function applyScrollParallax() {
  rafId = null
  const el = sceneRef.value
  if (!el || !props.scrollFade) return
  const y = window.scrollY || 0
  const progress = Math.min(1, Math.max(0, y / 720))
  const eased = progress * progress * (3 - 2 * progress)
  const translateY = -(y * 0.16)
  const scale = 1 + eased * 0.032
  const opacity = Math.max(0, 1 - eased * 0.96)
  el.style.transform = `translate3d(0, ${translateY.toFixed(1)}px, 0) scale(${scale.toFixed(4)})`
  el.style.opacity = opacity.toFixed(3)
}

function onScroll() {
  if (!props.scrollFade) return
  if (rafId === null) {
    rafId = window.requestAnimationFrame(applyScrollParallax)
  }
}

onMounted(() => {
  if (props.scrollFade) {
    window.addEventListener('scroll', onScroll, { passive: true })
    applyScrollParallax()
  }
})

onBeforeUnmount(() => {
  if (props.scrollFade) {
    window.removeEventListener('scroll', onScroll)
  }
  if (rafId !== null) window.cancelAnimationFrame(rafId)
})
</script>

<template>
  <div class="alpine-canvas-base" :class="auth.theme" aria-hidden="true">
    <div ref="sceneRef" class="alpine-scene-wrap" :class="{ 'scroll-active': props.scrollFade }">
      <div class="alpine-bg-single" :style="{ backgroundImage: `url('${sharpUrl}')` }"></div>

      <!-- 像素级对齐纯矢量 GIS 流光层（V2 山脊流线 & V1 地形等高环双模式支持） -->
      <svg
        class="gis-flow-svg"
        :class="[auth.theme, props.variant]"
        viewBox="0 0 1920 1080"
        preserveAspectRatio="xMidYMax slice"
      >
        <!-- V2.6 默认主题：山脊流线长尾柔光 + 精准同心峰顶信标 -->
        <template v-if="auth.gisStyle === 'v2'">
          <!-- 外层柔光晕（无 SVG 滤镜，纯半透明宽线实现丝滑霓虹光晕） -->
          <path :d="v2Data.mid" pathLength="1000" class="beam-halo halo-mid" />
          <path :d="v2Data.gold" pathLength="1000" class="beam-halo halo-gold" />
          <path :d="v2Data.near" pathLength="1000" class="beam-halo halo-near" />

          <!-- 核心明亮流光带 -->
          <path :d="v2Data.mid" pathLength="1000" class="beam-core core-mid" />
          <path :d="v2Data.gold" pathLength="1000" class="beam-core core-gold" />
          <path :d="v2Data.near" pathLength="1000" class="beam-core core-near" />

          <!-- 精准同心峰顶脉冲（使用 translate + 本地原点 0,0 缩放，100% 居中零偏移） -->
          <g
            v-for="(pk, idx) in v2Data.peaks"
            :key="`${auth.theme}-${idx}`"
            :transform="`translate(${pk.x} ${pk.y})`"
          >
            <circle
              cx="0"
              cy="0"
              r="5.5"
              class="peak-beacon"
              :style="{ animationDelay: `${idx * 1.15}s` }"
            />
          </g>
        </template>

        <!-- V1 珍藏主题：地形等高环流畅脉冲流光 -->
        <template v-else>
          <g v-for="(d, idx) in v1Contours" :key="`${auth.theme}-v1-${idx}`">
            <path
              :d="d"
              pathLength="1000"
              class="v1-halo"
              :class="idx % 2 === 0 ? 'stream-fwd' : 'stream-rev'"
              :style="{ animationDuration: `${11 + idx * 1.8}s`, animationDelay: `${-idx * 2.1}s` }"
            />
            <path
              :d="d"
              pathLength="1000"
              class="v1-core"
              :class="idx % 2 === 0 ? 'stream-fwd' : 'stream-rev'"
              :style="{ animationDuration: `${11 + idx * 1.8}s`, animationDelay: `${-idx * 2.1}s` }"
            />
          </g>
        </template>
      </svg>
    </div>
  </div>
</template>

<style scoped>
.alpine-canvas-base {
  position: fixed;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  overflow: hidden;
  background: linear-gradient(180deg, #e7f0fb 0%, #f3f7fc 48%, #eef4fb 100%);
}

.alpine-canvas-base.night {
  background: linear-gradient(180deg, #08101e 0%, #0d182c 52%, #0a1324 100%);
}

.alpine-scene-wrap {
  position: absolute;
  inset: 0;
  transform-origin: center bottom;
}

.alpine-scene-wrap.scroll-active {
  will-change: transform, opacity;
}

.alpine-bg-single {
  position: absolute;
  inset: 0;
  background-size: cover;
  background-position: center bottom;
  background-repeat: no-repeat;
}

.gis-flow-svg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}

.gis-flow-svg.workspace {
  opacity: 0.56;
}

.beam-halo,
.beam-core,
.v1-halo,
.v1-core {
  fill: none;
  stroke-linecap: round;
}

/* ========== V2 昼间配色 ========== */
.halo-mid,
.halo-near {
  stroke: rgba(96, 165, 250, 0.30);
  stroke-width: 7.5;
}

.core-mid,
.core-near {
  stroke: rgba(255, 255, 255, 0.88);
  stroke-width: 2.4;
}

.halo-gold {
  stroke: rgba(245, 158, 11, 0.34);
  stroke-width: 8.5;
}

.core-gold {
  stroke: rgba(254, 243, 199, 0.96);
  stroke-width: 2.8;
}

/* ========== V2 夜间配色 ========== */
.gis-flow-svg.night .halo-mid,
.gis-flow-svg.night .halo-near {
  stroke: rgba(56, 189, 248, 0.30);
}

.gis-flow-svg.night .core-mid,
.gis-flow-svg.night .core-near {
  stroke: rgba(224, 242, 254, 0.92);
}

.gis-flow-svg.night .halo-gold {
  stroke: rgba(251, 191, 36, 0.32);
}

.gis-flow-svg.night .core-gold {
  stroke: rgba(254, 249, 195, 0.96);
}

/* 加长、慢速、丝滑流畅的光带节奏 */
.halo-mid,
.core-mid {
  stroke-dasharray: 270 730;
  animation: gis-stream-fwd 11.5s linear infinite;
}

.halo-gold,
.core-gold {
  stroke-dasharray: 320 680;
  animation: gis-stream-rev 13.5s linear infinite;
}

.halo-near,
.core-near {
  stroke-dasharray: 240 760;
  animation: gis-stream-fwd 15s linear infinite;
  animation-delay: -5.2s;
}

/* ========== V1 等高环长尾流动光带 ========== */
.v1-halo {
  stroke: rgba(59, 130, 246, 0.24);
  stroke-width: 6.5;
  stroke-dasharray: 260 740;
}

.v1-core {
  stroke: rgba(219, 234, 254, 0.84);
  stroke-width: 2.1;
  stroke-dasharray: 260 740;
}

.gis-flow-svg.night .v1-halo {
  stroke: rgba(56, 189, 248, 0.26);
}

.gis-flow-svg.night .v1-core {
  stroke: rgba(186, 230, 253, 0.88);
}

.stream-fwd {
  animation-name: gis-stream-fwd;
  animation-timing-function: linear;
  animation-iteration-count: infinite;
}

.stream-rev {
  animation-name: gis-stream-rev;
  animation-timing-function: linear;
  animation-iteration-count: infinite;
}

/* 精准同心峰顶脉冲（本地坐标原点 0 0，绝不偏心） */
.peak-beacon {
  fill: none;
  stroke: #f59e0b;
  stroke-width: 1.8;
  transform-origin: 0px 0px;
  animation: beacon-pulse 3.8s ease-out infinite;
}

.gis-flow-svg.night .peak-beacon {
  stroke: #7dd3fc;
}

@keyframes gis-stream-fwd {
  from {
    stroke-dashoffset: 1000;
  }
  to {
    stroke-dashoffset: 0;
  }
}

@keyframes gis-stream-rev {
  from {
    stroke-dashoffset: 0;
  }
  to {
    stroke-dashoffset: 1000;
  }
}

@keyframes beacon-pulse {
  0% {
    transform: scale(0.95);
    opacity: 0.82;
  }
  75% {
    transform: scale(3.2);
    opacity: 0;
  }
  100% {
    transform: scale(3.2);
    opacity: 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .beam-halo,
  .beam-core,
  .v1-halo,
  .v1-core,
  .peak-beacon {
    animation: none;
    opacity: 0;
  }
}
</style>
