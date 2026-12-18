<script setup lang="ts">
import { watch } from 'vue'
import { useRoute } from 'vue-router'
import InspectorPanel from '@/components/InspectorPanel.vue'
import InteractiveCanvas from '@/components/InteractiveCanvas.vue'
import ModeControlPanel from '@/components/ModeControlPanel.vue'
import { useStudioStore } from '@/stores/studioStore'
import type { TaskMode } from '@/types/studio'

const route = useRoute()
const store = useStudioStore()

const validModes = new Set<TaskMode>(['t2i', 'coloring', 'inpaint', 'style_transfer', 'turnaround'])

watch(
  () => route.query.mode,
  (m) => {
    const mode = String(m || '') as TaskMode
    if (validModes.has(mode)) {
      store.taskMode = mode
    }
  },
  { immediate: true },
)
</script>

<template>
  <div class="workbench-triple">
    <ModeControlPanel />
    <InteractiveCanvas />
    <InspectorPanel />
  </div>
</template>

<style scoped>
.workbench-triple {
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  gap: 12px;
  overflow: hidden;
}
</style>
