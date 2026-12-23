<template>
  <div class="auth-page">
    <el-card class="auth-card">
      <h1 class="auth-title">CampusHub</h1>
      <p class="auth-subtitle">学生注册</p>
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" @submit.prevent>
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" placeholder="3–20 位字母、数字或下划线" clearable />
        </el-form-item>
        <el-form-item label="姓名" prop="real_name">
          <el-input v-model="form.real_name" placeholder="请输入真实姓名" clearable />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input
            v-model="form.password"
            type="password"
            placeholder="6–32 个字符"
            show-password
          />
        </el-form-item>
        <el-form-item label="确认密码" prop="confirm_password">
          <el-input
            v-model="form.confirm_password"
            type="password"
            placeholder="请再次输入密码"
            show-password
            @keyup.enter="handleSubmit"
          />
        </el-form-item>
        <el-button type="primary" class="full-btn" :loading="loading" @click="handleSubmit">
          注册并登录
        </el-button>
      </el-form>
      <div class="auth-footer">
        <span>已有账号？</span>
        <el-link type="primary" @click="$router.push('/login')">返回登录</el-link>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ElMessage } from 'element-plus'
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'

import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()

const formRef = ref()
const loading = ref(false)
const form = reactive({
  username: '',
  real_name: '',
  password: '',
  confirm_password: '',
})

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    {
      pattern: /^[a-zA-Z0-9_]{3,20}$/,
      message: '用户名须为 3–20 位字母、数字或下划线',
      trigger: 'blur',
    },
  ],
  real_name: [
    { required: true, message: '请输入姓名', trigger: 'blur' },
    { max: 30, message: '姓名不能超过 30 个字符', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 32, message: '密码长度须为 6–32 个字符', trigger: 'blur' },
  ],
  confirm_password: [
    { required: true, message: '请再次输入密码', trigger: 'blur' },
    {
      validator: (_rule, value, callback) => {
        if (value !== form.password) callback(new Error('两次输入的密码不一致'))
        else callback()
      },
      trigger: 'blur',
    },
  ],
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
    await userStore.register({
      username: form.username.trim(),
      real_name: form.real_name.trim(),
      password: form.password,
    })
    ElMessage.success('注册成功')
    router.push(userStore.homePath)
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
</style>
