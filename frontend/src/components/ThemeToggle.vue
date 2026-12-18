<script setup lang="ts">
import { Compass, Moon, Sun } from 'lucide-vue-next'
import { useAuthStore } from '@/stores/authStore'

const auth = useAuthStore()
</script>

<template>
  <div class="theme-controls">
    <button
      class="gis-pill"
      :title="auth.gisStyle === 'v2' ? '当前：V2.6 山脊流线+TIN（点击切至 V1 地形等高环）' : '当前：V1 地形等高环（点击切回 V2.6 山脊流线）'"
      @click="auth.toggleGisStyle()"
    >
      <Compass :size="14" />
      <span>{{ auth.gisStyle === 'v2' ? '流线' : '等高' }}</span>
    </button>

    <button
      class="theme-pill"
      :title="auth.theme === 'day' ? '切换至雪夜暗色模式（全站同步）' : '切换至雪昼浅色模式（全站同步）'"
      @click="auth.toggleTheme()"
    >
      <span class="seg" :class="{ active: auth.theme === 'day' }">
        <Sun :size="14" />
        <span>昼</span>
      </span>
      <span class="seg" :class="{ active: auth.theme === 'night' }">
        <Moon :size="14" />
        <span>夜</span>
      </span>
    </button>
  </div>
</template>

<style scoped>
.theme-controls {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.gis-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 11px;
  border-radius: var(--radius-pill);
  border: 1px solid var(--border-glass);
  background: var(--glass-pill);
  font-size: 13px;
  font-weight: 500;
  color: var(--text-secondary);
  transition: background-color 0.16s ease, border-color 0.16s ease, color 0.16s ease;
}

.gis-pill:hover {
  border-color: var(--brand-ring);
  color: var(--brand);
  background: var(--glass-strong);
}

.theme-pill {
  display: inline-flex;
  align-items: center;
  padding: 3px;
  border-radius: var(--radius-pill);
  border: 1px solid var(--border-glass);
  background: var(--glass-pill);
  gap: 2px;
}

.seg {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border-radius: var(--radius-pill);
  font-size: 13px;
  font-weight: 500;
  color: var(--text-muted);
  transition: all 0.2s ease;
}

.seg.active {
  background: var(--glass-strong);
  color: var(--brand);
  font-weight: 600;
  box-shadow: 0 2px 8px rgba(15, 23, 42, 0.1);
}
</style>
