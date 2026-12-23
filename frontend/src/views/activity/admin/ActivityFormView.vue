<template>
  <div class="page-container">
    <PageHeader :title="isEdit ? '编辑活动' : '新建活动'" :subtitle="subtitle">
      <template #back>
        <el-button @click="$router.push('/admin/activities')">返回</el-button>
      </template>
    </PageHeader>

    <div v-loading="loading" class="page-card form-card">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px" @submit.prevent>
        <el-form-item label="活动标题" prop="title">
          <el-input
            v-model="form.title"
            maxlength="100"
            show-word-limit
            placeholder="请输入活动标题"
          />
        </el-form-item>
        <el-form-item label="活动地点" prop="location">
          <el-input v-model="form.location" maxlength="200" placeholder="请输入活动地点" />
        </el-form-item>
        <el-form-item label="开始时间" prop="start_time">
          <el-date-picker
            v-model="form.start_time"
            type="datetime"
            value-format="YYYY-MM-DD HH:mm:ss"
            format="YYYY-MM-DD HH:mm:ss"
            placeholder="选择开始时间"
            :disabled="startDisabled"
            style="width: 100%"
          />
          <div v-if="startDisabled" class="form-tip muted">已发布活动不可修改开始时间</div>
        </el-form-item>
        <el-form-item label="结束时间" prop="end_time">
          <el-date-picker
            v-model="form.end_time"
            type="datetime"
            value-format="YYYY-MM-DD HH:mm:ss"
            format="YYYY-MM-DD HH:mm:ss"
            placeholder="选择结束时间"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="人数上限" prop="capacity">
          <el-input-number v-model="form.capacity" :min="1" :max="100000" :step="1" step-strictly />
        </el-form-item>
        <el-form-item label="活动详情" prop="description">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="5"
            maxlength="5000"
            show-word-limit
            placeholder="选填，最多 5000 字"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="submitting" @click="handleSubmit">
            {{ isEdit ? '保存修改' : '保存为草稿' }}
          </el-button>
          <el-button @click="$router.push('/admin/activities')">取消</el-button>
        </el-form-item>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { ElMessage } from 'element-plus'
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { createActivity, getActivity, updateActivity } from '@/api/activity'

const route = useRoute()
const router = useRouter()

const isEdit = computed(() => route.name === 'AdminActivityEdit')
const subtitle = computed(() =>
  isEdit.value
    ? '草稿可调整全部字段；已发布活动不可修改开始时间，且人数上限不能低于已报名人数'
    : '新建活动默认为草稿，发布后学生才可见'
)

const formRef = ref()
const loading = ref(false)
const submitting = ref(false)
const originStatus = ref('draft')
const form = reactive({
  title: '',
  location: '',
  start_time: '',
  end_time: '',
  capacity: 10,
  description: '',
})

const startDisabled = computed(() => isEdit.value && originStatus.value === 'published')

function toTimestamp(value) {
  if (!value) return NaN
  return new Date(String(value).replace(' ', 'T')).getTime()
}

const rules = {
  title: [
    { required: true, message: '请输入活动标题', trigger: 'blur' },
    { max: 100, message: '活动标题不能超过 100 个字符', trigger: 'blur' },
    {
      validator: (_rule, value, callback) => {
        if (!value || !value.trim()) callback(new Error('活动标题不能为空'))
        else callback()
      },
      trigger: 'blur',
    },
  ],
  location: [
    { required: true, message: '请输入活动地点', trigger: 'blur' },
    { max: 200, message: '活动地点不能超过 200 个字符', trigger: 'blur' },
  ],
  start_time: [{ required: true, message: '请选择开始时间', trigger: 'change' }],
  end_time: [
    { required: true, message: '请选择结束时间', trigger: 'change' },
    {
      validator: (_rule, value, callback) => {
        if (!value) return callback()
        if (Number.isNaN(toTimestamp(value))) return callback(new Error('时间格式不正确'))
        if (
          !Number.isNaN(toTimestamp(form.start_time)) &&
          toTimestamp(value) <= toTimestamp(form.start_time)
        ) {
          return callback(new Error('结束时间必须晚于开始时间'))
        }
        if (
          isEdit.value &&
          originStatus.value === 'published' &&
          toTimestamp(value) <= Date.now()
        ) {
          return callback(new Error('结束时间必须晚于当前时间'))
        }
        return callback()
      },
      trigger: 'change',
    },
  ],
  capacity: [
    { required: true, message: '请输入人数上限', trigger: 'change' },
    {
      validator: (_rule, value, callback) => {
        if (!Number.isInteger(value) || value < 1 || value > 100000) {
          callback(new Error('人数上限须为 1–100000 的整数'))
        } else callback()
      },
      trigger: 'change',
    },
  ],
  description: [{ max: 5000, message: '活动详情不能超过 5000 个字符', trigger: 'blur' }],
}

async function loadDetail() {
  loading.value = true
  try {
    const data = await getActivity(route.params.id)
    originStatus.value = data.status
    form.title = data.title
    form.location = data.location
    form.start_time = data.start_time
    form.end_time = data.end_time
    form.capacity = data.capacity
    form.description = data.description || ''
  } catch {
    router.push('/admin/activities')
  } finally {
    loading.value = false
  }
}

function validateBusiness() {
  if (!Number.isNaN(toTimestamp(form.start_time)) && toTimestamp(form.start_time) <= Date.now()) {
    if (!isEdit.value || originStatus.value === 'draft') {
      ElMessage.error('开始时间必须晚于当前时间')
      return false
    }
  }
  if (
    isEdit.value &&
    originStatus.value === 'published' &&
    toTimestamp(form.end_time) <= Date.now()
  ) {
    ElMessage.error('结束时间必须晚于当前时间')
    return false
  }
  return true
}

async function handleSubmit() {
  if (!formRef.value) return
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  if (!validateBusiness()) return
  const payload = {
    title: form.title.trim(),
    description: form.description.trim() ? form.description.trim() : null,
    location: form.location.trim(),
    start_time: form.start_time,
    end_time: form.end_time,
    capacity: form.capacity,
  }
  submitting.value = true
  try {
    if (isEdit.value) {
      await updateActivity(route.params.id, payload)
      ElMessage.success('活动更新成功')
    } else {
      await createActivity(payload)
      ElMessage.success('活动已保存为草稿')
    }
    router.push('/admin/activities')
  } catch {
    // 错误提示已由请求层统一处理
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  if (isEdit.value) loadDetail()
})
</script>

<style scoped>
.form-card {
  max-width: 720px;
}
.form-tip {
  font-size: 12px;
  margin-top: 4px;
}
</style>
