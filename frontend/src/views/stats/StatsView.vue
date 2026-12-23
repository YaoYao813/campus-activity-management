<template>
  <div class="page-container">
    <PageHeader title="数据统计" subtitle="基于真实报名与签到数据实时聚合">
      <template #extra>
        <el-button @click="refreshAll">刷新数据</el-button>
      </template>
    </PageHeader>

    <div v-loading="loading" class="page-card overview-card">
      <h3 class="section-title">总览</h3>
      <template v-if="overview">
        <div class="stat-grid">
          <el-card shadow="never">
            <div class="stat-label">活动总数</div>
            <div class="stat-value">{{ overview.activity_total }}</div>
          </el-card>
          <el-card shadow="never">
            <div class="stat-label">草稿</div>
            <div class="stat-value">{{ overview.draft_count }}</div>
          </el-card>
          <el-card shadow="never">
            <div class="stat-label">已发布</div>
            <div class="stat-value">{{ overview.published_count }}</div>
          </el-card>
          <el-card shadow="never">
            <div class="stat-label">已取消活动</div>
            <div class="stat-value">{{ overview.cancelled_count }}</div>
          </el-card>
          <el-card shadow="never">
            <div class="stat-label">有效报名总数</div>
            <div class="stat-value">{{ overview.registration_total }}</div>
          </el-card>
          <el-card shadow="never">
            <div class="stat-label">签到总数</div>
            <div class="stat-value success">{{ overview.checkin_total }}</div>
          </el-card>
          <el-card shadow="never">
            <div class="stat-label">总签到率</div>
            <div class="stat-value primary">{{ overview.overall_checkin_rate }}%</div>
          </el-card>
        </div>

        <div class="chart-grid">
          <div class="chart-box">
            <h4 class="chart-title">Top5 活动报名与签到</h4>
            <EmptyState
              v-if="overview.top_activities.length === 0"
              description="暂无活动统计数据"
            />
            <div
              v-show="overview.top_activities.length > 0"
              ref="barChartRef"
              class="chart-canvas"
            ></div>
          </div>
          <div class="chart-box">
            <h4 class="chart-title">总报名签到占比</h4>
            <EmptyState v-if="overview.registration_total === 0" description="暂无报名数据" />
            <div
              v-show="overview.registration_total > 0"
              ref="pieChartRef"
              class="chart-canvas"
            ></div>
          </div>
        </div>
      </template>
    </div>

    <div class="page-card activity-stats-card">
      <h3 class="section-title">单活动统计</h3>
      <div class="filter-bar">
        <el-select
          v-model="selectedActivityId"
          placeholder="请选择活动"
          filterable
          clearable
          style="width: 320px"
          @change="handleActivityChange"
        >
          <el-option
            v-for="item in activityOptions"
            :key="item.id"
            :label="`${item.title}（${ACTIVITY_DISPLAY_META[getActivityDisplayStatus(item)]?.label || ''}）`"
            :value="item.id"
          />
        </el-select>
        <el-button
          v-if="selectedActivityId"
          @click="$router.push(`/admin/activities/${selectedActivityId}/attendance`)"
        >
          去签到名单
        </el-button>
      </div>

      <el-empty v-if="!selectedActivityId" description="请选择一个活动查看统计" />
      <div v-else v-loading="loadingStats">
        <template v-if="activityStats">
          <div class="activity-stats-head">
            <strong>{{ activityStats.title }}</strong>
            <StatusTag
              type="activity"
              :value="getActivityDisplayStatus(selectedActivityForStatus)"
            />
            <span class="muted">人数上限：{{ activityStats.capacity }}</span>
          </div>
          <div class="stat-grid">
            <el-card shadow="never">
              <div class="stat-label">有效报名</div>
              <div class="stat-value">{{ activityStats.registered_count }}</div>
            </el-card>
            <el-card shadow="never">
              <div class="stat-label">已取消报名</div>
              <div class="stat-value">{{ activityStats.cancelled_count }}</div>
            </el-card>
            <el-card shadow="never">
              <div class="stat-label">已签到</div>
              <div class="stat-value success">{{ activityStats.checked_in_count }}</div>
            </el-card>
            <el-card shadow="never">
              <div class="stat-label">未签到</div>
              <div class="stat-value warning">{{ activityStats.not_checked_in_count }}</div>
            </el-card>
            <el-card shadow="never">
              <div class="stat-label">签到率</div>
              <div class="stat-value primary">{{ activityStats.checkin_rate }}%</div>
            </el-card>
          </div>
        </template>
        <EmptyState v-else description="暂无可展示的统计数据" />
      </div>
    </div>
  </div>
</template>

<script setup>
import * as echarts from 'echarts'
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'

