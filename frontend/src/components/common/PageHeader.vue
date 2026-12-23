<template>
  <div class="page-header">
    <div class="page-header-left">
      <slot name="back" />
      <div>
        <h2 class="page-header-title">{{ title }}</h2>
        <p v-if="subtitle" class="page-header-subtitle">{{ subtitle }}</p>
      </div>
    </div>
    <div class="page-header-extra">
      <slot name="extra" />
    </div>
  </div>
</template>

<script setup>
defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
})
</script>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}
.page-header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}
.page-header-title {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
}
.page-header-subtitle {
  margin: 4px 0 0;
  color: var(--ch-text-secondary);
  font-size: 13px;
}
.page-header-extra {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
</style>
