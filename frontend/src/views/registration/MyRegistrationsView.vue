<template>
  <div class="page-container">
    <PageHeader title="我的报名" subtitle="查看已报名、已取消的活动记录" />
    <div class="page-card">
      <div class="filter-bar">
        <el-select
          v-model="filters.status"
          placeholder="报名状态"
          clearable
          style="width: 160px"
          @change="applyFilter"
        >
          <el-option label="全部状态" value="" />
          <el-option label="已报名" value="registered" />
          <el-option label="已取消" value="cancelled" />
        </el-select>
        <el-button @click="fetchList">刷新</el-button>
      </div>

      <el-table v-loading="loading" :data="items" border style="width: 100%">
        <el-table-column label="活动" min-width="200">
          <template #default="{ row }">
            <div class="activity-title">{{ row.activity.title }}</div>
            <div class="muted">{{ row.activity.location }}</div>
          </template>
        </el-table-column>
        <el-table-column label="活动时间" min-width="200">
          <template #default="{ row }">
            <div>{{ row.activity.start_time }}</div>
            <div class="muted">至 {{ row.activity.end_time }}</div>
          </template>
        </el-table-column>
        <el-table-column label="活动状态" width="110">
          <template #default="{ row }">
            <StatusTag type="activity" :value="getActivityDisplayStatus(row.activity)" />
          </template>
        </el-table-column>
        <el-table-column label="报名状态" width="100">
          <template #default="{ row }">
            <StatusTag type="registration" :value="row.status" />
          </template>
        </el-table-column>
        <el-table-column label="报名时间" width="180" prop="registered_at" />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="$router.push(`/activities/${row.activity.id}`)">
              查看活动
            </el-button>
            <el-button
              v-if="row.status === 'registered'"
              link
              type="danger"
              :loading="cancellingId === row.id"
              @click="handleCancel(row)"
            >
              取消报名
            </el-button>
          </template>
        </el-table-column>
        <template #empty>
          <EmptyState description="暂无报名记录" />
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
import { ElMessage, ElMessageBox } from 'element-plus'
import { onMounted, reactive, ref } from 'vue'

import { cancelRegistration, listMyRegistrations } from '@/api/registration'
import EmptyState from '@/components/common/EmptyState.vue'
import PageHeader from '@/components/common/PageHeader.vue'
import StatusTag from '@/components/common/StatusTag.vue'
import { getActivityDisplayStatus } from '@/constants/enums'

const loading = ref(false)
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const cancellingId = ref(null)
const filters = reactive({ status: '' })

async function fetchList() {
  loading.value = true
  try {
    const params = { page: page.value, page_size: pageSize.value }
    if (filters.status) params.status = filters.status
    const data = await listMyRegistrations(params)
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

function handleSizeChange() {
  page.value = 1
  fetchList()
}

async function handleCancel(row) {
  try {
    await ElMessageBox.confirm(`确定取消「${row.activity.title}」的报名吗？`, '取消报名', {
      type: 'warning',
      confirmButtonText: '确定取消',
      cancelButtonText: '再想想',
    })
  } catch {
    return
  }
  cancellingId.value = row.id
  try {
    await cancelRegistration(row.id)
    ElMessage.success('已取消报名')
    await fetchList()
  } catch {
    await fetchList()
  } finally {
    cancellingId.value = null
  }
}

onMounted(fetchList)
</script>

<style scoped>
.activity-title {
  font-weight: 600;
}
</style>
