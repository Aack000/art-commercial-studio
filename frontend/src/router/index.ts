import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/authStore'
import PortalView from '@/views/PortalView.vue'
import LoginView from '@/views/LoginView.vue'
import WorkspaceLayout from '@/views/WorkspaceLayout.vue'
import PipelineWorkflowView from '@/views/PipelineWorkflowView.vue'
import StudioWorkbenchView from '@/views/StudioWorkbenchView.vue'
import ProjectsGalleryView from '@/components/ProjectsGalleryView.vue'
import TemplatesAssetsView from '@/views/TemplatesAssetsView.vue'
import CreditsWalletView from '@/views/CreditsWalletView.vue'
import NotificationsView from '@/views/NotificationsView.vue'
import ProfileView from '@/views/ProfileView.vue'
import AuditConsoleView from '@/components/AuditConsoleView.vue'
import AdminRolesView from '@/views/AdminRolesView.vue'
import OpsCenterView from '@/views/OpsCenterView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'portal', component: PortalView },
    { path: '/login', name: 'login', component: LoginView },
    {
      path: '/app',
      component: WorkspaceLayout,
      meta: { requiresAuth: true },
      redirect: '/app/pipeline',
      children: [
        { path: 'pipeline', name: 'pipeline', component: PipelineWorkflowView, meta: { title: '一条龙精修流程' } },
        { path: 'studio', name: 'studio', component: StudioWorkbenchView, meta: { title: '独立创作与精修工作台' } },
        { path: 'projects', name: 'projects', component: ProjectsGalleryView, meta: { title: '项目与版本树' } },
        { path: 'templates', name: 'templates', component: TemplatesAssetsView, meta: { title: '素材与预设模板库' } },
        { path: 'credits', name: 'credits', component: CreditsWalletView, meta: { title: '账户余额与账单' } },
        { path: 'notifications', name: 'notifications', component: NotificationsView, meta: { title: '消息通知中心' } },
        { path: 'profile', name: 'profile', component: ProfileView, meta: { title: '个人中心' } },
        {
          path: 'audit',
          name: 'audit',
          component: AuditConsoleView,
          meta: { roles: ['reviewer', 'admin'], title: '人工复审与业务治理台' },
        },
        {
          path: 'admin',
          name: 'admin',
          component: AdminRolesView,
          meta: { roles: ['admin'], title: '账号与角色权限管理' },
        },
        {
          path: 'ops',
          name: 'ops',
          component: OpsCenterView,
          meta: { roles: ['admin'], title: '算力运维与审计日志' },
        },
      ],
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (!auth.initialized) {
    await auth.bootstrap()
  }

  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }

  const allowedRoles = to.meta.roles as string[] | undefined
  if (allowedRoles && auth.user && !allowedRoles.includes(auth.user.role)) {
    return { path: '/app/pipeline' }
  }
  return true
})

export default router
