<template>
  <div class="page-container">
    <PageHeader :title="activity ? activity.title : '活动详情'" subtitle="活动详细信息与报名入口">
      <template #back>
        <el-button @click="goBack">返回</el-button>
      </template>
    </PageHeader>

    <div v-loading="loading" class="page-card">
      <el-result v-if="!loading && !activity" icon="warning" title="活动不存在或无权访问">
        <template #extra>
          <el-button type="primary" @click="$router.push('/activities')">返回活动列表</el-button>
        </template>
      </el-result>

      <template v-else-if="activity">
        <div class="detail-top">
          <StatusTag type="activity" :value="getActivityDisplayStatus(activity)" />
          <span class="muted">创建于 {{ activity.created_at }}</span>
        </div>

        <el-descriptions :column="2" border class="detail-desc">
          <el-descriptions-item label="活动地点" :span="2">
            {{ activity.location }}
          </el-descriptions-item>
          <el-descriptions-item label="开始时间">{{ activity.start_time }}</el-descriptions-item>
          <el-descriptions-item label="结束时间">{{ activity.end_time }}</el-descriptions-item>
          <el-descriptions-item label="人数上限">{{ activity.capacity }}</el-descriptions-item>
          <el-descriptions-item label="已报名人数">{{
            activity.registered_count
          }}</el-descriptions-item>
          <el-descriptions-item label="剩余名额">
            <span :class="{ 'slot-full': activity.remaining_slots <= 0 }">
              {{ activity.remaining_slots }}
            </span>
          </el-descriptions-item>
          <el-descriptions-item label="最近更新">{{ activity.updated_at }}</el-descriptions-item>
          <el-descriptions-item label="活动详情" :span="2">
            <div class="description-text">{{ activity.description || '暂无详情' }}</div>
          </el-descriptions-item>
        </el-descriptions>

        <div v-if="userStore.isStudent" class="action-bar">
          <RegistrationButton :activity="activity" @changed="loadActivity" />
        </div>

        <div v-if="userStore.isAdmin" class="action-bar">
          <el-button
            v-if="canEdit"
            type="primary"
            @click="$router.push(`/admin/activities/${activity.id}/edit`)"
          >
            编辑
          </el-button>
          <el-button
            v-if="activity.status === 'draft'"
            type="success"
            :loading="acting"
            @click="handlePublish"
          >
            发布
          </el-button>
          <el-button v-if="canCancel" type="warning" :loading="acting" @click="handleCancel">
            取消活动
          </el-button>
          <el-button
            v-if="activity.status === 'draft'"
            type="danger"
            :loading="acting"
            @click="handleDelete"
          >
            删除
          </el-button>
          <el-button
            type="primary"
            plain
            @click="$router.push(`/admin/activities/${activity.id}/attendance`)"
          >
            报名与签到
          </el-button>
          <el-button
            plain
            @click="$router.push({ path: '/admin/stats', query: { activity_id: activity.id } })"
          >
            查看统计
          </el-button>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { cancelActivity, deleteActivity, getActivity, publishActivity } from '@/api/activity'
import PageHeader from '@/components/common/PageHeader.vue'
import StatusTag from '@/components/common/StatusTag.vue'
import RegistrationButton from '@/components/registration/RegistrationButton.vue'
import { getActivityDisplayStatus } from '@/constants/enums'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const loading = ref(false)
const acting = ref(false)
const activity = ref(null)

const canEdit = computed(() => {
  if (!activity.value) return false
  return activity.value.status !== 'cancelled' && !activity.value.is_ended
})
const canCancel = computed(() => {
  if (!activity.value) return false
  return activity.value.status !== 'cancelled' && !activity.value.is_ended
})

async function loadActivity() {
  loading.value = true
  try {
    activity.value = await getActivity(route.params.id)
  } catch {
    activity.value = null
  } finally {
    loading.value = false
  }
}

function goBack() {
  if (window.history.length > 1) router.back()
  else router.push(userStore.isAdmin ? '/admin/activities' : '/activities')
}

async function handlePublish() {
  acting.value = true
  try {
    await publishActivity(activity.value.id)
    ElMessage.success('发布成功')
    await loadActivity()
  } catch {
    // 错误提示已由请求层统一处理
  } finally {
    acting.value = false
  }
}

async function handleCancel() {
  try {
    await ElMessageBox.confirm('取消后活动不可恢复，已报名记录将保留。确定取消吗？', '取消活动', {
      type: 'warning',
      confirmButtonText: '确定取消',
      cancelButtonText: '再想想',
    })
  } catch {
    return
  }
  acting.value = true
  try {
    await cancelActivity(activity.value.id)
    ElMessage.success('活动已取消')
    await loadActivity()
  } catch {
    // 错误提示已由请求层统一处理
  } finally {
    acting.value = false
  }
}

async function handleDelete() {
  try {
    await ElMessageBox.confirm('删除草稿后无法恢复，确定删除吗？', '删除活动', {
      type: 'warning',
      confirmButtonText: '确定删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  acting.value = true
  try {
    await deleteActivity(activity.value.id)
    ElMessage.success('删除成功')
    router.push('/admin/activities')
  } catch {
    // 错误提示已由请求层统一处理
  } finally {
    acting.value = false
  }
}

onMounted(loadActivity)
watch(
  () => route.params.id,
  () => loadActivity()
)
</script>

<style scoped>
.detail-top {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}
.detail-desc {
  margin-bottom: 20px;
}
.description-text {
  white-space: pre-wrap;
  line-height: 1.7;
}
.slot-full {
  color: #f56c6c;
  font-weight: 600;
}
.action-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  padding-top: 12px;
  border-top: 1px solid var(--ch-border);
}
</style>
