<template>
  <div class="registration-area" data-testid="registration-button">
    <el-button v-if="loadingRecord" :loading="true" disabled>加载报名状态...</el-button>

    <template v-else-if="record && record.status === 'registered'">
      <el-tag type="success" size="large" data-testid="registered-tag">已报名</el-tag>
      <el-button
        type="danger"
        plain
        :loading="actionLoading"
        data-testid="cancel-registration-btn"
        @click="handleCancel"
      >
        取消报名
      </el-button>
    </template>

    <el-button v-else-if="activity.status === 'cancelled'" type="info" disabled>
      活动已取消
    </el-button>

    <el-button v-else-if="activity.is_ended" type="warning" disabled>活动已结束</el-button>

    <el-button v-else-if="isFull" type="info" disabled>名额已满</el-button>

    <el-button
      v-else-if="record && record.status === 'cancelled'"
      type="primary"
      :loading="actionLoading"
      data-testid="reregister-btn"
      @click="handleRegister"
    >
      重新报名
    </el-button>

    <el-button
      v-else
      type="primary"
      :loading="actionLoading"
      data-testid="register-btn"
      @click="handleRegister"
    >
      立即报名
    </el-button>

    <span v-if="isFull && !(record && record.status === 'registered')" class="full-tip muted">
      当前剩余名额为 0
    </span>
  </div>
</template>

<script setup>
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, onMounted, ref, watch } from 'vue'

import { cancelRegistration, getMyRegistration, registerActivity } from '@/api/registration'

const props = defineProps({
  activity: { type: Object, required: true },
})
const emit = defineEmits(['changed'])

const record = ref(null)
const loadingRecord = ref(true)
const actionLoading = ref(false)

const isFull = computed(() => (props.activity.remaining_slots ?? 0) <= 0)

async function loadRecord() {
  loadingRecord.value = true
  try {
    record.value = await getMyRegistration(props.activity.id)
  } catch {
    record.value = null
  } finally {
    loadingRecord.value = false
  }
}

async function handleRegister() {
  actionLoading.value = true
  try {
    await registerActivity(props.activity.id)
    ElMessage.success('报名成功')
    await loadRecord()
    emit('changed')
  } catch {
    await loadRecord()
  } finally {
    actionLoading.value = false
  }
}

async function handleCancel() {
  if (!record.value) return
  try {
    await ElMessageBox.confirm('确定取消报名吗？取消后名额将被释放。', '取消报名', {
      type: 'warning',
      confirmButtonText: '确定取消',
      cancelButtonText: '再想想',
    })
  } catch {
    return
  }
  actionLoading.value = true
  try {
    await cancelRegistration(record.value.id)
    ElMessage.success('已取消报名')
    await loadRecord()
    emit('changed')
  } catch {
    await loadRecord()
  } finally {
    actionLoading.value = false
  }
}

onMounted(loadRecord)
watch(
  () => props.activity.id,
  () => loadRecord()
)
</script>

<style scoped>
.registration-area {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.full-tip {
  font-size: 12px;
}
</style>
