<template>
  <div class="auth-page">
    <el-card class="auth-card">
      <h1 class="auth-title">CampusHub</h1>
      <p class="auth-subtitle">校园活动管理平台 · 登录</p>
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" @submit.prevent>
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" placeholder="请输入用户名" clearable />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input
            v-model="form.password"
            type="password"
            placeholder="请输入密码"
            show-password
            @keyup.enter="handleSubmit"
          />
        </el-form-item>
        <el-button type="primary" class="full-btn" :loading="loading" @click="handleSubmit">
          登录
        </el-button>
      </el-form>
      <div class="auth-footer">
        <span>还没有账号？</span>
        <el-link type="primary" @click="$router.push('/register')">学生注册</el-link>
      </div>
      <div class="demo-tip">
        <div>演示账号：管理员 admin / Admin@123456</div>
        <div>学生 student1 / Student@123456</div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ElMessage } from 'element-plus'
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const formRef = ref()
const loading = ref(false)
const form = reactive({ username: '', password: '' })

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function handleSubmit() {
  if (!formRef.value) return
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  loading.value = true
  try {
    await userStore.login({ username: form.username.trim(), password: form.password })
    ElMessage.success('登录成功')
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : ''
    router.push(redirect || userStore.homePath)
  } catch {
    // 错误提示已由请求层统一处理
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #eef3ff 0%, #f7f9fc 100%);
  padding: 20px;
}
.auth-card {
  width: 100%;
  max-width: 400px;
}
.auth-title {
  margin: 0;
  text-align: center;
  font-size: 26px;
  color: var(--ch-primary);
}
.auth-subtitle {
  text-align: center;
  color: var(--ch-text-secondary);
  margin: 8px 0 20px;
  font-size: 13px;
}
.full-btn {
  width: 100%;
}
.auth-footer {
  margin-top: 16px;
  text-align: center;
  font-size: 13px;
}
.demo-tip {
  margin-top: 16px;
  padding: 10px;
  background: #f5f7fb;
  border-radius: 6px;
  color: var(--ch-text-secondary);
  font-size: 12px;
  line-height: 1.8;
}
</style>
