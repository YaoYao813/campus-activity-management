export class MockError extends Error {
  constructor(code, message) {
    super(message)
    this.name = 'MockError'
    this.code = code
  }
}

export function now() {
  return new Date()
}

export function addMs(date, ms) {
  return new Date(date.getTime() + ms)
}

const HOUR = 3600 * 1000
const DAY = 24 * HOUR

export function fmt(date) {
  if (!date) return null
  const d = new Date(date.getTime() + 8 * HOUR)
  const p = (n) => String(n).padStart(2, '0')
  return (
    `${d.getUTCFullYear()}-${p(d.getUTCMonth() + 1)}-${p(d.getUTCDate())} ` +
    `${p(d.getUTCHours())}:${p(d.getUTCMinutes())}:${p(d.getUTCSeconds())}`
  )
}

export function parseTime(text) {
  if (typeof text !== 'string' || !/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(text)) {
    return null
  }
  const [datePart, timePart] = text.split(' ')
  const [y, m, d] = datePart.split('-').map(Number)
  const [hh, mm, ss] = timePart.split(':').map(Number)
  const date = new Date(Date.UTC(y, m - 1, d, hh - 8, mm, ss))
  if (
    date.getUTCFullYear() !== y ||
    date.getUTCMonth() !== m - 1 ||
    date.getUTCDate() !== d ||
    Number.isNaN(date.getTime())
  ) {
    return null
  }
  return date
}

export const db = {
  users: [],
  activities: [],
  registrations: [],
  checkins: [],
  meta: {},
}

export function publicUser(user) {
  return {
    id: user.id,
    username: user.username,
    real_name: user.real_name,
    role: user.role,
    created_at: fmt(user.created_at),
  }
}

export function isEnded(activity, current = now()) {
  return current.getTime() >= activity.end_time.getTime()
}

export function registeredCount(activityId) {
  return db.registrations.filter((r) => r.activity_id === activityId && r.status === 'registered')
    .length
}

export function resetDb() {
  const t = now()
  db.users = [
    {
      id: 1,
      username: 'admin',
      password: 'Admin@123456',
      real_name: '系统管理员',
      role: 'admin',
      created_at: addMs(t, -10 * DAY),
      updated_at: addMs(t, -10 * DAY),
    },
    {
      id: 2,
      username: 'student1',
      password: 'Student@123456',
      real_name: '张三',
      role: 'student',
      created_at: addMs(t, -9 * DAY),
      updated_at: addMs(t, -9 * DAY),
    },
    {
      id: 3,
      username: 'student2',
      password: 'Student@123456',
      real_name: '李四',
      role: 'student',
      created_at: addMs(t, -9 * DAY),
      updated_at: addMs(t, -9 * DAY),
    },
    {
      id: 4,
      username: 'student3',
      password: 'Student@123456',
      real_name: '王五',
      role: 'student',
      created_at: addMs(t, -9 * DAY),
      updated_at: addMs(t, -9 * DAY),
    },
  ]
  db.activities = [
    {
      id: 1,
      title: '社团招新宣讲会',
      description: '各大社团介绍与现场招新，欢迎同学们参加。',
      location: '大学生活动中心 101',
      start_time: addMs(t, 5 * DAY),
      end_time: addMs(t, 5 * DAY + 2 * HOUR),
      capacity: 100,
      status: 'draft',
      created_by: 1,
      created_at: addMs(t, -4 * DAY),
      updated_at: addMs(t, -4 * DAY),
    },
    {
      id: 2,
      title: '校园歌手大赛初赛',
      description: '校园歌手大赛初赛，欢迎围观与报名。',
      location: '大学生活动中心 201',
      start_time: addMs(t, 2 * DAY),
      end_time: addMs(t, 2 * DAY + 3 * HOUR),
      capacity: 3,
      status: 'published',
      created_by: 1,
      created_at: addMs(t, -3 * DAY),
      updated_at: addMs(t, -3 * DAY),
    },
    {
      id: 3,
      title: '秋季篮球联赛',
      description: '秋季篮球联赛已结束。',
      location: '东区篮球场',
      start_time: addMs(t, -3 * DAY),
      end_time: addMs(t, -1 * DAY),
      capacity: 20,
      status: 'published',
      created_by: 1,
      created_at: addMs(t, -5 * DAY),
      updated_at: addMs(t, -5 * DAY),
    },
    {
      id: 4,
      title: '电影放映夜',
      description: '电影放映夜因故取消。',
      location: '图书馆报告厅',
      start_time: addMs(t, 1 * DAY),
      end_time: addMs(t, 1 * DAY + 2 * HOUR),
      capacity: 50,
      status: 'cancelled',
      created_by: 1,
      created_at: addMs(t, -2 * DAY),
      updated_at: addMs(t, -2 * DAY),
    },
  ]
  db.registrations = [
    {
      id: 1,
      activity_id: 2,
      user_id: 2,
      status: 'registered',
      registered_at: addMs(t, -1 * DAY),
      cancelled_at: null,
      created_at: addMs(t, -1 * DAY),
      updated_at: addMs(t, -1 * DAY),
    },
    {
      id: 2,
      activity_id: 2,
      user_id: 3,
      status: 'registered',
      registered_at: addMs(t, -1 * DAY),
      cancelled_at: null,
      created_at: addMs(t, -1 * DAY),
      updated_at: addMs(t, -1 * DAY),
    },
    {
      id: 3,
      activity_id: 2,
      user_id: 4,
      status: 'cancelled',
      registered_at: addMs(t, -2 * DAY),
      cancelled_at: addMs(t, -1 * DAY),
      created_at: addMs(t, -2 * DAY),
      updated_at: addMs(t, -1 * DAY),
    },
    {
      id: 4,
      activity_id: 3,
      user_id: 2,
      status: 'registered',
      registered_at: addMs(t, -4 * DAY),
      cancelled_at: null,
      created_at: addMs(t, -4 * DAY),
      updated_at: addMs(t, -4 * DAY),
    },
  ]
  db.checkins = [
    {
      id: 1,
      registration_id: 1,
      operator_id: 1,
      checkin_time: addMs(t, -2 * HOUR),
      created_at: addMs(t, -2 * HOUR),
    },
    {
      id: 2,
      registration_id: 4,
      operator_id: 1,
      checkin_time: addMs(t, -2 * DAY),
      created_at: addMs(t, -2 * DAY),
    },
  ]
  db.meta = { nextUserId: 5, nextActivityId: 5, nextRegistrationId: 5, nextCheckinId: 3 }
}

resetDb()

export const mockState = { delayMs: 120 }

export function requireLogin(currentUser) {
  if (!currentUser) throw new MockError(40101, '未登录或登录已过期')
  return currentUser
}

export function requireAdmin(currentUser) {
  requireLogin(currentUser)
  if (currentUser.role !== 'admin') throw new MockError(40301, '无权限执行该操作')
  return currentUser
}

export function requireStudent(currentUser) {
  requireLogin(currentUser)
  if (currentUser.role !== 'student') throw new MockError(40301, '无权限执行该操作')
  return currentUser
}
