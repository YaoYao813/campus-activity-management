<template>
  <div class="page-container">
    <PageHeader title="活动列表" subtitle="浏览校园活动，查看详情并报名参加">
      <template #extra>
        <el-button
          v-if="userStore.isAdmin"
          type="primary"
          @click="$router.push('/admin/activities')"
        >
          进入活动管理
        </el-button>
      </template>
    </PageHeader>

    <div class="page-card">
      <div class="filter-bar">
        <el-input
          v-model="filters.keyword"
          placeholder="搜索活动标题"
          clearable
          maxlength="50"
          style="width: 240px"
          @keyup.enter="applyFilter"
          @clear="applyFilter"
        />
        <el-select
          v-model="filters.status"
          placeholder="活动状态"
          clearable
          style="width: 160px"
          @change="applyFilter"
        >
          <el-option label="全部状态" value="" />
          <el-option v-if="userStore.isAdmin" label="草稿" value="draft" />
          <el-option label="已发布" value="published" />
          <el-option label="已取消" value="cancelled" />
        </el-select>
        <el-button type="primary" @click="applyFilter">搜索</el-button>
        <el-button @click="resetFilter">重置</el-button>
      </div>

      <el-table v-loading="loading" :data="items" border style="width: 100%">
        <el-table-column label="活动名称" min-width="200">
          <template #default="{ row }">
            <router-link :to="`/activities/${row.id}`" class="title-link">
              {{ row.title }}
            </router-link>
            <div class="muted">{{ row.location }}</div>
          </template>
        </el-table-column>
        <el-table-column label="活动时间" min-width="200">
          <template #default="{ row }">
            <div>{{ row.start_time }}</div>
            <div class="muted">至 {{ row.end_time }}</div>
          </template>
        </el-table-column>
        <el-table-column label="名额" width="110" align="center">
          <template #default="{ row }">
            <div>{{ row.registered_count }} / {{ row.capacity }}</div>
            <div class="muted">剩余 {{ row.remaining_slots }}</div>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100" align="center">
          <template #default="{ row }">
            <StatusTag type="activity" :value="getActivityDisplayStatus(row)" />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="110" align="center" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="goDetail(row.id)">查看详情</el-button>
          </template>
        </el-table-column>
        <template #empty>
          <EmptyState description="暂无符合条件的活动" />
        </template>
      </el-table>

      <div v-if="total > 0" class="pagination-bar">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          layout="total, prev, pager, next, sizes"
          :page-sizes="[5, 10, 20]"
          @current-change="fetchList"
          @size-change="handleSizeChange"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'

import { listActivities } from '@/api/activity'
import EmptyState from '@/components/common/EmptyState.vue'
import PageHeader from '@/components/common/PageHeader.vue'
import StatusTag from '@/components/common/StatusTag.vue'
import { getActivityDisplayStatus } from '@/constants/enums'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()

const loading = ref(false)
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const filters = reactive({ keyword: '', status: '' })

async function fetchList() {
  loading.value = true
  try {
    const params = { page: page.value, page_size: pageSize.value }
    if (filters.keyword.trim()) params.keyword = filters.keyword.trim()
    if (filters.status) params.status = filters.status
    const data = await listActivities(params)
    items.value = data.items
    total.value = data.total
  } catch {
    items.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

function applyFilter() {
  page.value = 1
  fetchList()
}

function resetFilter() {
  filters.keyword = ''
  filters.status = ''
  applyFilter()
}

function handleSizeChange() {
  page.value = 1
  fetchList()
}

function goDetail(id) {
  router.push(`/activities/${id}`)
}

onMounted(fetchList)
</script>

<style scoped>
.title-link {
  font-weight: 600;
  font-size: 15px;
}
</style>
