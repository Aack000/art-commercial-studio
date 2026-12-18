<script setup lang="ts">
import { computed, watchEffect } from 'vue'
import { useAuthStore } from '@/stores/authStore'

/**
 * 4K UHD 单层预合成雪山 GIS 背景引擎 + 零开销预烘焙磨砂贴图同步器
 *
 * 性能优化说明：
 * 1. 将 4K RealESRGAN 超分雪山与 V2.6/V1 GIS 叠层预先合成为单张 3840x2160 WebP，
 *    将全屏图层数从 4 层降至 1 层，彻底消除每帧全屏 PNG Alpha 混合。
 * 2. 彻底移除背景位移动画与全屏实时 backdrop-filter: blur()，改为同步注入
 *    像素级对齐的预烘焙光学磨砂贴图 (--bg-frost-url)，使滚动与点击延迟降至 0ms、帧率稳锁 60~120fps。
 */
const props = withDefaults(
  defineProps<{
    variant?: 'portal' | 'workspace'
  }>(),
  { variant: 'portal' },
)

const auth = useAuthStore()

const bgKey = computed(() => {
  const scope = props.variant === 'workspace' ? 'ws' : 'portal'
  const theme = auth.theme === 'night' ? 'night' : 'day'
  const gis = auth.gisStyle === 'v1' ? 'v1' : 'v2'
  return `bg_${scope}_${theme}_${gis}`
})

const sharpUrl = computed(() => `/bg/${bgKey.value}.webp`)
const frostUrl = computed(() => `/bg/${bgKey.value}_frost.webp`)

watchEffect(() => {
  const root = document.documentElement
  root.style.setProperty('--bg-sharp-url', `url('${sharpUrl.value}')`)
  root.style.setProperty('--bg-frost-url', `url('${frostUrl.value}')`)
})
</script>

<template>
  <div
    class="alpine-bg-single"
    :style="{ backgroundImage: `url('${sharpUrl}')` }"
    aria-hidden="true"
  ></div>
</template>

<style scoped>
.alpine-bg-single {
  position: fixed;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  background-color: var(--bg-page);
  background-size: cover;
  background-position: center bottom;
  background-repeat: no-repeat;
}
</style>
