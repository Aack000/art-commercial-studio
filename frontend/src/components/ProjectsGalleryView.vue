<script setup lang="ts">
import { Download, ExternalLink, FolderKanban, Stamp } from 'lucide-vue-next'
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import AlpineGlassCard from '@/components/AlpineGlassCard.vue'
import { useStudioStore } from '@/stores/studioStore'
import type { ArtworkProject } from '@/types/studio'

const store = useStudioStore()
const router = useRouter()
const watermarkText = ref('样稿预览 · 插画作品精修系统')

function statusMap(status: ArtworkProject['status']) {
  switch (status) {
    case 'approved':
      return { text: '已复审可交付', cls: 'ok' }
    case 'reviewing':
      return { text: '待人工复审', cls: 'warn' }
    case 'delivered':
      return { text: '已归档交付', cls: 'info' }
    default:
      return { text: '创作中', cls: '' }
  }
}

function openInStudio(projectId: number) {
  store.selectProject(projectId)
  router.push('/app/studio?mode=inpaint')
}

async function exportWithWatermark(project: ArtworkProject) {
  const img = new Image()
  img.crossOrigin = 'anonymous'
  img.src = project.coverUrl
  await new Promise<void>((resolve, reject) => {
    img.onload = () => resolve()
    img.onerror = () => reject()
  })

  const canvas = document.createElement('canvas')
  canvas.width = img.naturalWidth
  canvas.height = img.naturalHeight
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  ctx.drawImage(img, 0, 0)
  ctx.save()
  ctx.translate(canvas.width / 2, canvas.height / 2)
  ctx.rotate((-24 * Math.PI) / 180)
  ctx.font = `600 ${Math.max(20, Math.round(canvas.width / 26))}px sans-serif`
  ctx.fillStyle = 'rgba(255, 255, 255, 0.32)'
  ctx.textAlign = 'center'
  for (let y = -canvas.height; y <= canvas.height; y += 160) {
    ctx.fillText(watermarkText.value, 0, y)
  }
  ctx.restore()

  const a = document.createElement('a')
  a.href = canvas.toDataURL('image/png')
  a.download = `${project.title}_水印样稿.png`
  a.click()
  store.showToast('已导出带自定义水印的交付样稿 PNG')
}
</script>

<template>
  <section class="page-wrap">
    <div class="page-head glass-strong">
      <div>
        <h1><FolderKanban :size="22" style="vertical-align: -4px; margin-right: 8px" />我的项目与版本树</h1>
        <p class="page-sub">归档管理作品的每一次精修迭代，支持快速回滚至任意历史版本与水印样稿导出</p>
      </div>

      <div class="wm-box">
        <Stamp :size="16" />
        <input v-model="watermarkText" class="field-input wm-input" placeholder="自定义水印文字" />
      </div>
    </div>

    <div class="gallery-grid">
      <AlpineGlassCard
        v-for="(proj, idx) in store.projects"
        :key="proj.id"
        :tag="`PROJECT 0${idx + 1} · ${proj.clientTag}`"
      >
        <div class="card-cover">
          <img :src="proj.coverUrl" :alt="proj.title" />
          <span class="badge cover-badge" :class="statusMap(proj.status).cls">
            {{ statusMap(proj.status).text }}
          </span>
        </div>

        <div class="card-body">
          <h3>{{ proj.title }}</h3>
          <div class="meta-row mono">
            <span>{{ proj.versions.length }} 个版本节点</span>
            <span>更新：{{ proj.updatedAt }}</span>
          </div>

          <div class="card-actions">
            <button class="btn btn-primary" @click="openInStudio(proj.id)">
              <ExternalLink :size="15" />
              <span>打开继续精修</span>
            </button>
            <button class="btn" @click="exportWithWatermark(proj)">
              <Download :size="15" />
              <span>导出水印样稿</span>
            </button>
          </div>
        </div>
      </AlpineGlassCard>
    </div>
  </section>
</template>

<style scoped>
.page-wrap {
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
  margin-top: 4px;
  color: var(--text-secondary);
  font-size: 14.5px;
}

.wm-box {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--brand);
}

.wm-input {
  width: 280px;
}

.gallery-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
  gap: 18px;
}

.card-cover {
  position: relative;
  aspect-ratio: 16 / 11;
  border-radius: var(--radius-md);
  overflow: hidden;
  border: 1px solid var(--border-hair);
  margin-bottom: 14px;
}

.card-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.cover-badge {
  position: absolute;
  top: 10px;
  right: 10px;
  background: var(--glass-hover);
}

.card-body {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.card-body h3 {
  font-size: 18px;
  font-weight: 700;
}

.meta-row {
  display: flex;
  justify-content: space-between;
  font-size: 12.5px;
  color: var(--text-muted);
}

.card-actions {
  margin-top: 6px;
  display: flex;
  gap: 10px;
}

.card-actions .btn {
  flex: 1;
}
</style>
