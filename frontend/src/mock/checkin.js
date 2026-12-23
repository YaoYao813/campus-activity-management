import { MockError, db, fmt, isEnded, now, requireAdmin } from './db'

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
  'GET /activities/:id/registrations': ({ params, query, currentUser }) => {
    requireAdmin(currentUser)
    const { page, pageSize } = parsePaging(query)
    const checkinStatus =
      query.checkin_status === undefined || query.checkin_status === ''
        ? 'all'
        : query.checkin_status
    if (!['all', 'checked_in', 'not_checked_in'].includes(checkinStatus)) {
      throw new MockError(40001, '参数校验失败：checkin_status 取值不合法')
    }
    const keywordRaw =
      query.keyword === undefined || query.keyword === null ? '' : String(query.keyword)
    if (keywordRaw.length > 50) {
      throw new MockError(40001, '参数校验失败：keyword 不能超过 50 个字符')
    }
    const keyword = keywordRaw.trim().toLowerCase()
    const activityId = Number(params.id)
    const activity = db.activities.find((a) => a.id === activityId)
    if (!activity) throw new MockError(40401, '资源不存在')
    if (activity.status === 'draft') {
      return { items: [], total: 0, page, page_size: pageSize }
    }

    let rows = db.registrations
      .filter((r) => r.activity_id === activityId && r.status === 'registered')
      .map((reg) => {
        const user = db.users.find((u) => u.id === reg.user_id)
        const checkin = db.checkins.find((c) => c.registration_id === reg.id)
        return { reg, user, checkin }
      })
      .filter((row) => row.user)

    if (keyword) {
      rows = rows.filter(
        (row) =>
          row.user.username.toLowerCase().includes(keyword) ||
          row.user.real_name.toLowerCase().includes(keyword)
      )
    }
    if (checkinStatus === 'checked_in') rows = rows.filter((row) => row.checkin)
    if (checkinStatus === 'not_checked_in') rows = rows.filter((row) => !row.checkin)
    rows.sort((a, b) => a.reg.id - b.reg.id)

    const total = rows.length
    const items = rows
      .slice((page - 1) * pageSize, page * pageSize)
      .map(({ reg, user, checkin }) => ({
        registration_id: reg.id,
        user_id: user.id,
        username: user.username,
        real_name: user.real_name,
        registered_at: fmt(reg.registered_at),
        checked_in: Boolean(checkin),
        checkin_time: checkin ? fmt(checkin.checkin_time) : null,
      }))
    return { items, total, page, page_size: pageSize }
  },

  'POST /checkins': ({ body, currentUser }) => {
    const admin = requireAdmin(currentUser)
    const data = body || {}
    const registrationId = data.registration_id
    if (
      typeof registrationId !== 'number' ||
      !Number.isInteger(registrationId) ||
      registrationId <= 0
    ) {
      throw new MockError(40001, '参数校验失败：registration_id 必须为正整数')
    }
    const reg = db.registrations.find((r) => r.id === registrationId)
    if (!reg) throw new MockError(40401, '资源不存在')
    if (reg.status !== 'registered') {
      throw new MockError(40906, '无有效报名记录，无法签到')
    }
    const activity = db.activities.find((a) => a.id === reg.activity_id)
    if (!activity || activity.status !== 'published') {
      throw new MockError(40907, '活动当前状态不允许该操作')
    }
    const current = now()
    if (isEnded(activity, current)) {
      throw new MockError(40904, '活动已结束')
    }
    if (db.checkins.some((c) => c.registration_id === registrationId)) {
      throw new MockError(40905, '已签到，请勿重复签到')
    }
    const checkin = {
      id: db.meta.nextCheckinId++,
      registration_id: registrationId,
      operator_id: admin.id,
      checkin_time: current,
      created_at: current,
    }
    db.checkins.push(checkin)
    return {
      id: checkin.id,
      registration_id: checkin.registration_id,
      activity_id: activity.id,
      user_id: reg.user_id,
      operator_id: checkin.operator_id,
      checkin_time: fmt(checkin.checkin_time),
      created_at: fmt(checkin.created_at),
    }
  },
}
