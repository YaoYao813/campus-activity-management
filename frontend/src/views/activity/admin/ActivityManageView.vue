<template>
  <div class="page-container">
    <PageHeader title="活动管理" subtitle="创建、发布、编辑、取消与删除活动">
      <template #extra>
        <el-button type="primary" @click="$router.push('/admin/activities/new')">
          新建活动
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
          <el-option label="草稿" value="draft" />
          <el-option label="已发布" value="published" />
          <el-option label="已取消" value="cancelled" />
        </el-select>
        <el-button type="primary" @click="applyFilter">搜索</el-button>
        <el-button @click="resetFilter">重置</el-button>
      </div>

      <el-table v-loading="loading" :data="items" border style="width: 100%">
        <el-table-column prop="id" label="ID" width="64" align="center" />
        <el-table-column label="活动" min-width="200">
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
        <el-table-column label="报名 / 上限" width="120" align="center">
          <template #default="{ row }"> {{ row.registered_count }} / {{ row.capacity }} </template>
        </el-table-column>
        <el-table-column label="状态" width="96" align="center">
          <template #default="{ row }">
            <StatusTag type="activity" :value="getActivityDisplayStatus(row)" />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="330" fixed="right">
          <template #default="{ row }">
            <div class="row-actions">
              <el-button
                v-if="canEdit(row)"
                link
                type="primary"
                @click="$router.push(`/admin/activities/${row.id}/edit`)"
              >
                编辑
              </el-button>
              <el-button
                v-if="row.status === 'draft'"
                link
                type="success"
                @click="handlePublish(row)"
              >
                发布
              </el-button>
              <el-button v-if="canCancel(row)" link type="warning" @click="handleCancel(row)">
                取消
              </el-button>
              <el-button
                v-if="row.status === 'draft'"
                link
                type="danger"
                @click="handleDelete(row)"
              >
                删除
              </el-button>
              <el-button
                link
                type="primary"
                @click="$router.push(`/admin/activities/${row.id}/attendance`)"
              >
                报名与签到
              </el-button>
              <el-button
                link
                @click="$router.push({ path: '/admin/stats', query: { activity_id: row.id } })"
              >
                统计
              </el-button>
            </div>
          </template>
        </el-table-column>
        <template #empty>
          <EmptyState description="暂无活动，点击右上角新建活动" />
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

import { cancelActivity, deleteActivity, listActivities, publishActivity } from '@/api/activity'
import EmptyState from '@/components/common/EmptyState.vue'
import PageHeader from '@/components/common/PageHeader.vue'
import StatusTag from '@/components/common/StatusTag.vue'
import { getActivityDisplayStatus } from '@/constants/enums'

const loading = ref(false)
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const filters = reactive({ keyword: '', status: '' })

function canEdit(row) {
  return row.status !== 'cancelled' && !row.is_ended
}

function canCancel(row) {
  return row.status !== 'cancelled' && !row.is_ended
}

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

async function handlePublish(row) {
  try {
    await publishActivity(row.id)
    ElMessage.success('发布成功')
    await fetchList()
  } catch {
    await fetchList()
  }
}

async function handleCancel(row) {
  try {
    await ElMessageBox.confirm(`确定取消活动「${row.title}」吗？取消后不可恢复。`, '取消活动', {
      type: 'warning',
      confirmButtonText: '确定取消',
      cancelButtonText: '再想想',
    })
  } catch {
    return
  }
  try {
    await cancelActivity(row.id)
    ElMessage.success('活动已取消')
  } catch {
    // 错误提示已由请求层统一处理
  }
  await fetchList()
}

async function handleDelete(row) {
  try {
    await ElMessageBox.confirm(`确定删除草稿「${row.title}」吗？`, '删除活动', {
      type: 'warning',
      confirmButtonText: '确定删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await deleteActivity(row.id)
    ElMessage.success('删除成功')
  } catch {
    // 错误提示已由请求层统一处理
  }
  await fetchList()
}

onMounted(fetchList)
</script>

<style scoped>
.title-link {
  font-weight: 600;
}
.row-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 8px;
}
.row-actions .el-button + .el-button {
  margin-left: 0;
}
</style>
