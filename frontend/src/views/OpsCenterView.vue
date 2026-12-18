<script setup lang="ts">
import { Cloud, Cpu, RefreshCw, RotateCcw, ServerCog, ShieldAlert } from 'lucide-vue-next'
import { onMounted, ref } from 'vue'
import AlpineGlassCard from '@/components/AlpineGlassCard.vue'
import {
  apiAdminGetMetrics,
  apiAdminGetOpsConfig,
  apiAdminListAuditLogs,
  apiAdminUpdateOpsConfig,
  apiListTasks,
  apiOpsRefundCancelTask,
} from '@/services/api'
import { useAuthStore } from '@/stores/authStore'
import { useStudioStore } from '@/stores/studioStore'
import type { AuditLogItem, OpsConfig } from '@/types/studio'

const auth = useAuthStore()
const studio = useStudioStore()

const opsConfig = ref<OpsConfig>({
  engine_route_mode: 'auto_failover',
  cloud_api_fallback_enabled: true,
  auto_failover_threshold: 2,
  max_queue_length: 20,
})
const auditLogs = ref<AuditLogItem[]>([])
const tasks = ref<Array<Record<string, unknown>>>([])
const metrics = ref<Record<string, number | boolean>>({
  user_total: 3,
  template_total: 5,
  pending_credit_requests: 1,
  session_tasks_total: 0,
})
const saving = ref(false)

async function loadAll() {
  studio.refreshStatus()
  if (auth.isOfflineDemoSession) return
  try {
    const [cfg, logs, m, t] = await Promise.all([
      apiAdminGetOpsConfig(),
      apiAdminListAuditLogs(),
      apiAdminGetMetrics(),
      apiListTasks(),
    ])
    opsConfig.value = cfg
    auditLogs.value = logs
    metrics.value = m
    tasks.value = t
  } catch (err) {
    studio.showToast(err instanceof Error ? err.message : '加载运维数据失败')
  }
}

onMounted(loadAll)

async function saveOpsConfig() {
  saving.value = true
  try {
    if (!auth.isOfflineDemoSession) {
      opsConfig.value = await apiAdminUpdateOpsConfig(opsConfig.value)
    }
    await studio.refreshStatus()
    studio.showToast(`端云路由策略已生效：${opsConfig.value.engine_route_mode}`)
    await loadAll()
  } catch (err) {
    studio.showToast(err instanceof Error ? err.message : '保存失败')
  } finally {
    saving.value = false
  }
}

async function cancelAndRefund(taskId: string) {
  try {
    await apiOpsRefundCancelTask(taskId)
    studio.showToast('已中止任务并自动原路退还用户伪余额')
    await loadAll()
  } catch (err) {
    studio.showToast(err instanceof Error ? err.message : '操作失败')
  }
}
</script>

