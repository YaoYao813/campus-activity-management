<template>
  <el-container class="layout">
    <el-header class="layout-header">
      <div class="brand">CampusHub</div>
      <div class="user-area">
        <span class="user-name">{{ userStore.user?.real_name }}</span>
        <el-tag :type="roleMeta.tagType" size="small">{{ roleMeta.label }}</el-tag>
        <el-button size="small" @click="handleLogout">退出登录</el-button>
      </div>
    </el-header>
    <el-container class="layout-body">
      <el-aside v-if="!isNarrow" width="200px" class="layout-aside">
        <el-menu :default-active="activeMenu" router class="side-menu">
          <el-menu-item v-for="item in menuItems" :key="item.path" :index="item.path">
            {{ item.label }}
          </el-menu-item>
        </el-menu>
      </el-aside>
      <el-main class="layout-main">
        <el-menu
          v-if="isNarrow"
          :default-active="activeMenu"
          mode="horizontal"
          router
          class="mobile-menu"
        >
          <el-menu-item v-for="item in menuItems" :key="item.path" :index="item.path">
            {{ item.label }}
          </el-menu-item>
        </el-menu>
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ElMessage } from 'element-plus'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { ROLE_META } from '@/constants/enums'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const isNarrow = ref(typeof window !== 'undefined' && window.innerWidth <= 768)

function onResize() {
  isNarrow.value = window.innerWidth <= 768
}

onMounted(() => window.addEventListener('resize', onResize))
onBeforeUnmount(() => window.removeEventListener('resize', onResize))

const roleMeta = computed(() => ROLE_META[userStore.role] || { label: '未知', tagType: 'info' })

const menuItems = computed(() => {
  if (userStore.isAdmin) {
    return [
      { path: '/admin/activities', label: '活动管理' },
      { path: '/admin/stats', label: '数据统计' },
    ]
  }
  return [
    { path: '/activities', label: '活动列表' },
    { path: '/my/registrations', label: '我的报名' },
  ]
})

const activeMenu = computed(() => {
  if (route.path.startsWith('/admin/activities')) return '/admin/activities'
  if (route.path.startsWith('/admin/stats')) return '/admin/stats'
  if (route.path.startsWith('/my/registrations')) return '/my/registrations'
  if (route.path.startsWith('/activities')) return '/activities'
  return route.path
})

function handleLogout() {
  userStore.logout()
  ElMessage.success('已退出登录')
  router.push('/login')
}
</script>

<style scoped>
.layout {
  min-height: 100vh;
}
.layout-header {
  height: var(--ch-header-height);
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #1f2a44;
  color: #fff;
  padding: 0 20px;
}
.brand {
  font-size: 20px;
  font-weight: 700;
  letter-spacing: 0.5px;
}
.user-area {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.user-name {
  font-size: 14px;
}
.layout-body {
  min-height: calc(100vh - var(--ch-header-height));
}
.layout-aside {
  background: #fff;
  border-right: 1px solid var(--ch-border);
}
.side-menu {
  border-right: none;
  height: 100%;
}
.layout-main {
  padding: 0;
  min-width: 0;
}
.mobile-menu {
  margin-bottom: 12px;
}
@media (max-width: 768px) {
  .layout-header {
    padding: 0 12px;
  }
  .user-name {
    display: none;
  }
}
</style>
