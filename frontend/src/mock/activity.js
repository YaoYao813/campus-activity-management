import {
  MockError,
  db,
  fmt,
  isEnded,
  now,
  parseTime,
  registeredCount,
  requireAdmin,
  requireLogin,
} from './db'

function toItem(activity, current = now()) {
  const count = registeredCount(activity.id)
  return {
    id: activity.id,
    title: activity.title,
    location: activity.location,
    start_time: fmt(activity.start_time),
    end_time: fmt(activity.end_time),
    capacity: activity.capacity,
    registered_count: count,
    remaining_slots: Math.max(activity.capacity - count, 0),
    status: activity.status,
    is_ended: isEnded(activity, current),
    created_at: fmt(activity.created_at),
  }
}

function toDetail(activity, current = now()) {
  return {
    ...toItem(activity, current),
    description: activity.description,
    updated_at: fmt(activity.updated_at),
  }
}

function findActivity(rawId) {
  const id = Number(rawId)
  const activity = db.activities.find((a) => a.id === id)
  if (!activity) throw new MockError(40401, '资源不存在')
  return activity
}

function validateUpsert(body) {
  const data = body || {}
  const title = typeof data.title === 'string' ? data.title.trim() : ''
  if (title.length < 1 || title.length > 100) {
    throw new MockError(40001, '参数校验失败：活动标题长度须为 1–100 个字符')
  }
  const location = typeof data.location === 'string' ? data.location.trim() : ''
  if (location.length < 1 || location.length > 200) {
    throw new MockError(40001, '参数校验失败：活动地点长度须为 1–200 个字符')
  }
  let description = null
  if (data.description !== null && data.description !== undefined) {
    if (typeof data.description !== 'string') {
      throw new MockError(40001, '参数校验失败：活动详情必须为字符串')
    }
    const desc = data.description.trim()
    if (desc.length > 5000) {
      throw new MockError(40001, '参数校验失败：活动详情不能超过 5000 个字符')
    }
    description = desc === '' ? null : desc
  }
  if (typeof data.capacity !== 'number' || !Number.isInteger(data.capacity)) {
    throw new MockError(40001, '参数校验失败：人数上限必须为整数')
  }
  if (data.capacity < 1 || data.capacity > 100000) {
    throw new MockError(40001, '参数校验失败：人数上限须为 1–100000 的整数')
  }
  const start = parseTime(data.start_time)
  const end = parseTime(data.end_time)
  if (!start || !end) {
    throw new MockError(40001, '参数校验失败：时间格式必须为 YYYY-MM-DD HH:mm:ss')
  }
  if (end.getTime() <= start.getTime()) {
    throw new MockError(40001, '参数校验失败：结束时间必须晚于开始时间')
  }
  return { title, location, description, capacity: data.capacity, start, end }
}

function parsePaging(query) {
  const page = query.page === undefined ? 1 : Number(query.page)
  const pageSize = query.page_size === undefined ? 10 : Number(query.page_size)
  if (!Number.isInteger(page) || page < 1) {
    throw new MockError(40001, '参数校验失败：page 必须为不小于 1 的整数')
  }
  if (!Number.isInteger(pageSize) || pageSize < 1 || pageSize > 50) {
    throw new MockError(40001, '参数校验失败：page_size 须为 1–50 的整数')
  }
  return { page, pageSize }
}

