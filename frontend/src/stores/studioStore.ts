import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import {
  fetchSystemStatus,
  submitGenerationTask,
  submitHumanAuditDecision,
  subscribeTaskEvents,
} from '@/services/api'
import { useAuthStore } from '@/stores/authStore'
import type {
  ActiveTaskProgress,
  ArtworkProject,
  AuditReport,
  SystemStatus,
  TaskMode,
} from '@/types/studio'

export const MODE_COSTS: Record<TaskMode, number> = {
  t2i: 10,
  coloring: 15,
  inpaint: 15,
  style_transfer: 15,
  turnaround: 25,
}

export const PALETTE_PRESETS = [
  { name: '冰川晴蓝', colors: ['#E0F2FE', '#38BDF8', '#2563EB', '#1E3A8A', '#F8FAFC'] },
  { name: '暖阳奶油', colors: ['#FEF3C7', '#F59E0B', '#EA580C', '#64748B', '#1E293B'] },
  { name: '青绿国风', colors: ['#D1FAE5', '#34D399', '#0F766E', '#E7D8B1', '#B91C1C'] },
  { name: '赛博霓虹', colors: ['#0F172A', '#38BDF8', '#A855F7', '#EC4899', '#FACC15'] },
]

export const STYLE_PRESETS = [
  { id: 'cel_anime', name: '日系赛璐璐', desc: '清透干净二分光影 · 插画立绘常用', swatch: 'linear-gradient(135deg,#38bdf8,#2563eb)' },
  { id: 'impasto', name: '精致半厚涂', desc: '细腻体积光与笔触质感 · 封面海报', swatch: 'linear-gradient(135deg,#f59e0b,#b45309)' },
  { id: 'watercolor', name: '透明水彩手绘', desc: '柔和边缘晕染与轻盈纸感 · 绘本风', swatch: 'linear-gradient(135deg,#34d399,#60a5fa)' },
  { id: 'guofeng', name: '新国风工笔', desc: '细致勾线与矿物设色 · 国潮典藏', swatch: 'linear-gradient(135deg,#0f766e,#b91c1c)' },
  { id: 'cyber_neon', name: '赛博霓虹夜景', desc: '电影级冷暖霓虹轮廓光 · 视觉冲击', swatch: 'linear-gradient(135deg,#4f46e5,#ec4899)' },
]

