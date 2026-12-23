import { createRouter, createWebHistory } from 'vue-router'

import MainLayout from '@/layouts/MainLayout.vue'
import { useUserStore } from '@/stores/user'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/auth/LoginView.vue'),
    meta: { guest: true },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/auth/RegisterView.vue'),
    meta: { guest: true },
  },
  {
    path: '/',
    component: MainLayout,
    redirect: '/activities',
    children: [
      {
        path: 'activities',
        name: 'ActivityList',
        component: () => import('@/views/activity/ActivityListView.vue'),
        meta: { requiresAuth: true },
      },
      {
        path: 'activities/:id',
        name: 'ActivityDetail',
        component: () => import('@/views/activity/ActivityDetailView.vue'),
        meta: { requiresAuth: true },
      },
      {
        path: 'my/registrations',
        name: 'MyRegistrations',
        component: () => import('@/views/registration/MyRegistrationsView.vue'),
        meta: { requiresAuth: true, roles: ['student'] },
      },
      {
        path: 'admin/activities',
        name: 'AdminActivityManage',
        component: () => import('@/views/activity/admin/ActivityManageView.vue'),
        meta: { requiresAuth: true, roles: ['admin'] },
      },
      {
        path: 'admin/activities/new',
        name: 'AdminActivityCreate',
        component: () => import('@/views/activity/admin/ActivityFormView.vue'),
        meta: { requiresAuth: true, roles: ['admin'] },
      },
      {
        path: 'admin/activities/:id/edit',
        name: 'AdminActivityEdit',
        component: () => import('@/views/activity/admin/ActivityFormView.vue'),
        meta: { requiresAuth: true, roles: ['admin'] },
      },
      {
        path: 'admin/activities/:id/attendance',
        name: 'AdminAttendance',
        component: () => import('@/views/checkin/AttendanceView.vue'),
        meta: { requiresAuth: true, roles: ['admin'] },
      },
      {
        path: 'admin/stats',
        name: 'AdminStats',
        component: () => import('@/views/stats/StatsView.vue'),
        meta: { requiresAuth: true, roles: ['admin'] },
      },
    ],
  },
  {
    path: '/403',
    name: 'Forbidden',
    component: () => import('@/views/error/ForbiddenView.vue'),
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('@/views/error/NotFoundView.vue'),
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  const userStore = useUserStore()
  if (userStore.token && !userStore.user) {
    try {
      await userStore.fetchMe()
    } catch {
      userStore.logout()
      return { path: '/login', query: { redirect: to.fullPath } }
    }
  }
  if (to.meta.requiresAuth && !userStore.token) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (to.meta.guest && userStore.token) {
    return userStore.homePath
  }
  if (to.meta.roles && !to.meta.roles.includes(userStore.user?.role)) {
    return '/403'
  }
  return true
})

export default router
