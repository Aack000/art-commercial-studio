<script setup lang="ts">
import { onMounted } from 'vue'
import { useAuthStore } from '@/stores/authStore'
import { useStudioStore } from '@/stores/studioStore'

const auth = useAuthStore()
const studio = useStudioStore()

onMounted(() => {
  auth.bootstrap()
})
</script>

<template>
  <RouterView />

  <div v-if="studio.toastMessage" class="toast-banner">
    {{ studio.toastMessage }}
  </div>
</template>
