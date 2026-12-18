<script setup lang="ts">
import { ArrowLeft } from 'lucide-vue-next'
import AlpineGisBackground from '@/components/AlpineGisBackground.vue'
import AuthFormCard from '@/components/AuthFormCard.vue'
import ThemeToggle from '@/components/ThemeToggle.vue'
</script>

<template>
  <div class="login-root">
    <AlpineGisBackground variant="portal" />

    <header class="login-header">
      <RouterLink to="/" class="btn btn-pill">
        <ArrowLeft :size="15" />
        <span>返回门户主页</span>
      </RouterLink>
      <ThemeToggle />
    </header>

    <main class="login-center">
      <div class="login-intro">
        <span class="badge brand mono">账号认证 · /login</span>
        <h1 class="display-title">插画作品精修系统</h1>
        <p>基于多模态大模型与端云协同架构 · 统一昼夜主题与三层角色通行</p>
      </div>
      <div class="login-box">
        <AuthFormCard />
      </div>
    </main>
  </div>
</template>

<style scoped>
.login-root {
  position: relative;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.login-header {
  position: relative;
  z-index: 5;
  padding: 20px 36px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.login-center {
  position: relative;
  z-index: 5;
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 16px 20px 56px;
  gap: 24px;
}

.login-intro {
  text-align: center;
}

.login-intro h1 {
  font-size: 32px;
  font-weight: 700;
  margin: 12px 0 6px;
}

.login-intro p {
  font-size: 15px;
  color: var(--text-secondary);
}

.login-box {
  width: min(500px, 100%);
}
</style>
