import { defineStore } from 'pinia'

import { fetchMe as apiFetchMe, login as apiLogin, register as apiRegister } from '@/api/auth'
import { TOKEN_KEY } from '@/api/request'

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem(TOKEN_KEY) || '',
    user: null,
  }),
  getters: {
    isLoggedIn: (state) => Boolean(state.token),
    role: (state) => state.user?.role || '',
    isAdmin: (state) => state.user?.role === 'admin',
    isStudent: (state) => state.user?.role === 'student',
    homePath: (state) => (state.user?.role === 'admin' ? '/admin/activities' : '/activities'),
  },
  actions: {
    setAuth(data) {
      this.token = data.token
      this.user = data.user
      localStorage.setItem(TOKEN_KEY, data.token)
    },
    async login(payload) {
      const data = await apiLogin(payload)
      this.setAuth(data)
      return data
    },
    async register(payload) {
      const data = await apiRegister(payload)
      this.setAuth(data)
      return data
    },
    async fetchMe() {
      const user = await apiFetchMe()
      this.user = user
      return user
    },
    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem(TOKEN_KEY)
    },
  },
})