import { listActivities } from '@/api/activity'
import { getActivityStats, getOverviewStats } from '@/api/stats'
import EmptyState from '@/components/common/EmptyState.vue'
import PageHeader from '@/components/common/PageHeader.vue'
import StatusTag from '@/components/common/StatusTag.vue'
import { ACTIVITY_DISPLAY_META, getActivityDisplayStatus } from '@/constants/enums'

const route = useRoute()

const loading = ref(false)
const overview = ref(null)
const activityOptions = ref([])
const selectedActivityId = ref(null)
const loadingStats = ref(false)
const activityStats = ref(null)

const selectedActivityForStatus = computed(() => {
  const option = activityOptions.value.find((item) => item.id === selectedActivityId.value)
  if (option) return { status: option.status, is_ended: option.is_ended }
  return { status: activityStats.value?.status || 'draft', is_ended: false }
})

const barChartRef = ref(null)
const pieChartRef = ref(null)
let barChart = null
let pieChart = null

function disposeCharts() {
  if (barChart) {
    barChart.dispose()
    barChart = null
  }
  if (pieChart) {
    pieChart.dispose()
    pieChart = null
  }
}

function renderCharts() {
  if (!overview.value) return
  const top = overview.value.top_activities
  if (top.length > 0 && barChartRef.value) {
    if (!barChart || barChart.getDom() !== barChartRef.value) {
      if (barChart) barChart.dispose()
      barChart = echarts.init(barChartRef.value)
    }
    barChart.setOption({
      tooltip: { trigger: 'axis' },
      legend: { data: ['有效报名', '已签到'] },
      grid: { left: 40, right: 20, top: 40, bottom: 60 },
      xAxis: {
        type: 'category',
        data: top.map((item) => item.title),
        axisLabel: { interval: 0, rotate: top.length > 3 ? 20 : 0 },
      },
      yAxis: { type: 'value', minInterval: 1 },
      series: [
        {
          name: '有效报名',
          type: 'bar',
          data: top.map((item) => item.registered_count),
          barMaxWidth: 36,
        },
        {
          name: '已签到',
          type: 'bar',
          data: top.map((item) => item.checked_in_count),
          barMaxWidth: 36,
        },
      ],
    })
  }
  if (overview.value.registration_total > 0 && pieChartRef.value) {
    if (!pieChart || pieChart.getDom() !== pieChartRef.value) {
      if (pieChart) pieChart.dispose()
      pieChart = echarts.init(pieChartRef.value)
    }
    const checkedIn = overview.value.checkin_total
    const notCheckedIn = Math.max(overview.value.registration_total - checkedIn, 0)
    pieChart.setOption({
      tooltip: { trigger: 'item' },
      legend: { bottom: 0 },
      series: [
        {
          type: 'pie',
          radius: ['40%', '68%'],
          data: [
            { name: '已签到', value: checkedIn },
            { name: '未签到', value: notCheckedIn },
          ],
        },
      ],
    })
  }
}

async function loadOverview() {
  loading.value = true
  try {
    overview.value = await getOverviewStats()
    await nextTick()
    renderCharts()
  } catch {
    overview.value = null
  } finally {
    loading.value = false
  }
}

async function loadActivityOptions() {
  try {
    const data = await listActivities({ page: 1, page_size: 50 })
    activityOptions.value = data.items
  } catch {
    activityOptions.value = []
  }
}

async function loadActivityStats() {
  if (!selectedActivityId.value) {
    activityStats.value = null
    return
  }
  loadingStats.value = true
  try {
    activityStats.value = await getActivityStats(selectedActivityId.value)
  } catch {
    activityStats.value = null
  } finally {
    loadingStats.value = false
  }
}

function handleActivityChange() {
  loadActivityStats()
}

async function refreshAll() {
  await Promise.all([loadOverview(), loadActivityOptions(), loadActivityStats()])
}

function onResize() {
  if (barChart) barChart.resize()
  if (pieChart) pieChart.resize()
}

onMounted(async () => {
  window.addEventListener('resize', onResize)
  const queryId = Number(route.query.activity_id)
  if (queryId > 0) selectedActivityId.value = queryId
  await Promise.all([loadOverview(), loadActivityOptions(), loadActivityStats()])
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', onResize)
  disposeCharts()
})
</script>

<style scoped>
.overview-card {
  margin-bottom: 16px;
}
.section-title {
  margin: 0 0 12px;
  font-size: 16px;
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
.chart-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 16px;
}
.chart-box {
  border: 1px solid var(--ch-border);
  border-radius: 8px;
  padding: 12px;
  min-width: 0;
}
.chart-title {
  margin: 0 0 8px;
  font-size: 14px;
}
.chart-canvas {
  width: 100%;
  height: 300px;
}
.activity-stats-head {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}
</style>
