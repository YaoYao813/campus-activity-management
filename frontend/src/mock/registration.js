import { MockError, db, fmt, isEnded, now, registeredCount, requireStudent } from './db'

function serialize(reg) {
  return {
    id: reg.id,
    activity_id: reg.activity_id,
    user_id: reg.user_id,
    status: reg.status,
    registered_at: fmt(reg.registered_at),
    cancelled_at: fmt(reg.cancelled_at),
    created_at: fmt(reg.created_at),
    updated_at: fmt(reg.updated_at),
  }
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
  'POST /activities/:id/registrations': ({ params, currentUser }) => {
    const student = requireStudent(currentUser)
    const activityId = Number(params.id)
    const activity = db.activities.find((a) => a.id === activityId)
    if (!activity) throw new MockError(40401, '资源不存在')
    const current = now()
    if (activity.status !== 'published') {
      const message =
        activity.status === 'draft'
          ? '活动尚未发布，无法报名'
          : activity.status === 'cancelled'
            ? '活动已取消，无法报名'
            : '活动当前状态不允许该操作'
      throw new MockError(40907, message)
    }
    if (current.getTime() >= activity.end_time.getTime()) {
      throw new MockError(40904, '活动已结束')
    }
    let reg = db.registrations.find((r) => r.activity_id === activityId && r.user_id === student.id)
    if (reg && reg.status === 'registered') {
      throw new MockError(40902, '已报名该活动，请勿重复报名')
    }
    if (registeredCount(activityId) >= activity.capacity) {
      throw new MockError(40903, '报名名额已满')
    }
    if (reg) {
      reg.status = 'registered'
      reg.registered_at = current
      reg.cancelled_at = null
      reg.updated_at = current
    } else {
      reg = {
        id: db.meta.nextRegistrationId++,
        activity_id: activityId,
        user_id: student.id,
        status: 'registered',
        registered_at: current,
        cancelled_at: null,
        created_at: current,
        updated_at: current,
      }
      db.registrations.push(reg)
    }
    return serialize(reg)
  },

  'GET /activities/:id/registrations/me': ({ params, currentUser }) => {
    const student = requireStudent(currentUser)
    const activityId = Number(params.id)
    const activity = db.activities.find((a) => a.id === activityId)
    if (!activity || activity.status === 'draft') {
      throw new MockError(40401, '资源不存在')
    }
    const reg = db.registrations.find(
      (r) => r.activity_id === activityId && r.user_id === student.id
    )
    return reg ? serialize(reg) : null
  },

  'GET /registrations/mine': ({ query, currentUser }) => {
    const student = requireStudent(currentUser)
    const { page, pageSize } = parsePaging(query)
    const status = query.status === undefined || query.status === '' ? null : query.status
    if (status !== null && !['registered', 'cancelled'].includes(status)) {
      throw new MockError(40001, '参数校验失败：status 取值不合法')
    }
    let list = db.registrations.filter((r) => r.user_id === student.id)
    if (status !== null) list = list.filter((r) => r.status === status)
    list = [...list].sort((a, b) => b.id - a.id)
    const total = list.length
    const current = now()
    const items = list.slice((page - 1) * pageSize, page * pageSize).map((reg) => {
      const activity = db.activities.find((a) => a.id === reg.activity_id)
      return {
        id: reg.id,
        status: reg.status,
        registered_at: fmt(reg.registered_at),
        cancelled_at: fmt(reg.cancelled_at),
        activity: {
          id: activity.id,
          title: activity.title,
          location: activity.location,
          start_time: fmt(activity.start_time),
          end_time: fmt(activity.end_time),
          status: activity.status,
          is_ended: isEnded(activity, current),
        },
      }
    })
    return { items, total, page, page_size: pageSize }
  },

  'DELETE /registrations/:id': ({ params, currentUser }) => {
    const student = requireStudent(currentUser)
    const regId = Number(params.id)
    const reg = db.registrations.find((r) => r.id === regId)
    if (!reg) throw new MockError(40401, '资源不存在')
    if (reg.user_id !== student.id) {
      throw new MockError(40301, '无权限执行该操作')
    }
    if (reg.status !== 'registered') {
      throw new MockError(40907, '该报名已取消，无需重复操作')
    }
    const activity = db.activities.find((a) => a.id === reg.activity_id)
    const current = now()
    if (activity && current.getTime() >= activity.end_time.getTime()) {
      throw new MockError(40904, '活动已结束')
    }
    if (db.checkins.some((c) => c.registration_id === regId)) {
      throw new MockError(40909, '已签到，不可取消报名')
    }
    reg.status = 'cancelled'
    reg.cancelled_at = current
    reg.updated_at = current
    return null
  },
}
