<script setup lang="ts">
import { Bell, CheckCheck } from 'lucide-vue-next'
import { onMounted } from 'vue'
import { useAuthStore } from '@/stores/authStore'
import { useStudioStore } from '@/stores/studioStore'

const auth = useAuthStore()
const studio = useStudioStore()

onMounted(() => {
  auth.refreshNotifications()
})

async function handleReadAll() {
  await auth.markAllRead()
  studio.showToast('已将全部站内消息标记为已读')
}

const catLabel: Record<string, { text: string; cls: string }> = {
  task: { text: '任务进度', cls: 'brand' },
  credit: { text: '余额账务', cls: 'ok' },
  audit: { text: '审核结果', cls: 'warn' },
  system: { text: '系统通知', cls: 'info' },
}
</script>

<template>
  <section class="page-scroll">
    <div class="page-head glass-strong">
      <div>
        <h1><Bell :size="22" style="vertical-align: -4px; margin-right: 8px" />消息通知中心</h1>
        <p class="page-sub">异步任务完成、失败自动退费、AI/人工审核结果及额度审批变动均会实时汇总于此</p>
      </div>
      <button class="btn btn-pill" :disabled="auth.unreadCount === 0" @click="handleReadAll">
        <CheckCheck :size="15" />
        <span>全部标为已读</span>
      </button>
    </div>

    <div class="notif-list glass-panel">
      <div v-if="auth.notifications.length === 0" class="empty">暂无消息通知</div>
      <article
        v-for="item in auth.notifications"
        :key="item.id"
        class="notif-row"
        :class="{ unread: !item.is_read }"
        @click="auth.markRead(item.id)"
      >
        <div class="notif-top">
          <span class="badge" :class="catLabel[item.category]?.cls || 'info'">
            {{ catLabel[item.category]?.text || item.category }}
          </span>
          <strong>{{ item.title }}</strong>
          <span class="mono time">{{ item.created_at.replace('T', ' ').slice(0, 19) }}</span>
        </div>
        <p class="notif-body">{{ item.content }}</p>
      </article>
    </div>
  </section>
</template>

<style scoped>
.page-scroll {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding-right: 4px;
}

.page-head {
  padding: 20px 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.page-head h1 {
  font-size: var(--text-h1);
}

.page-sub {
  font-size: 14.5px;
  color: var(--text-secondary);
  margin-top: 4px;
}

.notif-list {
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.notif-row {
  padding: 16px 18px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-hair);
  background: var(--glass-subtle);
  cursor: pointer;
  transition: background-color 0.16s ease;
}

.notif-row.unread {
  background: var(--glass-strong);
  border-left: 4px solid var(--brand);
}

.notif-top {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 6px;
  flex-wrap: wrap;
}

.notif-top strong {
  font-size: 15.5px;
}

.time {
  margin-left: auto;
  font-size: 12.5px;
  color: var(--text-muted);
}

.notif-body {
  font-size: 14.5px;
  color: var(--text-secondary);
}

.empty {
  padding: 40px;
  text-align: center;
  color: var(--text-muted);
}
</style>