export const useStudioStore = defineStore('studio', () => {
  const toastMessage = ref<string>('')
  let toastTimer: number | null = null

  const systemStatus = ref<SystemStatus>({
    backendOnline: false,
    inferenceMode: 'hybrid',
    engineRouteMode: 'auto_failover',
    cloudApiFallbackEnabled: true,
    localEngine: 'comfyui',
    comfyuiOnline: false,
    comfyuiUrl: 'http://127.0.0.1:8188',
    bailianConfigured: false,
    bailianVlmModel: 'qwen3.5-flash',
    queueSize: 0,
    gpuBusy: false,
  })

  const projects = ref<ArtworkProject[]>([
    {
      id: 1,
      title: '画室少女 · 插画精修示例项目',
      clientTag: '封面插画',
      status: 'reviewing',
      updatedAt: '2026-12-15 21:41',
      coverUrl: '/demo/v2_neon_edit.webp',
      versions: [
        {
          id: 101,
          parentId: null,
          versionNo: 'V1',
          title: '暖阳画室初稿（EXP-05 文生图基线）',
          mode: 't2i',
          prompt: '二次元商业插画风格，一位戴着贝雷帽的少女画师正在阳光明媚的画室里给画稿上色，精细线稿，柔和赛璐璐光影',
          seed: 42,
          engineUsed: 'ComfyUI · Qwen-Image-2.1 (7B)',
          elapsedSeconds: 46.5,
          width: 768,
          height: 768,
          imageUrl: '/demo/v1_sunny.webp',
          createdAt: '20:48',
          auditStatus: 'pass',
        },
        {
          id: 102,
          parentId: 101,
          versionNo: 'V2',
          title: '夜晚霓虹街景替换（EXP-06B 新Seed修复）',
          mode: 'inpaint',
          prompt: '将图中少女画师背后的画室背景改为夜晚的霓虹城市街景，保留人物、贝雷帽、姿势和画架不变，柔和自然的二次元插画光影',
          seed: 20261215,
          engineUsed: 'ComfyUI · Qwen-Image-2.1 (7B)',
          elapsedSeconds: 44.4,
          width: 768,
          height: 768,
          imageUrl: '/demo/v2_neon_edit.webp',
          createdAt: '21:41',
          auditStatus: 'warning',
        },
      ],
    },
    {
      id: 2,
      title: '少女立绘 · 1024 高精成稿',
      clientTag: '角色立绘',
      status: 'approved',
      updatedAt: '2026-12-15 20:52',
      coverUrl: '/demo/v3_1024_studio.webp',
      versions: [
        {
          id: 201,
          parentId: null,
          versionNo: 'V1',
          title: '1024×1024 高清成稿（EXP-05 复测）',
          mode: 't2i',
          prompt: '二次元商业插画风格，一位戴着贝雷帽的少女画师正在阳光明媚的画室里给单人线稿上色，精细线稿，柔和赛璐璐光影',
          seed: 102402,
          engineUsed: 'ComfyUI · Qwen-Image-2.1 (7B)',
          elapsedSeconds: 47.96,
          width: 1024,
          height: 1024,
          imageUrl: '/demo/v3_1024_studio.webp',
          createdAt: '20:52',
          auditStatus: 'pass',
        },
      ],
    },
  ])

  const auditReports = ref<AuditReport[]>([
    {
      id: 501,
      versionId: 102,
      projectTitle: '画室少女 · 插画精修示例项目',
      versionLabel: 'V2 · 夜晚霓虹街景替换',
      imageUrl: '/demo/v2_neon_edit.webp',
      aiStatus: 'warning',
      aiModel: 'qwen3.5-flash · 阿里云百炼',
      complianceFlags: [],
      scores: {
        composition: 93,
        color_harmony: 89,
        anatomy_structure: 91,
        commercial_readiness: 87,
      },
      suggestions: [
        '合规检查通过：无违规元素，画面适合公开发布与交付。',
        '室内暖光与窗外冷霓虹层次感优秀，建议在人物发丝边缘增加极淡冷青环境反光。',
        '画布内原稿包含双人物草图，如仅需单人设定可用局部精修清理左上角次要线稿。',
      ],
      humanStatus: 'pending',
      reviewerComment: '',
      createdAt: '2026-12-15 21:42',
    },
    {
      id: 502,
      versionId: 201,
      projectTitle: '少女立绘 · 1024 高精成稿',
      versionLabel: 'V1 · 1024×1024 高清成稿',
      imageUrl: '/demo/v3_1024_studio.webp',
      aiStatus: 'pass',
      aiModel: 'qwen3.5-flash · 阿里云百炼',
      complianceFlags: [],
      scores: {
        composition: 95,
        color_harmony: 94,
        anatomy_structure: 92,
        commercial_readiness: 94,
      },
      suggestions: [
        '合规检查通过：画面干净完整，无异常结构与伪影。',
        '1024 分辨率下衣褶与光影表现稳定，可直接导出交付。',
      ],
      humanStatus: 'approved',
      reviewerComment: '画质与构图均达标，准予交付。',
      createdAt: '2026-12-15 20:54',
    },
  ])

  const selectedProjectId = ref<number>(1)
  const selectedVersionId = ref<number>(102)
  const compareMode = ref<boolean>(true)

  const taskMode = ref<TaskMode>('t2i')
  const promptText = ref<string>(
    '将背景替换为细雨蒙蒙的夜晚霓虹街景，人物发丝增加微弱冷蓝边缘光，保持画师姿势与画架不变',
  )
  const selectedPalette = ref<string[]>([...PALETTE_PRESETS[0].colors])
  const selectedStyle = ref<string>('cel_anime')
  const resolution = ref<768 | 1024>(768)
  const steps = ref<number>(8)
  const enginePreference = ref<'auto' | 'local' | 'cloud'>('auto')
  const customUploadUrl = ref<string | null>(null)
  const maskDataUrl = ref<string | null>(null)

  const activeTask = ref<ActiveTaskProgress | null>(null)

  const currentProject = computed(
    () => projects.value.find((p) => p.id === selectedProjectId.value) ?? projects.value[0],
  )

  const currentVersion = computed(() => {
    const proj = currentProject.value
    return proj.versions.find((v) => v.id === selectedVersionId.value) ?? proj.versions[proj.versions.length - 1]
  })

  const parentVersion = computed(() => {
    const cur = currentVersion.value
    if (!cur.parentId) return null
    return currentProject.value.versions.find((v) => v.id === cur.parentId) ?? null
  })

  const currentAudit = computed(() => {
    return (
      auditReports.value.find((a) => a.versionId === currentVersion.value.id) ??
      auditReports.value[0]
    )
  })

  function showToast(msg: string) {
    toastMessage.value = msg
    if (toastTimer) window.clearTimeout(toastTimer)
    toastTimer = window.setTimeout(() => {
      toastMessage.value = ''
    }, 3400)
  }

  async function refreshStatus() {
    systemStatus.value = await fetchSystemStatus()
  }

  function selectProject(projectId: number) {
    selectedProjectId.value = projectId
    const proj = projects.value.find((p) => p.id === projectId)
    if (proj && proj.versions.length > 0) {
      selectedVersionId.value = proj.versions[proj.versions.length - 1].id
      compareMode.value = proj.versions.length > 1
    }
  }

  function selectVersion(versionId: number) {
    selectedVersionId.value = versionId
    customUploadUrl.value = null
  }

  function setCustomUpload(url: string) {
    customUploadUrl.value = url
    compareMode.value = false
    showToast('已载入本地画稿至画布，可直接执行精修或涂抹蒙版')
  }

  function applyTemplate(mode: TaskMode, prompt: string, palette: string[], style: string) {
    taskMode.value = mode
    promptText.value = prompt
    if (palette.length > 0) selectedPalette.value = [...palette]
    if (style) selectedStyle.value = style
    showToast('已套用预设模板参数至精修工作台')
  }

  async function submitStudioTask() {
    const auth = useAuthStore()
    if (!promptText.value.trim()) {
      showToast('请先输入自然语言描述或精修指令')
      return
    }
    const cost = MODE_COSTS[taskMode.value]
    if (auth.user && auth.user.credits_balance < cost) {
      showToast(`余额不足（本次需消耗 ${cost}），请先前往「账户余额与账单」充值或申请额度`)
      return
    }

    const parentSeed = currentVersion.value?.seed ?? null
    const freshSeed = Math.floor(Math.random() * 2_000_000_000) + 100

    if (systemStatus.value.backendOnline && !auth.isOfflineDemoSession) {
      try {
        const res = await submitGenerationTask({
          project_id: currentProject.value.id,
          parent_version_id: currentVersion.value.id,
          parent_seed: parentSeed,
          mode: taskMode.value,
          prompt: promptText.value,
          palette_colors: taskMode.value === 'coloring' ? selectedPalette.value : [],
          style_preset: taskMode.value === 'style_transfer' ? selectedStyle.value : null,
          width: resolution.value,
          height: resolution.value,
          steps: steps.value,
          seed: null,
          engine_preference: enginePreference.value,
        })
        if (auth.user) {
          auth.user.credits_balance = res.remaining_credits
          auth.refreshCredits()
          auth.refreshNotifications()
        }
        activeTask.value = {
          taskId: res.task_id,
          mode: taskMode.value,
          status: 'queued',
          progress: 6,
          stepLabel: `已扣除余额 ${res.credits_charged} · 路由 ${res.engine_route} · Seed #${res.assigned_seed}`,
          assignedSeed: res.assigned_seed,
          compiledPrompt: res.compiled_prompt,
          engineRoute: res.engine_route,
        }
        showToast(`任务已提交：扣除余额 ${res.credits_charged}，当前剩余 ${res.remaining_credits}`)
        subscribeTaskEvents(
          res.task_id,
          (ev) => {
            if (!activeTask.value) return
            activeTask.value.status = (ev.status as ActiveTaskProgress['status']) ?? activeTask.value.status
            activeTask.value.progress = Number(ev.progress ?? activeTask.value.progress)
            activeTask.value.stepLabel = String(ev.step_label ?? activeTask.value.stepLabel)
          },
          () => {
            showToast('异步任务状态机执行完成（SSE 实时推送已校验）')
            refreshStatus()
          },
        )
        return
      } catch (err) {
        showToast(err instanceof Error ? err.message : '任务提交失败')
        return
      }
    }

    auth.deductLocalDemoCredits(cost, `精修任务 [${taskMode.value}]（Seed #${freshSeed}）`)
    activeTask.value = {
      taskId: `demo-${Date.now().toString(36)}`,
      mode: taskMode.value,
      status: 'queued',
      progress: 10,
      stepLabel: `离线演示 · 已扣除余额 ${cost} · 自动新 Seed #${freshSeed}`,
      assignedSeed: freshSeed,
      compiledPrompt: promptText.value,
      engineRoute: enginePreference.value === 'cloud' ? 'cloud_bailian_emergency' : 'local_comfyui_qwen21',
    }
    showToast(`离线演示已扣减余额 ${cost}，正在模拟端云协同精修流程`)

    const stepsSeq: Array<[ActiveTaskProgress['status'], number, string]> = [
      ['running', 30, '编码 Qwen3-VL-8B (w4a8) 视觉与精修指令'],
      ['running', 58, 'Qwen-Image-2.1 (7B) 8 步 Turbo 采样 (4/8)'],
      ['running', 84, 'Qwen-Image-2.1 (7B) 采样完成 + VAE 解码'],
      ['auditing', 95, '云端百炼 qwen3.5-flash 输出审核评分与建议'],
      ['completed', 100, '精修与审核流程完成'],
    ]
    stepsSeq.forEach(([st, prog, label], idx) => {
      window.setTimeout(() => {
        if (!activeTask.value) return
        activeTask.value.status = st
        activeTask.value.progress = prog
        activeTask.value.stepLabel = label
      }, (idx + 1) * 480)
    })
  }

  async function decideAudit(auditId: number, decision: 'approved' | 'rejected', comment: string) {
    const auth = useAuthStore()
    const target = auditReports.value.find((a) => a.id === auditId)
    if (!target) return
    const finalComment =
      comment || (decision === 'approved' ? '人工复审通过，准予导出交付。' : '建议依据 AI 提示精修后重提。')

    if (systemStatus.value.backendOnline && !auth.isOfflineDemoSession) {
      try {
        await submitHumanAuditDecision(auditId, decision, finalComment)
      } catch (err) {
        showToast(err instanceof Error ? err.message : '复审权限校验失败')
        return
      }
    }
    target.humanStatus = decision
    target.reviewerComment = finalComment
    showToast(decision === 'approved' ? '已签发【复审通过】' : '已签发【驳回修改】')
  }

  return {
    toastMessage,
    systemStatus,
    projects,
    auditReports,
    selectedProjectId,
    selectedVersionId,
    compareMode,
    taskMode,
    promptText,
    selectedPalette,
    selectedStyle,
    resolution,
    steps,
    enginePreference,
    customUploadUrl,
    maskDataUrl,
    activeTask,
    currentProject,
    currentVersion,
    parentVersion,
    currentAudit,
    showToast,
    refreshStatus,
    selectProject,
    selectVersion,
    setCustomUpload,
    applyTemplate,
    submitStudioTask,
    decideAudit,
  }
})
