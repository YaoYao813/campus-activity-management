import { MockError, db, fmt, now, publicUser, requireLogin } from './db'

function issue(user) {
  return {
    token: `mock-token-${user.id}`,
    token_type: 'Bearer',
    user: publicUser(user),
  }
}

export default {
  'POST /auth/register': ({ body }) => {
    const data = body || {}
    const username = data.username
    const password = data.password
    const realName = typeof data.real_name === 'string' ? data.real_name.trim() : ''
    if (typeof username !== 'string' || !/^[a-zA-Z0-9_]{3,20}$/.test(username)) {
      throw new MockError(40001, '参数校验失败：用户名须为 3–20 位字母、数字或下划线')
    }
    if (typeof password !== 'string' || password.length < 6 || password.length > 32) {
      throw new MockError(40001, '参数校验失败：密码长度须为 6–32 个字符')
    }
    if (!realName || realName.length > 30) {
      throw new MockError(40001, '参数校验失败：姓名长度须为 1–30 个字符')
    }
    if (db.users.some((u) => u.username === username)) {
      throw new MockError(40901, '用户名已存在')
    }
    const t = now()
    const user = {
      id: db.meta.nextUserId++,
      username,
      password,
      real_name: realName,
      role: 'student',
      created_at: t,
      updated_at: t,
    }
    db.users.push(user)
    return issue(user)
  },

  'POST /auth/login': ({ body }) => {
    const data = body || {}
    if (typeof data.username !== 'string' || !data.username) {
      throw new MockError(40001, '参数校验失败：用户名不能为空')
    }
    if (typeof data.password !== 'string' || !data.password) {
      throw new MockError(40001, '参数校验失败：密码不能为空')
    }
    const user = db.users.find((u) => u.username === data.username && u.password === data.password)
    if (!user) throw new MockError(40102, '用户名或密码错误')
    return issue(user)
  },

  'GET /auth/me': ({ currentUser }) => {
    const user = requireLogin(currentUser)
    return publicUser(user)
  },
}

export function formatMockTime(date) {
  return fmt(date)
}
