<script setup lang="ts">
import { BookTemplate, Plus, Trash2, Wand2 } from 'lucide-vue-next'
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import AlpineGlassCard from '@/components/AlpineGlassCard.vue'
import { apiCreateTemplate, apiDeleteTemplate, apiListTemplates } from '@/services/api'
import { useAuthStore } from '@/stores/authStore'
import { useStudioStore } from '@/stores/studioStore'
import type { PresetTemplateItem, TaskMode } from '@/types/studio'

const auth = useAuthStore()
const studio = useStudioStore()
const router = useRouter()

const templates = ref<PresetTemplateItem[]>([])
const showCreate = ref(false)
const form = ref({
  name: '',
  mode: 'coloring' as TaskMode,
  category: '线稿上色',
  prompt_template: '',
  description: '',
})

async function loadTemplates() {
  if (auth.isOfflineDemoSession) {
    templates.value = [
      {
        id: 1,
        name: '冰川清透赛璐璐上色',
        mode: 'coloring',
        category: '线稿上色',
        prompt_template: '严格保留原线稿轮廓，采用清透日系赛璐璐二分上色，冷暖高光层次分明',
        palette: ['#E0F2FE', '#38BDF8', '#1E3A8A', '#FDE68A', '#F8FAFC'],
        style_preset: 'cel_anime',
        description: '适合轻小说封面与清爽二次元立绘线稿上色',
        created_by: 'admin',
        created_at: '2026-12-18',
      },
      {
        id: 2,
        name: '标准角色三视图设定表',
        mode: 'turnaround',
        category: '角色设定',
        prompt_template: '输出角色正面、侧面、背面三视图标准设定表，纯浅灰无杂物背景，服装配饰一致',
        palette: [],
        style_preset: 'cel_anime',
        description: '用于角色设计稿快速定型与规范交付',
        created_by: 'admin',
        created_at: '2026-12-18',
      },
    ]
    return
  }
  try {
    templates.value = await apiListTemplates()
  } catch (err) {
    studio.showToast(err instanceof Error ? err.message : '加载预设模板失败')
  }
}

onMounted(loadTemplates)

function useTemplate(tpl: PresetTemplateItem) {
  studio.applyTemplate(tpl.mode, tpl.prompt_template, tpl.palette, tpl.style_preset)
  router.push(`/app/studio?mode=${tpl.mode}`)
}

async function submitCreate() {
  if (!form.value.name.trim() || !form.value.prompt_template.trim()) return
  try {
    const created = await apiCreateTemplate({
      ...form.value,
      palette: [],
      style_preset: '',
    })
    templates.value.unshift(created)
    showCreate.value = false
    form.value = { name: '', mode: 'coloring', category: '线稿上色', prompt_template: '', description: '' }
    studio.showToast('新预设模板已发布至全站模板库')
  } catch (err) {
    studio.showToast(err instanceof Error ? err.message : '创建模板失败')
  }
}

async function removeTemplate(id: number) {
  try {
    await apiDeleteTemplate(id)
    templates.value = templates.value.filter((t) => t.id !== id)
    studio.showToast('已下线该预设模板')
  } catch (err) {
    studio.showToast(err instanceof Error ? err.message : '操作失败')
  }
}
</script>

<template>
  <section class="page-scroll">
    <div class="page-head glass-strong">
      <div>
        <h1><BookTemplate :size="22" style="vertical-align: -4px; margin-right: 8px" />素材与预设模板库</h1>
        <p class="page-sub">复用经过验证的精修提示词与商业色板模板；审核与管理员可维护官方预设库</p>
      </div>
      <button v-if="auth.isReviewerOrAdmin" class="btn btn-primary btn-pill" @click="showCreate = !showCreate">
        <Plus :size="15" />
        <span>{{ showCreate ? '收起新建表单' : '新增预设模板' }}</span>
      </button>
    </div>

    <div v-if="showCreate" class="create-box glass-strong">
      <h3>新建官方预设模板</h3>
      <div class="create-grid">
        <input v-model="form.name" class="field-input" placeholder="模板名称，例如：暖阳水彩线稿上色" />
        <select v-model="form.mode" class="field-select">
          <option value="t2i">自然语言文生图 (t2i)</option>
          <option value="coloring">线稿上色与配色 (coloring)</option>
          <option value="inpaint">局部 / 指令精修 (inpaint)</option>
          <option value="turnaround">角色直出三视图 (turnaround)</option>
          <option value="style_transfer">多画风改造 (style_transfer)</option>
        </select>
        <input v-model="form.category" class="field-input" placeholder="分类标签" />
      </div>
      <textarea v-model="form.prompt_template" class="field-textarea" placeholder="输入标准精修提示词模板..." />
      <input v-model="form.description" class="field-input" placeholder="适用场景简述" />
      <div>
        <button class="btn btn-primary" @click="submitCreate">发布模板</button>
      </div>
    </div>

    <div class="tpl-grid">
      <AlpineGlassCard v-for="tpl in templates" :key="tpl.id" :tag="`${tpl.category} · ${tpl.mode}`">
        <h3 class="tpl-title">{{ tpl.name }}</h3>
        <p class="tpl-desc">{{ tpl.description }}</p>
        <p class="tpl-prompt">{{ tpl.prompt_template }}</p>
        <div v-if="tpl.palette.length" class="swatches">
          <span v-for="c in tpl.palette" :key="c" class="sw" :style="{ background: c }" :title="c"></span>
        </div>
        <div class="tpl-actions">
          <button class="btn btn-primary" @click="useTemplate(tpl)">
            <Wand2 :size="15" />
            <span>一键套用至工作台</span>
          </button>
          <button v-if="auth.isReviewerOrAdmin" class="btn btn-danger" @click="removeTemplate(tpl.id)">
            <Trash2 :size="15" />
          </button>
        </div>
      </AlpineGlassCard>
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

.create-box {
  padding: 22px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.create-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.tpl-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(330px, 1fr));
  gap: 16px;
}

.tpl-title {
  font-size: 18px;
  font-weight: 600;
  margin-bottom: 6px;
}

.tpl-desc {
  font-size: 14px;
  color: var(--text-secondary);
  margin-bottom: 10px;
}

.tpl-prompt {
  font-size: 13.5px;
  color: var(--text-muted);
  background: var(--glass-subtle);
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  margin-bottom: 12px;
}

.swatches {
  display: flex;
  gap: 6px;
  margin-bottom: 14px;
}

.sw {
  width: 24px;
  height: 10px;
  border-radius: 4px;
  border: 1px solid var(--border-hair);
}

.tpl-actions {
  display: flex;
  gap: 8px;
}

.tpl-actions .btn-primary {
  flex: 1;
}
</style>
