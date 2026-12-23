<template>
  <div class="page-container">
    <PageHeader
      :title="activity ? `${activity.title} · 报名与签到` : '报名与签到'"
      subtitle="按有效报名名单执行现场签到"
    >
      <template #back>
        <el-button @click="$router.push('/admin/activities')">返回</el-button>
      </template>
      <template #extra>
        <el-button
          v-if="activity"
          @click="$router.push({ path: '/admin/stats', query: { activity_id: activity.id } })"
        >
          查看统计
        </el-button>
      </template>
    </PageHeader>

    <div v-if="activity" class="page-card info-card">
      <div class="info-row">
        <span><strong>地点：</strong>{{ activity.location }}</span>
        <span><strong>时间：</strong>{{ activity.start_time }} 至 {{ activity.end_time }}</span>
        <span
          ><strong>状态：</strong
          ><StatusTag type="activity" :value="getActivityDisplayStatus(activity)"
        /></span>
      </div>
      <el-alert
        v-if="activity.status !== 'published' || activity.is_ended"
        type="warning"
        :closable="false"
        show-icon
        :title="
          activity.status !== 'published'
            ? '当前活动未处于已发布状态，不能执行签到'
            : '活动已结束，不能执行签到'
        "
        class="notice"
      />
    </div>

    <div v-if="stats" class="stat-grid">
      <el-card shadow="never">
        <div class="stat-label">有效报名</div>
        <div class="stat-value">{{ stats.registered_count }}</div>
      </el-card>
      <el-card shadow="never">
        <div class="stat-label">已取消报名</div>
        <div class="stat-value">{{ stats.cancelled_count }}</div>
      </el-card>
      <el-card shadow="never">
        <div class="stat-label">已签到</div>
        <div class="stat-value success">{{ stats.checked_in_count }}</div>
      </el-card>
      <el-card shadow="never">
        <div class="stat-label">未签到</div>
        <div class="stat-value warning">{{ stats.not_checked_in_count }}</div>
      </el-card>
      <el-card shadow="never">
        <div class="stat-label">签到率</div>
        <div class="stat-value primary">{{ stats.checkin_rate }}%</div>
      </el-card>
    </div>

    <div class="page-card">
      <div class="filter-bar">
        <el-input
          v-model="filters.keyword"
          placeholder="搜索姓名或用户名"
          clearable
          maxlength="50"
          style="width: 220px"
          @keyup.enter="applyFilter"
          @clear="applyFilter"
        />
        <el-select v-model="filters.checkin_status" style="width: 160px" @change="applyFilter">
          <el-option label="全部" value="all" />
          <el-option label="已签到" value="checked_in" />
          <el-option label="未签到" value="not_checked_in" />
        </el-select>
        <el-button type="primary" @click="applyFilter">搜索</el-button>
        <el-button @click="resetFilter">重置</el-button>
        <el-button @click="refreshAll">刷新</el-button>
      </div>

      <el-table v-loading="loading" :data="items" border style="width: 100%">
        <el-table-column prop="registration_id" label="报名ID" width="84" align="center" />
        <el-table-column prop="real_name" label="姓名" min-width="100" />
        <el-table-column prop="username" label="用户名" min-width="120" />
        <el-table-column prop="registered_at" label="报名时间" width="180" />
        <el-table-column label="签到状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.checked_in" type="success" size="small">已签到</el-tag>
            <el-tag v-else type="warning" size="small">未签到</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="签到时间" width="180">
          <template #default="{ row }">
            {{ row.checkin_time || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" align="center" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              size="small"
              :disabled="!canCheckin(row)"
              :loading="checkingId === row.registration_id"
              :data-testid="`checkin-btn-${row.registration_id}`"
              @click="handleCheckin(row)"
            >
              {{ row.checked_in ? '已签到' : '签到' }}
            </el-button>
          </template>
        </el-table-column>
        <template #empty>
          <EmptyState description="暂无有效报名记录" />
        </template>
      </el-table>

      <div v-if="total > 0" class="pagination-bar">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          layout="total, prev, pager, next, sizes"
          :page-sizes="[5, 10, 20]"
          @current-change="fetchRoster"
          @size-change="handleSizeChange"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ElMessage, ElMessageBox } from 'element-plus'
import { onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'

import { getActivity } from '@/api/activity'
import { createCheckin, listRoster } from '@/api/checkin'
import { getActivityStats } from '@/api/stats'
import EmptyState from '@/components/common/EmptyState.vue'
import PageHeader from '@/components/common/PageHeader.vue'
import StatusTag from '@/components/common/StatusTag.vue'
import { getActivityDisplayStatus } from '@/constants/enums'

const route = useRoute()
const activityId = route.params.id

const activity = ref(null)
const stats = ref(null)
const loading = ref(false)
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const checkingId = ref(null)
const filters = reactive({ keyword: '', checkin_status: 'all' })

function canCheckin(row) {
  if (!activity.value) return false
  return activity.value.status === 'published' && !activity.value.is_ended && !row.checked_in
}

async function loadActivityData() {
  try {
    const [activityData, statsData] = await Promise.all([
      getActivity(activityId),
      getActivityStats(activityId),
    ])
    activity.value = activityData
    stats.value = statsData
  } catch {
    activity.value = null
    stats.value = null
  }
}

async function fetchRoster() {
  loading.value = true
  try {
    const params = { page: page.value, page_size: pageSize.value }
    if (filters.keyword.trim()) params.keyword = filters.keyword.trim()
    if (filters.checkin_status && filters.checkin_status !== 'all') {
      params.checkin_status = filters.checkin_status
    }
    const data = await listRoster(activityId, params)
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
  fetchRoster()
}

function resetFilter() {
  filters.keyword = ''
  filters.checkin_status = 'all'
  applyFilter()
}

function handleSizeChange() {
  page.value = 1
  fetchRoster()
}

async function refreshAll() {
  await Promise.all([loadActivityData(), fetchRoster()])
}

async function handleCheckin(row) {
  try {
    await ElMessageBox.confirm(
      `确定为「${row.real_name}（${row.username}）」执行签到吗？`,
      '执行签到',
      {
        type: 'warning',
        confirmButtonText: '确认签到',
        cancelButtonText: '取消',
      }
    )
  } catch {
    return
  }
  checkingId.value = row.registration_id
  try {
    await createCheckin(row.registration_id)
    ElMessage.success('签到成功')
  } catch {
    // 错误提示已由请求层统一处理；失败后刷新以展示最新状态
  } finally {
    checkingId.value = null
    await Promise.all([loadActivityData(), fetchRoster()])
  }
}

onMounted(async () => {
  await Promise.all([loadActivityData(), fetchRoster()])
})
</script>

<style scoped>
.info-card {
  margin-bottom: 16px;
}
.info-row {
  display: flex;
  flex-wrap: wrap;
  gap: 12px 28px;
  align-items: center;
}
.notice {
  margin-top: 12px;
}
.stat-card-label {
  color: var(--ch-text-secondary);
}
.stat-grid :deep(.el-card__body) {
  padding: 14px 16px;
}
.stat-label {
  font-size: 13px;
  color: var(--ch-text-secondary);
  margin-bottom: 6px;
}
.stat-value {
  font-size: 24px;
  font-weight: 700;
}
.stat-value.success {
  color: #67c23a;
}
.stat-value.warning {
  color: #e6a23c;
}
.stat-value.primary {
  color: var(--ch-primary);
}
</style>