<template>
  <section class="page-scroll">
    <div class="page-head glass-strong">
      <div>
        <h1><ServerCog :size="22" style="vertical-align: -4px; margin-right: 8px" />算力运维、应急降级与操作审计中心</h1>
        <p class="page-sub">管理员专属底层控制台：监控本地 ComfyUI 与单卡队列、切换云端 API 应急补救路线、查验全站审计日志</p>
      </div>
      <button class="btn btn-pill" @click="loadAll">
        <RefreshCw :size="15" />
        <span>刷新状态</span>
      </button>
    </div>

    <div class="kpi-grid">
      <AlpineGlassCard tag="LOCAL ENGINE">
        <div class="kpi-row"><Cpu :size="18" /><span>本地主力引擎</span></div>
        <strong class="kpi-val">ComfyUI · Qwen-Image-2.1</strong>
        <span class="badge" :class="studio.systemStatus.comfyuiOnline ? 'ok' : 'warn'">
          {{ studio.systemStatus.comfyuiOnline ? '127.0.0.1:8188 在线' : '未启动（自动降级保护就绪）' }}
        </span>
      </AlpineGlassCard>

      <AlpineGlassCard tag="CLOUD FAILOVER & AUDIT">
        <div class="kpi-row"><Cloud :size="18" /><span>云端百炼审核 / 应急 API</span></div>
        <strong class="kpi-val">{{ studio.systemStatus.bailianVlmModel }}</strong>
        <span class="badge" :class="studio.systemStatus.bailianConfigured ? 'ok' : 'info'">
          {{ studio.systemStatus.bailianConfigured ? '环境变量 BAILIAN_API_KEY 已就绪' : '仅通过系统环境变量读取 Key' }}
        </span>
      </AlpineGlassCard>

      <AlpineGlassCard tag="PLATFORM KPI">
        <div class="kpi-row"><ShieldAlert :size="18" /><span>全站运行概览</span></div>
        <strong class="kpi-val mono">
          用户 {{ metrics.user_total }} · 模板 {{ metrics.template_total }} · 待审额度 {{ metrics.pending_credit_requests }}
        </strong>
        <span class="badge brand mono">排队 {{ studio.systemStatus.queueSize }} · GPU {{ studio.systemStatus.gpuBusy ? 'BUSY' : 'IDLE' }}</span>
      </AlpineGlassCard>
    </div>

    <!-- 端云应急降级与熔断热配置 -->
    <div class="glass-strong panel-pad">
      <h2>核心生图/精修：端云应急降级与熔断策略</h2>
      <div class="ops-grid">
        <label class="ops-field">
          <span>全局路由策略</span>
          <select v-model="opsConfig.engine_route_mode" class="field-select">
            <option value="auto_failover">auto_failover · 本地优先 + 故障自动切云端应急 API（推荐）</option>
            <option value="local_primary">local_primary · 强制仅使用本地 ComfyUI</option>
            <option value="cloud_emergency">cloud_emergency · 紧急全局切换至云端 API 补救模式</option>
          </select>
        </label>

        <label class="ops-field">
          <span>自动熔断连续失败阈值</span>
          <input v-model.number="opsConfig.auto_failover_threshold" type="number" min="1" max="10" class="field-input mono" />
        </label>

        <label class="ops-field">
          <span>单卡最大排队上限</span>
          <input v-model.number="opsConfig.max_queue_length" type="number" min="1" max="200" class="field-input mono" />
        </label>
      </div>
      <div class="ops-actions">
        <label class="chk">
          <input v-model="opsConfig.cloud_api_fallback_enabled" type="checkbox" />
          <span>允许本地模型失效时自动启用云端 API 应急补救</span>
        </label>
        <button class="btn btn-primary" :disabled="saving" @click="saveOpsConfig">
          {{ saving ? '保存中...' : '立即生效并写入审计日志' }}
        </button>
      </div>
    </div>

    <!-- 任务队列运维（含异常中止+自动退费） -->
    <div class="glass-panel panel-pad">
      <h2>异步任务队列监控与异常退费</h2>
      <div v-if="tasks.length === 0" class="empty">当前会话尚无排队/历史任务，在工作台提交任务后可在此实时排障。</div>
      <table v-else class="std-table">
        <thead>
          <tr>
            <th>任务 ID</th>
            <th>用户</th>
            <th>模式</th>
            <th>路由</th>
            <th>状态</th>
            <th>扣费</th>
            <th>运维操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="t in tasks" :key="String(t.task_id)">
            <td class="mono">{{ String(t.task_id).slice(0, 8) }}</td>
            <td class="mono">{{ t.username }}</td>
            <td>{{ t.mode }}</td>
            <td class="mono">{{ t.engine_route }}</td>
            <td><span class="badge brand">{{ t.status }} ({{ t.progress }}%)</span></td>
            <td class="mono">-{{ t.credits_charged }}</td>
            <td>
              <button
                class="btn btn-danger"
                :disabled="Boolean(t.refunded)"
                @click="cancelAndRefund(String(t.task_id))"
              >
                <RotateCcw :size="14" />
                <span>{{ t.refunded ? '已退费' : '中止并原路退费' }}</span>
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 全站操作审计日志 -->
    <div class="glass-panel panel-pad">
      <h2>全站操作审计日志（最近 60 条）</h2>
      <table class="std-table">
        <thead>
          <tr>
            <th>时间</th>
            <th>操作人</th>
            <th>角色</th>
            <th>动作标识</th>
            <th>目标</th>
            <th>详情</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="log in auditLogs" :key="log.id">
            <td class="mono">{{ log.created_at.replace('T', ' ').slice(0, 19) }}</td>
            <td class="mono">{{ log.actor_username }}</td>
            <td><span class="badge">{{ log.actor_role }}</span></td>
            <td class="mono">{{ log.action }}</td>
            <td class="mono">{{ log.target }}</td>
            <td>{{ log.detail }}</td>
          </tr>
        </tbody>
      </table>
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

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 16px;
}

.kpi-row {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--text-secondary);
  font-size: 14px;
  margin-bottom: 8px;
}

.kpi-val {
  display: block;
  font-size: 18px;
  margin-bottom: 12px;
}

.panel-pad {
  padding: 22px 24px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.panel-pad h2 {
  font-size: var(--text-h2);
}

.ops-grid {
  display: grid;
  grid-template-columns: 1.8fr 1fr 1fr;
  gap: 14px;
}

.ops-field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 14px;
  color: var(--text-secondary);
}

.ops-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  flex-wrap: wrap;
}

.chk {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 14.5px;
  cursor: pointer;
}

.empty {
  padding: 24px;
  text-align: center;
  color: var(--text-muted);
}

@media (max-width: 900px) {
  .ops-grid {
    grid-template-columns: 1fr;
  }
}
</style>