export default {
  'GET /activities': ({ query, currentUser }) => {
    const user = requireLogin(currentUser)
    const { page, pageSize } = parsePaging(query)
    const status = query.status === undefined || query.status === '' ? null : query.status
    if (status !== null && !['draft', 'published', 'cancelled'].includes(status)) {
      throw new MockError(40001, '参数校验失败：status 取值不合法')
    }
    let keyword = query.keyword === undefined || query.keyword === null ? '' : String(query.keyword)
    if (keyword.length > 50) {
      throw new MockError(40001, '参数校验失败：keyword 不能超过 50 个字符')
    }
    if (user.role === 'student' && status === 'draft') {
      throw new MockError(40001, '参数校验失败：学生不能按草稿筛选')
    }
    keyword = keyword.trim().toLowerCase()

    let list = [...db.activities]
    if (user.role === 'student') {
      list = list.filter((a) => a.status === 'published' || a.status === 'cancelled')
    } else if (status !== null) {
      list = list.filter((a) => a.status === status)
    }
    if (keyword) {
      list = list.filter((a) => a.title.toLowerCase().includes(keyword))
    }
    list.sort((a, b) => b.created_at.getTime() - a.created_at.getTime() || b.id - a.id)
    const total = list.length
    const current = now()
    const items = list.slice((page - 1) * pageSize, page * pageSize).map((a) => toItem(a, current))
    return { items, total, page, page_size: pageSize }
  },

  'GET /activities/:id': ({ params, currentUser }) => {
    const user = requireLogin(currentUser)
    const activity = findActivity(params.id)
    if (user.role === 'student' && activity.status === 'draft') {
      throw new MockError(40401, '资源不存在')
    }
    return toDetail(activity)
  },

  'POST /activities': ({ body, currentUser }) => {
    const admin = requireAdmin(currentUser)
    const data = validateUpsert(body)
    const current = now()
    if (data.start.getTime() <= current.getTime()) {
      throw new MockError(40001, '参数校验失败：开始时间必须晚于当前时间')
    }
    const activity = {
      id: db.meta.nextActivityId++,
      title: data.title,
      description: data.description,
      location: data.location,
      start_time: data.start,
      end_time: data.end,
      capacity: data.capacity,
      status: 'draft',
      created_by: admin.id,
      created_at: current,
      updated_at: current,
    }
    db.activities.push(activity)
    return toDetail(activity, current)
  },

  'PUT /activities/:id': ({ params, body, currentUser }) => {
    requireAdmin(currentUser)
    const activity = findActivity(params.id)
    const current = now()
    if (activity.status === 'cancelled' || isEnded(activity, current)) {
      throw new MockError(40907, '活动当前状态不允许该操作')
    }
    const data = validateUpsert(body)
    if (activity.status === 'draft') {
      if (data.start.getTime() <= current.getTime()) {
        throw new MockError(40001, '参数校验失败：开始时间必须晚于当前时间')
      }
    } else {
      if (data.start.getTime() !== activity.start_time.getTime()) {
        throw new MockError(40001, '已发布活动不可修改开始时间')
      }
      if (data.end.getTime() <= current.getTime()) {
        throw new MockError(40001, '参数校验失败：结束时间必须晚于当前时间')
      }
      if (data.capacity < registeredCount(activity.id)) {
        throw new MockError(40908, '人数上限不能小于当前已报名人数')
      }
    }
    activity.title = data.title
    activity.description = data.description
    activity.location = data.location
    activity.start_time = data.start
    activity.end_time = data.end
    activity.capacity = data.capacity
    activity.updated_at = current
    return toDetail(activity, current)
  },

  'DELETE /activities/:id': ({ params, currentUser }) => {
    requireAdmin(currentUser)
    const activity = findActivity(params.id)
    if (activity.status !== 'draft') {
      throw new MockError(40907, '活动当前状态不允许该操作')
    }
    if (db.registrations.some((r) => r.activity_id === activity.id)) {
      throw new MockError(40910, '该活动存在报名记录，不可删除')
    }
    db.activities = db.activities.filter((a) => a.id !== activity.id)
    return null
  },

  'POST /activities/:id/publish': ({ params, currentUser }) => {
    requireAdmin(currentUser)
    const activity = findActivity(params.id)
    const current = now()
    if (activity.status !== 'draft') {
      throw new MockError(40907, '活动当前状态不允许该操作')
    }
    if (activity.start_time.getTime() <= current.getTime()) {
      throw new MockError(40907, '活动开始时间必须晚于当前时间，无法发布')
    }
    activity.status = 'published'
    activity.updated_at = current
    return toDetail(activity, current)
  },

  'POST /activities/:id/cancel': ({ params, currentUser }) => {
    requireAdmin(currentUser)
    const activity = findActivity(params.id)
    const current = now()
    if (activity.status === 'cancelled' || isEnded(activity, current)) {
      throw new MockError(40907, '活动当前状态不允许该操作')
    }
    activity.status = 'cancelled'
    activity.updated_at = current
    return toDetail(activity, current)
  },
}
