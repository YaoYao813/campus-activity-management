import axios from 'axios'
import { ElMessage } from 'element-plus'

import { MockError } from '@/mock/db'
import { mockRequest } from '@/mock/index'

export const TOKEN_KEY = 'campus_hub_token'

export class ApiError extends Error {
  constructor(code, message) {
    super(message)
    this.name = 'ApiError'
    this.code = code
  }
}

const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true'
const baseURL = import.meta.env.VITE_API_BASE_URL || '/api/v1'

const instance = axios.create({ baseURL, timeout: 10000 })

instance.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) {
    config.headers = config.headers || {}
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

function handleUnauthorized() {
  localStorage.removeItem(TOKEN_KEY)
  if (typeof window !== 'undefined' && window.location.pathname !== '/login') {
    const current = window.location.pathname + window.location.search
    window.location.href = `/login?redirect=${encodeURIComponent(current)}`
  }
}

function fail(error, silent) {
  if (error.code === 40101) handleUnauthorized()
  if (!silent) ElMessage.error(error.message)
  return Promise.reject(error)
}

async function request({ method = 'get', url, params, data, silent = false }) {
  let body
  try {
    if (USE_MOCK) {
      const result = await mockRequest({
        method,
        url,
        params,
        data,
        token: localStorage.getItem(TOKEN_KEY),
      })
      return result
    }
    const response = await instance.request({ method, url, params, data })
    body = response.data
  } catch (err) {
    if (err instanceof ApiError) return fail(err, silent)
    if (err instanceof MockError) return fail(new ApiError(err.code, err.message), silent)
    const responseData = err?.response?.data
    if (responseData && typeof responseData.code === 'number') {
      return fail(new ApiError(responseData.code, responseData.message || '请求失败'), silent)
    }
    return fail(new ApiError(-1, '网络异常，请稍后重试'), silent)
  }

  if (body && body.code === 0) {
    return body.data
  }
  return fail(new ApiError(body?.code ?? -1, body?.message || '请求失败'), silent)
}

export default request
