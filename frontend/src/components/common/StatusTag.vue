<template>
  <el-tag :type="meta.tagType" size="small" disable-transitions>{{ meta.label }}</el-tag>
</template>

<script setup>
import { computed } from 'vue'

import { ACTIVITY_DISPLAY_META, REGISTRATION_STATUS_META } from '@/constants/enums'

const props = defineProps({
  type: { type: String, required: true },
  value: { type: String, default: '' },
})

const meta = computed(() => {
  const table = props.type === 'activity' ? ACTIVITY_DISPLAY_META : REGISTRATION_STATUS_META
  return table[props.value] || { label: props.value || '未知', tagType: 'info' }
})
</script>
